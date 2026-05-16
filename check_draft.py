# -*- coding: utf-8 -*-
"""
检查草稿箱脚本 - 验证最新草稿是否有标题、标题图、插图
不重新发布，只打开浏览器查看草稿箱
"""
import asyncio
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from playwright.async_api import async_playwright
from config import settings
from utils.cookie_manager import CookieManager

logging.basicConfig(
    level="INFO",
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def check_draft_box():
    """打开浏览器检查草稿箱中最新文章"""
    cm = CookieManager()
    cookies = cm.load()

    if not cookies:
        logger.error("❌ Cookie 加载失败，无法继续")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,  # 可见模式，方便人工观察
            slow_mo=100,
            args=settings.BROWSER_CONFIG["args"]
        )

        context = await browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN"
        )
        await context.add_cookies(cookies)

        page = await context.new_page()

        # 截图目录
        screenshot_dir = Path(__file__).parent / "debug_screenshots"
        screenshot_dir.mkdir(exist_ok=True)
        screenshot_idx = 0

        async def save_screenshot(name: str):
            nonlocal screenshot_idx
            screenshot_idx += 1
            path = screenshot_dir / f"check_{screenshot_idx:02d}_{name}.png"
            await page.screenshot(path=path, full_page=True)
            logger.info(f"📸 截图: {path}")

        try:
            # 1. 导航到草稿箱页面
            draft_url = "https://mp.toutiao.com/profile_v4/manage/draft"
            logger.info(f"🔗 正在打开草稿箱: {draft_url}")
            await page.goto(draft_url, timeout=60000)
            await page.wait_for_load_state("networkidle", timeout=120000)

            if "login" in page.url.lower():
                logger.error("❌ Cookie 已过期，需要重新登录")
                return

            logger.info("⏳ 等待草稿箱列表渲染...")
            await asyncio.sleep(5)
            await save_screenshot("draft_list")

            # 2. 检查列表中第一篇文章
            logger.info("\n" + "=" * 50)
            logger.info("🔍 开始检查草稿箱最新文章...")
            logger.info("=" * 50)

            results = {}

            # 检查草稿数量
            try:
                draft_items = await page.query_selector_all(
                    '[class*="draft-item"], [class*="card-item"], [class*="list-item"], tr[class*="row"]'
                )
                if not draft_items:
                    draft_items = await page.query_selector_all('table tbody tr, [class*="content-item"]')
                logger.info(f"📊 草稿箱文章数: {len(draft_items)}")
            except Exception as e:
                logger.warning(f"查找草稿列表项失败: {e}")
                draft_items = []

            # 3. 点击第一篇文章的「编辑」按钮进入编辑页
            # 先截取页面 HTML 用于调试分析
            try:
                html = await page.content()
                html_path = screenshot_dir / "draft_page.html"
                html_path.write_text(html, encoding="utf-8")
                logger.info(f"📄 页面 HTML 已保存: {html_path}")
            except Exception:
                pass

            edit_page = None
            # 方式：监听可能的新窗口，同时点击编辑按钮
            try:
                async with page.expect_popup(timeout=5000) as popup_info:
                    # 尝试多种编辑按钮选择器
                    edit_btn = page.locator(
                        'button:has-text("编辑"), a:has-text("编辑"), '
                        'span:has-text("编辑"), [class*="edit-btn"]'
                    ).first
                    if await edit_btn.count() > 0:
                        await edit_btn.click()
                        logger.info("✅ 点击了编辑按钮")
                    else:
                        logger.warning("⚠️ 未找到编辑按钮，尝试标题链接")
                        title_btn = page.locator(
                            '[class*="title"] a, a[href*="graphic"], .title'
                        ).first
                        if await title_btn.count() > 0:
                            await title_btn.click()
                            logger.info("✅ 点击了标题链接")
                # 如果有新窗口弹出
                edit_page = await popup_info.value
                logger.info("✅ 编辑页在新窗口中打开")
            except Exception:
                # 没有新窗口，可能是同页跳转
                logger.info("ℹ️ 编辑页在当前窗口打开（非新窗口）")
                edit_page = page

            if edit_page is not page:
                # 新窗口打开，切换到新页面作为后续操作目标
                logger.info("🔀 切换到编辑页窗口")
                await edit_page.wait_for_load_state("networkidle", timeout=30000)
                await edit_page.bring_to_front()
                page = edit_page  # 将编辑页设为主操作页面
            else:
                # 等待当前页面加载
                await asyncio.sleep(5)
                await page.wait_for_load_state("networkidle", timeout=30000)

            # 确认是否跳转到编辑页
            current_url = page.url
            logger.info(f"📍 当前 URL: {current_url}")
            if "/graphic/publish" not in current_url:
                logger.warning("⚠️ 似乎仍在列表页，尝试通过 URL 直接打开")
                # 兜底：尝试用 JS 获取第一篇文章的 URL
                # 先回到列表页来获取链接
                if edit_page and edit_page is not page:
                    # 当前已在编辑页窗口但 URL 不对
                    pass
                # 使用原始列表页获取链接
                try:
                    first_edit_link = await page.evaluate("""
                        () => {
                            const btns = document.querySelectorAll('a');
                            for (const a of btns) {
                                if (a.textContent.includes('编辑') || a.href.includes('graphic')) {
                                    return a.href;
                                }
                            }
                            const rows = document.querySelectorAll('tr, [class*="item"], [class*="row"]');
                            if (rows.length > 0) {
                                const links = rows[0].querySelectorAll('a');
                                for (const a of links) {
                                    if (a.href && a.href.includes('graphic')) {
                                        return a.href;
                                    }
                                }
                            }
                            return null;
                        }
                    """)
                    if first_edit_link:
                        logger.info(f"🔗 JS 获取到链接: {first_edit_link}")
                        await page.goto(first_edit_link, timeout=30000)
                        await asyncio.sleep(5)
                        await page.wait_for_load_state("networkidle", timeout=30000)
                    else:
                        logger.error("❌ JS 也未找到编辑链接，无法进入编辑页")
                except Exception as e:
                    logger.error(f"JS 兜底失败: {e}")

            await save_screenshot("article_page")

            # 4. 检查标题
            logger.info("\n📝 === 标题检查 ===")
            try:
                title_selectors = [
                    'textarea[placeholder*="标题"]',
                    'input[placeholder*="标题"]',
                    'textarea[placeholder*="文章标题"]',
                    '[class*="title"] textarea',
                    '[class*="title"] input',
                ]
                title_value = None
                for sel in title_selectors:
                    try:
                        el = await page.query_selector(sel)
                        if el:
                            title_value = await el.input_value()
                            if title_value:
                                break
                    except Exception:
                        continue

                if title_value:
                    logger.info(f"✅ 标题存在: '{title_value}'")
                    results["title"] = True
                    results["title_text"] = title_value
                else:
                    logger.warning("⚠️ 未找到标题内容")
                    results["title"] = False
            except Exception as e:
                logger.error(f"❌ 检查标题失败: {e}")
                results["title"] = False

            # 5. 检查封面图（标题图）
            logger.info("\n🖼️ === 封面图检查 ===")
            try:
                cover_selectors = [
                    '[class*="cover"] img',
                    'img[class*="cover"]',
                    '[class*="article-cover"] img',
                    '[class*="cover-image"]',
                    'img[alt*="封面"]',
                ]
                cover_found = False
                for sel in cover_selectors:
                    try:
                        imgs = await page.query_selector_all(sel)
                        for img in imgs:
                            src = await img.get_attribute("src")
                            if src and src.strip() and not src.startswith("data:"):
                                logger.info(f"✅ 封面图存在: {src[:80]}")
                                cover_found = True
                                break
                        if cover_found:
                            break
                    except Exception:
                        continue

                # 也检查背景图
                if not cover_found:
                    try:
                        bg_el = await page.query_selector(
                            '[class*="cover"][style*="background"]'
                        )
                        if bg_el:
                            style_val = await bg_el.get_attribute("style")
                            if style_val and "url(" in style_val:
                                logger.info(
                                    f"✅ 封面图存在（背景图）: {style_val[:80]}"
                                )
                                cover_found = True
                    except Exception:
                        pass

                results["cover_image"] = cover_found
                if not cover_found:
                    logger.warning("⚠️ 未找到封面图")
            except Exception as e:
                logger.error(f"❌ 检查封面图失败: {e}")
                results["cover_image"] = False

            # 6. 检查正文插图
            logger.info("\n📷 === 插图检查 ===")
            try:
                editor_imgs = await page.query_selector_all(
                    '.ProseMirror img, [contenteditable] img'
                )
                if editor_imgs:
                    valid_imgs = 0
                    for img in editor_imgs:
                        src = await img.get_attribute("src")
                        if src and src.strip():
                            valid_imgs += 1
                    logger.info(f"✅ 正文插图共 {valid_imgs} 张")
                    results["images"] = valid_imgs > 0
                    results["image_count"] = valid_imgs
                else:
                    logger.warning("⚠️ 未找到正文插图")
                    results["images"] = False
                    results["image_count"] = 0
            except Exception as e:
                logger.error(f"❌ 检查插图失败: {e}")
                results["images"] = False
                results["image_count"] = 0

            # 7. 汇总报告
            logger.info("\n" + "=" * 50)
            logger.info("📊 草稿箱检查报告")
            logger.info("=" * 50)
            logger.info(
                f"📝 标题: {'✅ 有' if results.get('title') else '❌ 无'}"
            )
            if results.get('title_text'):
                logger.info(f"   标题内容: {results['title_text']}")
            logger.info(
                f"🖼️ 标题图（封面）: {'✅ 有' if results.get('cover_image') else '❌ 无'}"
            )
            logger.info(
                f"📷 插图（正文）: {'✅ 有' if results.get('images') else '❌ 无'}"
            )
            if results.get('image_count'):
                logger.info(f"   插图数量: {results['image_count']} 张")
            logger.info("=" * 50)

            all_pass = (
                results.get("title")
                and results.get("cover_image")
                and results.get("images")
            )
            if all_pass:
                logger.info(
                    "🎉 全部检查通过！草稿箱最新文章：有标题、有标题图、有插图"
                )
            else:
                logger.warning("⚠️ 部分检查未通过，请查看上述详情")

            await save_screenshot("final_state")

            # 保持浏览器打开，等待手动关闭
            logger.info(
                "\n⏳ 浏览器保持打开，请手动关闭或按 Enter 键退出..."
            )
            try:
                await asyncio.get_event_loop().run_in_executor(None, input)
            except Exception:
                pass

        except Exception as e:
            logger.error(f"❌ 检查过程出错: {e}")
            await save_screenshot("error")
        finally:
            await browser.close()
            logger.info("🔒 浏览器已关闭")


if __name__ == "__main__":
    asyncio.run(check_draft_box())