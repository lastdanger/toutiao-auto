# -*- coding: utf-8 -*-
"""
发布核心模块 - 头条号文章发布逻辑
支持保存草稿和直接发布两种模式
"""
import asyncio
import logging
import os
from typing import List, Optional

from playwright.async_api import Page

from config import settings, SELECTORS
from core.browser import BrowserManager
from core.retry import retry
from utils.cookie_manager import CookieManager
from utils.markdown_parser import MarkdownParser

logger = logging.getLogger(__name__)


class PublishError(Exception):
    """发布异常基类"""
    pass


class LoginExpiredError(PublishError):
    """登录过期"""
    pass


class ElementNotFoundError(PublishError):
    """元素未找到"""
    pass


class ToutiaoPublisher:
    """头条号发布管理器"""

    def __init__(self):
        self.browser_manager = BrowserManager()
        self.cookie_manager = CookieManager()
        self.page: Optional[Page] = None
        self.screenshot_count = 0

    async def publish(
        self,
        title: str,
        content: str,
        cover_image: str = None,
        cover_keyword: str = None,
        images: List[str] = None,
        images_pos: List[int] = None,
        content_format: str = "auto",
        mode: str = "draft"
    ) -> bool:
        """
        发布文章

        Args:
            title: 文章标题
            content: 文章正文（支持 HTML/Markdown/纯文本）
            cover_image: 封面图片本地路径（可选）
            cover_keyword: 免费图库搜索关键词（可选，与 cover_image 互斥）
            images: 正文中插入的图片路径列表（可选）
            images_pos: 每张图片插入的段落位置索引（可选）
            content_format: 内容格式 auto|html|markdown|text
            mode: 发布模式 draft|publish
        """
        print("=" * 50)
        print("🚀 头条号自动发布工具")
        print("=" * 50)
        print(f"\n📝 标题: {title[:50]}")
        print(f"📄 内容长度: {len(content)} 字符")
        print(f"📋 发布模式: {'直接发布' if mode == 'publish' else '保存草稿'}")

        if cover_image:
            print(f"🖼️ 封面图: {cover_image}")
        if images:
            print(f"🖼️ 正文图片: {len(images)} 张")
        print()

        cookies = self.cookie_manager.load()
        if not cookies:
            logger.error("❌ Cookie文件不存在或加载失败，请先运行 login.py 进行登录")
            return False

        content = self._prepare_content(content, content_format)

        try:
            self.page = await self.browser_manager.launch(
                headless=settings.BROWSER_CONFIG["headless"]
            )
            await self.browser_manager.context.add_cookies(cookies)
            logger.info(f"✅ 已加载 {len(cookies)} 个Cookie")

            await self._navigate_to_publish_page()
            await self._fill_title(title)
            await self._fill_content(content)

            if images:
                await self._insert_images(images)

            if cover_keyword:
                result = await self._search_free_cover(cover_keyword)
                if result:
                    print(f"✅ {result}")
                else:
                    logger.warning(f"⚠️ 免费图库搜索失败，封面将使用默认")
            elif cover_image:
                await self._upload_cover(cover_image)

            await self._set_declarations()

            success = await self._save_to_draft() if mode != "publish" else await self._publish_article()

            if success:
                logger.info("\n" + "=" * 50)
                logger.info("✅ 文章已保存到草稿箱！请到头条号后台审核发布" if mode != "publish" else "✅ 文章已发布！")
                logger.info("=" * 50)
                await self._save_screenshot("success")
            else:
                logger.error("❌ 操作失败")
                await self._save_screenshot("failed")

            return success

        except LoginExpiredError:
            logger.error("❌ 登录已过期，请重新登录: python scripts/login.py")
            return False
        except Exception as e:
            logger.error(f"❌ 发布过程出错: {e}")
            await self._save_screenshot("error")
            raise
        finally:
            await self.browser_manager.close()

    # ============================================================
    # 内容准备
    # ============================================================

    def _prepare_content(self, content: str, content_format: str) -> str:
        """将内容转换为 HTML 格式"""
        if content_format == "html":
            return content
        elif content_format == "markdown":
            return MarkdownParser.to_html(content)
        elif content_format == "text":
            return "".join(f"<p>{p}</p>" for p in content.split("\n") if p.strip())
        else:  # auto
            if MarkdownParser.is_markdown(content):
                logger.info("📝 检测到 Markdown 格式，自动转换")
                return MarkdownParser.to_html(content)
            elif "<" in content and ">" in content:
                logger.info("📝 检测到 HTML 格式")
                return content
            else:
                return "".join(f"<p>{p}</p>" for p in content.split("\n") if p.strip())

    # ============================================================
    # 页面导航
    # ============================================================

    async def _navigate_to_publish_page(self):
        """导航到发布页面"""
        logger.info(f"🔗 正在打开: {settings.TOUTIAO_PUBLISH_URL}")
        await self.page.goto(
            settings.TOUTIAO_PUBLISH_URL,
            timeout=settings.PAGE_LOAD_TIMEOUT * 1000
        )
        await self.page.wait_for_load_state(
            "networkidle",
            timeout=settings.LONG_TIMEOUT * 1000
        )

        if "login" in self.page.url.lower():
            raise LoginExpiredError("Cookie已过期，被重定向到登录页")

        logger.info("⏳ 等待SPA渲染...")
        await asyncio.sleep(5)
        logger.info(f"✅ 页面加载完成: {self.page.url}")
        await self._save_screenshot("01_page_loaded")

    # ============================================================
    # 标题填写
    # ============================================================

    async def _close_ai_drawer(self):
        """关闭右侧 AI 创作助手抽屉面板"""
        try:
            drawer_mask = await self.page.query_selector(
                '.byte-drawer-mask, [class*="drawer-mask"], [class*="drawer_mask"]'
            )
            if drawer_mask and await drawer_mask.is_visible():
                close_btn = await self.page.query_selector(
                    '.byte-drawer-wrapper button[class*="close"], '
                    '[class*="drawer"] button[class*="close"]'
                )
                if close_btn and await close_btn.is_visible():
                    await close_btn.dispatch_event("click")
                else:
                    await drawer_mask.dispatch_event("click")
                logger.info("✅ 已关闭 AI 创作助手抽屉")
                await asyncio.sleep(1)
                return True
            return False
        except Exception as e:
            logger.warning(f"⚠️ 关闭 AI 抽屉失败: {e}")
            return False

    @retry(max_attempts=3, delay=2, backoff=2)
    async def _fill_title(self, title: str):
        """填写标题"""
        logger.info("📝 正在填写标题...")
        await self._close_ai_drawer()

        # 找到标题输入框
        title_input = None
        for selector in SELECTORS.get("title_input", []):
            try:
                el = await self.page.wait_for_selector(selector, timeout=3000)
                if el and await el.is_visible():
                    title_input = el
                    logger.info(f"✅ 找到标题输入框: {selector}")
                    break
            except Exception:
                continue

        if not title_input:
            try:
                title_input = self.page.get_by_placeholder("标题")
                await title_input.wait_for(timeout=5000)
            except Exception:
                raise ElementNotFoundError("未找到标题输入框")

        # 填写标题
        escaped = title.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
        try:
            await title_input.click()
            await asyncio.sleep(0.3)
            await title_input.fill(title)
        except Exception:
            logger.warning("⚠️ fill() 失败，尝试 keyboard.type()")

        await asyncio.sleep(0.5)
        actual_value = ""
        try:
            actual_value = await title_input.input_value()
        except Exception:
            pass

        if not actual_value:
            logger.warning("⚠️ 标题为空，使用 JS 原生方式注入...")
            await title_input.evaluate(f"""(el) => {{
                const setter = Object.getOwnPropertyDescriptor(
                    window.HTMLTextAreaElement.prototype, 'value'
                )?.set;
                if (setter) setter.call(el, `{escaped}`);
                else el.value = `{escaped}`;
                el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                el.dispatchEvent(new FocusEvent('blur', {{ bubbles: true }}));
            }}""")
            await asyncio.sleep(0.5)
            try:
                actual_value = await title_input.input_value()
            except Exception:
                pass

        await title_input.evaluate("el => el.dispatchEvent(new FocusEvent('blur', { bubbles: true }))")
        await asyncio.sleep(0.5)
        logger.info(f"📝 标题最终值: '{actual_value}'")
        await self._save_screenshot("02_title_filled")

    # ============================================================
    # 正文填写
    # ============================================================

    @retry(max_attempts=3, delay=2, backoff=2)
    async def _fill_content(self, content: str):
        """将 HTML 内容注入 ProseMirror 编辑器"""
        logger.info("📄 正在填写正文...")

        editor = None
        for selector in SELECTORS.get("content_editor", []):
            try:
                el = await self.page.wait_for_selector(selector, timeout=5000)
                if el and await el.is_visible():
                    editor = el
                    logger.info(f"✅ 找到编辑器: {selector}")
                    break
            except Exception:
                continue

        if not editor:
            raise ElementNotFoundError("未找到正文编辑器")

        try:
            await editor.click(force=True)
        except Exception:
            await editor.evaluate("el => el.click()")
        await asyncio.sleep(0.5)

        escaped_html = content.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")

        # 优先尝试通过 ProseMirror API 注入（正确驱动内部状态）
        inject_js = f"""
        (() => {{
            const editor = document.querySelector('.ProseMirror');
            if (!editor) return -2;
            
            // 尝试通过 ProseMirror view 的 dispatch 正确插入内容
            const pmView = editor._pmView || editor.pmView || editor.__vue__?.$editor?.view;
            if (pmView && pmView.dispatch) {{
                try {{
                    const schema = pmView.state.schema;
                    const tempDiv = document.createElement('div');
                    tempDiv.innerHTML = `{escaped_html}`;
                    // 使用 DOMParser 将 HTML 转为 ProseMirror 文档节点
                    const parser = window.DOMParser?.fromSchema?.(schema);
                    if (parser) {{
                        const doc = parser.parse(tempDiv);
                        const tr = pmView.state.tr.replaceWith(0, pmView.state.doc.content.size, doc.content);
                        pmView.dispatch(tr);
                        return pmView.state.doc.textContent.length;
                    }}
                }} catch(e) {{ console.warn('ProseMirror API 注入失败:', e); }}
            }}
            
            // 检测框架（Vue/React），尝试触发受控组件更新
            const vueApp = editor.__vue_app__ || editor.__vue__;
            const reactFiber = editor._reactRootContainer || editor._reactInternals;
            
            // Fallback: 直接操作 DOM（内嵌 HTML）
            editor.innerHTML = '';
            const fragment = document.createDocumentFragment();
            const temp = document.createElement('div');
            temp.innerHTML = `{escaped_html}`;
            while (temp.firstChild) fragment.appendChild(temp.firstChild);
            editor.appendChild(fragment);
            
            // 触发多种事件确保框架捕获变更
            ['input', 'change', 'compositionend', 'focusout'].forEach(t => {{
                editor.dispatchEvent(new Event(t, {{ bubbles: true }}));
            }});
            // 额外触发 blur 和 keyup 模拟真实用户输入
            setTimeout(() => {{
                editor.dispatchEvent(new FocusEvent('blur', {{ bubbles: true }}));
                editor.dispatchEvent(new KeyboardEvent('keyup', {{ bubbles: true }}));
            }}, 50);
            
            return editor.innerText.length;
        }})()
        """

        try:
            char_count = await self.page.evaluate(inject_js)
            if char_count == -2:
                raise Exception("未找到 ProseMirror 编辑器")
            logger.info(f"✅ 正文已注入，字数: {char_count}")
            await asyncio.sleep(2)
        except Exception as e:
            logger.warning(f"⚠️ JS注入失败: {e}，尝试键盘输入...")
            await editor.click(force=True)
            await asyncio.sleep(0.3)
            await self.page.keyboard.press("Control+a")
            await asyncio.sleep(0.2)
            # 键盘逐字输入备选路径
            try:
                await self.page.keyboard.type(content, delay=5)
                logger.info("✅ 键盘输入完成")
            except Exception as ke:
                logger.error(f"❌ 键盘输入也失败: {ke}")

        # 注入后触发 body 级别的焦点切换，确保框架完成状态更新
        try:
            await self.page.evaluate("""
            () => {
                const editor = document.querySelector('.ProseMirror');
                if (editor) {
                    editor.dispatchEvent(new FocusEvent('focus', { bubbles: true }));
                    editor.dispatchEvent(new FocusEvent('blur', { bubbles: true }));
                }
                document.body.click();
            }
            """)
            await asyncio.sleep(0.5)
        except Exception:
            pass

        await self._save_screenshot("03_content_filled")

    # ============================================================
    # 正文图片插入
    # ============================================================

    async def _insert_images(self, images: List[str]):
        """
        在正文中插入图片

        流程: 点击工具栏图片按钮 → 弹窗 → file input 上传 → 点「确定」插入编辑器
        """
        valid_images = [p for p in images if os.path.exists(p)]
        if not valid_images:
            logger.warning("⚠️ 没有有效图片可插入")
            return

        logger.info(f"🖼️ 正在插入 {len(valid_images)} 张图片...")

        # Step 1: 点击工具栏图片按钮
        img_btn_clicked = False
        syl_selectors = [
            '.syl-toolbar-tool.image button.syl-toolbar-button',
            '.syl-toolbar-tool.image button',
            'div.syl-toolbar-tool.image button',
        ]
        for selector in syl_selectors:
            try:
                btn = await self.page.wait_for_selector(selector, timeout=3000)
                if btn and await btn.is_visible():
                    await btn.evaluate("el => el.click()")
                    logger.info(f"✅ 点击图片按钮: {selector}")
                    img_btn_clicked = True
                    break
            except Exception:
                continue

        if not img_btn_clicked:
            # JS 兜底
            clicked = await self.page.evaluate("""
            () => {
                const toolbar = document.querySelector('.syl-editor-toolbar');
                if (!toolbar) return false;
                for (const el of toolbar.querySelectorAll('[class*="image"], button')) {
                    if (el.className && el.className.includes('image')) {
                        (el.querySelector('button') || el).click();
                        return true;
                    }
                }
                return false;
            }
            """)
            if clicked:
                logger.info("✅ 通过JS找到并点击图片按钮")
                img_btn_clicked = True

        if not img_btn_clicked:
            logger.warning("⚠️ 未找到图片按钮")

        await asyncio.sleep(2)

        # Step 2: 找到 file input 上传图片
        file_input = None
        for selector in ['input[type="file"]', 'input[accept*="image"]']:
            try:
                file_input = await self.page.query_selector(selector)
                if file_input:
                    logger.info(f"✅ 找到图片上传 input: {selector}")
                    break
            except Exception:
                continue

        if file_input:
            abs_paths = [os.path.abspath(p) for p in valid_images]
            await file_input.set_input_files(abs_paths)
            logger.info(f"✅ 已上传 {len(valid_images)} 张图片到弹窗")
            await asyncio.sleep(6)
        else:
            logger.warning("⚠️ 未找到图片上传 input")
            return

        # Step 3: 点击「确定」按钮
        logger.info("🔍 查找弹窗中的「确定」按钮...")
        confirm_clicked = False
        for selector in [
            'button:has-text("确定")',
            'button.byte-btn-primary:has-text("确定")',
            '.byte-btn-primary',
        ]:
            try:
                btn = await self.page.query_selector(selector)
                if btn and await btn.is_visible():
                    await btn.evaluate("el => el.click()")
                    logger.info(f"✅ 点击「确定」按钮")
                    confirm_clicked = True
                    await asyncio.sleep(3)
                    break
            except Exception:
                continue

        if not confirm_clicked:
            logger.warning("⚠️ 未找到「确定」按钮，图片可能未插入编辑器")

        # Step 4: 等待图片出现在编辑器中
        logger.info("⏳ 等待图片出现在编辑器中...")
        for attempt in range(15):
            await asyncio.sleep(2)
            try:
                img_count = await self.page.evaluate(
                    "() => document.querySelectorAll('.ProseMirror img').length"
                )
                if img_count >= len(valid_images):
                    logger.info(f"✅ 所有 {len(valid_images)} 张图片已出现在编辑器中")
                    break
            except Exception:
                pass

        # 触发 React 状态同步
        await self.page.evaluate("""
        () => {
            const editor = document.querySelector('.ProseMirror');
            if (editor) {
                editor.dispatchEvent(new Event('input', { bubbles: true }));
                editor.dispatchEvent(new Event('change', { bubbles: true }));
                editor.dispatchEvent(new Event('blur', { bubbles: true }));
            }
        }
        """)
        await self._save_screenshot("04_images_inserted")

    # ============================================================
    # 封面上传
    # ============================================================

    async def _search_free_cover(self, keyword: str) -> Optional[str]:
        """
        从免费图库搜索并选择封面图

        流程: 点击封面区域 → 切换到「免费图库」tab → 输入关键词搜索 →
              点击第一张搜索结果 → 确认

        Returns:
            返回选择结果描述（成功时）或 None（失败时）
        """
        logger.info(f"🔍 免费图库搜索关键词: '{keyword}'")

        # 1. 点击封面区域
        clicked = False
        for selector in SELECTORS.get("cover_add_area", []):
            try:
                cover_area = await self.page.wait_for_selector(selector, timeout=3000)
                if cover_area and await cover_area.is_visible():
                    try:
                        await cover_area.click(force=True)
                    except Exception:
                        await cover_area.evaluate("el => el.click()")
                    clicked = True
                    logger.info(f"✅ 点击封面区域: {selector}")
                    break
            except Exception:
                continue

        if not clicked:
            logger.warning("⚠️ 未找到封面添加区域")
            return None

        await asyncio.sleep(2)

        # 2. 切换到「免费图库」tab
        tab_found = False
        for selector in SELECTORS.get("free_image_tab", []):
            try:
                tab = await self.page.wait_for_selector(selector, timeout=3000)
                if tab and await tab.is_visible():
                    await tab.click(force=True)
                    logger.info(f"✅ 切换到免费图库: {selector}")
                    tab_found = True
                    break
            except Exception:
                continue

        if not tab_found:
            logger.warning("⚠️ 未找到「免费图库」tab")
            return None

        await asyncio.sleep(1)

        # 3. 输入搜索关键词
        search_input = None
        for selector in SELECTORS.get("free_image_search_input", []):
            try:
                search_input = await self.page.wait_for_selector(selector, timeout=3000)
                if search_input and await search_input.is_visible():
                    break
            except Exception:
                continue

        if not search_input:
            logger.warning("⚠️ 未找到搜索输入框")
            return None

        await search_input.click()
        await search_input.fill(keyword)
        logger.info(f"✅ 已输入搜索关键词: {keyword}")
        await asyncio.sleep(0.5)

        # 4. 点击搜索按钮
        search_btn_clicked = False
        for selector in SELECTORS.get("free_image_search_btn", []):
            try:
                btn = await self.page.wait_for_selector(selector, timeout=3000)
                if btn and await btn.is_visible():
                    await btn.click(force=True)
                    logger.info("✅ 已点击搜索按钮")
                    search_btn_clicked = True
                    break
            except Exception:
                continue

        if not search_btn_clicked:
            # 尝试按回车
            await search_input.press("Enter")
            logger.info("ℹ️ 已按回车键触发搜索")

        await asyncio.sleep(3)

        # 5. 选择第一张搜索结果
        image_selected = False
        for selector in SELECTORS.get("free_image_first_item", []):
            try:
                img = await self.page.wait_for_selector(selector, timeout=5000)
                if img and await img.is_visible():
                    await img.click(force=True)
                    logger.info(f"✅ 已选择搜索结果: {selector}")
                    image_selected = True
                    break
            except Exception:
                continue

        if not image_selected:
            logger.warning("⚠️ 未找到搜索结果图片")
            return None

        await asyncio.sleep(1)

        # 6. 点击确认按钮
        confirm_clicked = False
        for selector in SELECTORS.get("free_image_confirm_btn", []):
            try:
                btn = await self.page.wait_for_selector(selector, timeout=3000)
                if btn and await btn.is_visible():
                    await btn.click(force=True)
                    logger.info(f"✅ 已确认封面选择: {selector}")
                    confirm_clicked = True
                    break
            except Exception:
                continue

        if not confirm_clicked:
            logger.warning("⚠️ 未找到确认按钮")

        await asyncio.sleep(2)
        await self._save_screenshot("05_cover_free_image")
        return f"免费图库: {keyword}"

    async def _upload_cover(self, image_path: str):
        """
        上传封面图（本地文件）

        流程: 点击封面区域 → 弹窗默认「上传图片」tab → file input 上传 → 点「确定」
        """
        if not os.path.exists(image_path):
            logger.warning(f"⚠️ 封面图不存在: {image_path}")
            return

        logger.info(f"🖼️ 正在上传封面: {image_path}")

        # 1. 点击封面区域
        clicked = False
        for selector in SELECTORS.get("cover_add_area", []):
            try:
                cover_area = await self.page.wait_for_selector(selector, timeout=3000)
                if cover_area and await cover_area.is_visible():
                    try:
                        await cover_area.click(force=True)
                    except Exception:
                        await cover_area.evaluate("el => el.click()")
                    clicked = True
                    logger.info(f"✅ 点击封面区域: {selector}")
                    break
            except Exception:
                continue

        if not clicked:
            logger.warning("⚠️ 未找到封面添加区域")
            return

        await asyncio.sleep(2)

        # 2. 在弹窗中上传封面
        uploaded = False
        for attempt in range(3):
            file_inputs = await self.page.query_selector_all(
                'input[type="file"], input[accept*="image"]'
            )
            for fi in file_inputs:
                try:
                    await fi.set_input_files(image_path)
                    uploaded = True
                    break
                except Exception:
                    pass
            if uploaded:
                logger.info("✅ 封面图片已上传")
                break
            # 可能需要先点击「本地上传」
            try:
                local_btn = await self.page.wait_for_selector(
                    'button:has-text("本地上传"), span:has-text("本地上传")',
                    timeout=2000
                )
                if local_btn and await local_btn.is_visible():
                    await local_btn.click()
                    await asyncio.sleep(1)
            except Exception:
                pass
            await asyncio.sleep(1)

        if uploaded:
            await asyncio.sleep(5)
            try:
                await self.page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass

            # 点击「确定」
            for attempt in range(5):
                try:
                    confirm_btn = await self.page.wait_for_selector(
                        'button:has-text("确定"), button:has-text("确认"), '
                        'button.byte-btn-primary, [class*="footer"] button:has-text("确定")',
                        timeout=3000
                    )
                    if confirm_btn and await confirm_btn.is_visible():
                        try:
                            await confirm_btn.click(force=True)
                        except Exception:
                            await confirm_btn.evaluate("el => el.click()")
                        logger.info("✅ 已确认封面选择")
                        await asyncio.sleep(2)
                        break
                except Exception:
                    pass
                await asyncio.sleep(1)

        await self._save_screenshot("05_cover_uploaded")

    # ============================================================
    # 声明设置
    # ============================================================

    async def _set_declarations(self):
        """设置声明选项"""
        logger.info("📋 设置声明选项...")

        # 取消勾选「引用AI」
        try:
            checkboxes = await self.page.query_selector_all('[role="checkbox"]')
            for cb in checkboxes:
                text = await cb.evaluate(
                    "el => el.closest('label, div, span')?.textContent || el.textContent"
                )
                if "引用 AI" in text or "引用AI" in text:
                    if await cb.is_checked():
                        await cb.click()
                    logger.info("✅ 「引用AI」未勾选")
        except Exception as e:
            logger.info(f"ℹ️ 引用AI检查跳过: {e}")

        # 选择「个人观点仅供参考」
        try:
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(1)
            personal_opinion = await self.page.query_selector('text=个人观点仅供参考')
            if personal_opinion:
                parent = await personal_opinion.evaluate_handle(
                    "el => el.closest('[role=\"radio\"], [cursor=\"pointer\"], label, div[class*=\"radio\"]')"
                )
                if parent:
                    try:
                        await parent.evaluate("el => el.click()")
                    except Exception:
                        await personal_opinion.click(force=True)
                logger.info("✅ 已选择「个人观点仅供参考」")
        except Exception as e:
            logger.info(f"ℹ️ 个人观点声明跳过: {e}")

        await self._save_screenshot("06_declarations_set")

    # ============================================================
    # 保存草稿
    # ============================================================

    async def _save_to_draft(self) -> bool:
        """保存到草稿箱"""
        logger.info("💾 保存草稿...")

        # ============================================================
        # Step 0: 保存前检查标题
        # ============================================================
        logger.info("🔍 保存前最终检查标题...")
        try:
            title_input = await self.page.query_selector(
                'textarea[placeholder*="标题"], input[placeholder*="标题"]'
            )
            if title_input:
                current_title = await title_input.input_value()
                logger.info(f"  当前标题值: '{current_title}'")
                if not current_title:
                    logger.warning("⚠️ 标题为空，重新填写...")
                    await title_input.click()
                    await asyncio.sleep(0.3)
                    await self.page.keyboard.type("[自动发布] 标题占位", delay=20)
                    await asyncio.sleep(0.5)
        except Exception as e:
            logger.warning(f"⚠️ 最终标题检查失败: {e}")

        # ============================================================
        # Step 1: 触发 React 状态同步
        # ============================================================
        logger.info("📝 触发 React 状态同步...")
        try:
            await self.page.evaluate("""
            () => {
                const title = document.querySelector('textarea[placeholder*="标题"], input[placeholder*="标题"]');
                if (title) title.dispatchEvent(new FocusEvent('blur', { bubbles: true }));
                const editor = document.querySelector('.ProseMirror');
                if (editor) {
                    editor.dispatchEvent(new FocusEvent('blur', { bubbles: true }));
                    editor.dispatchEvent(new Event('input', { bubbles: true }));
                    editor.dispatchEvent(new Event('compositionend', { bubbles: true }));
                }
                // 点击 body 确保所有焦点变化完成
                document.body.click();
            }
            """)
            logger.info("✅ 已触发 blur + compositionend 事件")
        except Exception as e:
            logger.warning(f"⚠️ blur 触发异常: {e}")

        await asyncio.sleep(2)

        # ============================================================
        # Step 2: 方案A — 直接点击「存草稿」按钮（优先方案）
        # ============================================================
        draft_saved = False
        draft_btn_clicked = False
        
        logger.info("🔍 方案A: 尝试直接点击「存草稿/保存草稿」按钮...")
        draft_btn_selectors = [
            'button:has-text("存草稿")',
            'button:has-text("保存草稿")',
            'button:has-text("保存为草稿")',
            'button:has-text("草稿")',
        ]
        for selector in draft_btn_selectors:
            try:
                btn = await self.page.query_selector(selector)
                if btn and await btn.is_visible():
                    disabled = False
                    try:
                        disabled = await btn.is_disabled()
                    except Exception:
                        pass
                    if not disabled:
                        await btn.click(force=True)
                        logger.info(f"✅ 已点击「{selector.split(chr(34))[1] if chr(34) in selector else '存草稿'}」按钮")
                        draft_btn_clicked = True
                        break
            except Exception:
                continue
        
        if draft_btn_clicked:
            await asyncio.sleep(3)
            await self._save_screenshot("07_draft_btn_clicked")
            
            # 检查失败提示
            failed = await self._check_save_failure()
            if failed:
                logger.warning("⚠️ 方案A 检测到保存失败，尝试方案B...")
            else:
                # 检查成功提示
                for attempt in range(10):
                    try:
                        for pattern in ['草稿已保存', '已自动保存', '保存成功', '草稿保存成功']:
                            indicator = await self.page.query_selector(f'text={pattern}')
                            if indicator and await indicator.is_visible():
                                logger.info(f"✅ 方案A 成功: 检测到 '{pattern}'")
                                draft_saved = True
                                break
                    except Exception:
                        pass
                    if draft_saved:
                        break
                    
                    # 检查 pgc_id
                    if "pgc_id=" in self.page.url:
                        logger.info("✅ 方案A 成功: URL 包含 pgc_id")
                        draft_saved = True
                        break
                    
                    await asyncio.sleep(2)

        # ============================================================
        # Step 3: 方案B — 点击「预览」间接触发自动保存（备选方案）
        # ============================================================
        if not draft_saved:
            logger.info("🔍 方案B: 尝试点击「预览」触发自动保存...")
            preview_clicked = False
            for attempt in range(3):
                try:
                    preview_btn = await self.page.query_selector(
                        'button:has-text("预览"):not(:has-text("发布"))'
                    )
                    if preview_btn and await preview_btn.is_visible():
                        disabled = False
                        try:
                            disabled = await preview_btn.is_disabled()
                        except Exception:
                            pass
                        if not disabled:
                            await preview_btn.click(force=True)
                            logger.info(f"✅ 已点击「预览」按钮 (尝试 {attempt + 1})")
                            preview_clicked = True
                            await asyncio.sleep(2)
                            break
                except Exception:
                    pass
                await asyncio.sleep(1)

            if preview_clicked:
                await asyncio.sleep(3)
                await self._save_screenshot("07_preview_opened")
                try:
                    close_btn = await self.page.query_selector(
                        'button:has-text("关闭"), button:has-text("×"), [class*="close"]'
                    )
                    if close_btn and await close_btn.is_visible():
                        await close_btn.click()
                        logger.info("✅ 已关闭预览弹窗")
                        await asyncio.sleep(2)
                except Exception:
                    pass

                await self._save_screenshot("07_after_preview")

                # 检查失败提示
                failed = await self._check_save_failure()
                if failed:
                    logger.warning("⚠️ 方案B 检测到保存失败")

        # ============================================================
        # Step 4: 统一等待保存确认（含失败检测）
        # ============================================================
        if not draft_saved:
            logger.info("⏳ 等待保存确认（含失败检测）...")
            for attempt in range(15):
                # 先检测失败
                failed = await self._check_save_failure()
                if failed:
                    logger.error(f"❌ 在第 {attempt + 1} 次检查时检测到保存失败")
                    await self._save_screenshot("08_save_failed")
                    return False

                # 检测成功
                try:
                    for pattern in ['草稿已保存', '已自动保存', '保存成功', '草稿保存成功', '自动保存成功']:
                        indicator = await self.page.query_selector(f'text={pattern}')
                        if indicator and await indicator.is_visible():
                            logger.info(f"✅ 检测到保存成功提示: '{pattern}'")
                            draft_saved = True
                            break
                except Exception:
                    pass

                if draft_saved:
                    break

                # 检测弹窗/Toast
                try:
                    popups = await self.page.query_selector_all(
                        '[class*="message"], [class*="toast"], [class*="notice"], [class*="tip"], '
                        '[class*="snackbar"], [role="alert"]'
                    )
                    for popup in popups:
                        text = await popup.inner_text()
                        if any(kw in text for kw in ['成功', '保存', '草稿']):
                            logger.info(f"✅ 检测到弹窗成功提示: '{text[:80]}'")
                            draft_saved = True
                            break
                except Exception:
                    pass

                if draft_saved:
                    break

                # 检查 pgc_id
                if "pgc_id=" in self.page.url:
                    import re
                    pgc_match = re.search(r'pgc_id=(\d+)', self.page.url)
                    logger.info(f"✅ URL 包含 pgc_id={pgc_match.group(1)}")
                    draft_saved = True
                    break

                await asyncio.sleep(2)

        # ============================================================
        # Step 5: 结果处理
        # ============================================================
        if draft_saved:
            await self._save_screenshot("08_draft_saved")
            return True

        # 最终失败检测
        final_failed = await self._check_save_failure()
        if final_failed:
            logger.error("❌ 最终检测确认保存失败")
            await self._save_screenshot("08_save_failed_final")
            return False

        # 最终检查 pgc_id（兜底）
        try:
            if "pgc_id=" in self.page.url:
                import re
                pgc_match = re.search(r'pgc_id=(\d+)', self.page.url)
                logger.info(f"✅ 最终确认 pgc_id={pgc_match.group(1)}")
                return True
        except Exception:
            pass

        logger.warning("⚠️ 未检测到明确的保存成功或失败提示，视为保存失败")
        await self._save_screenshot("08_save_unknown")
        return False

    async def _check_save_failure(self) -> bool:
        """
        检查页面上是否出现保存失败的提示

        Returns:
            True 表示检测到失败，False 表示未检测到失败
        """
        failure_patterns = [
            '保存失败',
            '发布失败',
            '网络异常',
            '网络错误',
            '请稍后重试',
            '操作失败',
            '提交失败',
            '内容不能为空',
            '标题不能为空',
            '参数错误',
            '系统繁忙',
            '服务器错误',
            '请检查网络',
        ]

        try:
            # 检查特定文本节点
            for pattern in failure_patterns:
                indicator = await self.page.query_selector(f'text={pattern}')
                if indicator and await indicator.is_visible():
                    logger.error(f"🔴 检测到失败提示: '{pattern}'")
                    return True

            # 检查弹窗/Toast 中的失败文本
            popups = await self.page.query_selector_all(
                '[class*="message"], [class*="toast"], [class*="notice"], [class*="tip"], '
                '[class*="snackbar"], [role="alert"], [class*="error"]'
            )
            for popup in popups:
                try:
                    text = await popup.inner_text()
                    for kw in ['失败', '错误', '异常', '不能为空']:
                        if kw in text:
                            logger.error(f"🔴 弹窗中检测到失败关键词: '{text[:80]}'")
                            return True
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"⚠️ 失败检测异常: {e}")

        return False

    # ============================================================
    # 直接发布
    # ============================================================

    async def _publish_article(self) -> bool:
        """直接发布文章"""
        logger.info("🚀 正在发布文章...")

        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(2)

        # 点击发布按钮
        try:
            publish_btn = await self.page.wait_for_selector(
                SELECTORS.get("publish_btn", 'button:has-text("发布"):not([disabled])'),
                timeout=10000
            )
            if publish_btn and await publish_btn.is_visible():
                try:
                    await publish_btn.click(force=True)
                except Exception:
                    await publish_btn.evaluate("el => el.click()")
                logger.info("✅ 已点击「发布」按钮")
        except Exception:
            buttons = await self.page.query_selector_all('button')
            for btn in buttons:
                text = await btn.inner_text()
                if "发布" in text and "预览" not in text:
                    if not await btn.is_disabled():
                        await btn.click()
                        logger.info("✅ 已点击「发布」按钮（文本匹配）")
                        break

        await asyncio.sleep(3)

        # 确认发布弹窗
        try:
            confirm_btn = await self.page.wait_for_selector(
                SELECTORS.get(
                    "confirm_publish_btn",
                    'button:has-text("确认发布"), button.byte-btn-primary:has-text("发布")'
                ),
                timeout=10000
            )
            if confirm_btn and await confirm_btn.is_visible():
                try:
                    await confirm_btn.click(force=True)
                except Exception:
                    await confirm_btn.evaluate("el => el.click()")
                logger.info("✅ 已点击「确认发布」")
        except Exception:
            pass

        logger.info("⏳ 等待发布完成...")
        await asyncio.sleep(5)

        try:
            await self.page.wait_for_load_state("networkidle", timeout=30000)
            if "draft" in self.page.url or "manage" in self.page.url:
                logger.info("✅ 发布成功，已跳转到管理页")
                return True
        except Exception:
            pass

        success_text = await self.page.query_selector('text=发布成功, text=提交成功')
        if success_text:
            logger.info("✅ 检测到发布成功提示")
            return True

        logger.info("ℹ️ 发布流程已完成，请到头条号后台确认")
        return True

    # ============================================================
    # 截图工具
    # ============================================================

    async def _save_screenshot(self, name: str):
        """保存调试截图"""
        # headless 模式下始终截图（便于远程调试），非 headless 模式只在错误时截图
        if not settings.BROWSER_CONFIG["headless"]:
            if not settings.SCREENSHOT_ON_ERROR and "error" not in name:
                return

        self.screenshot_count += 1
        os.makedirs(settings.SCREENSHOT_DIR, exist_ok=True)
        path = os.path.join(
            settings.SCREENSHOT_DIR,
            f"{self.screenshot_count:02d}_{name}.png"
        )
        try:
            await self.page.screenshot(path=path, full_page=True)
            logger.debug(f"📸 截图已保存: {os.path.basename(path)}")
        except Exception as e:
            logger.warning(f"截图失败: {e}")
