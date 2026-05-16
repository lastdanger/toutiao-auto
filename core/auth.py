# -*- coding: utf-8 -*-
"""
认证模块 - 头条号扫码登录
"""
import asyncio
import logging
import os
import sys

from playwright.async_api import Page

from config import settings, SELECTORS
from core.browser import BrowserManager
from utils.cookie_manager import CookieManager

logger = logging.getLogger(__name__)


class ToutiaoAuth:
    """头条号登录管理"""

    def __init__(self):
        self.browser_manager = BrowserManager()
        self.cookie_manager = CookieManager()
        self.page: Page = None

    async def login(self) -> bool:
        """
        执行扫码登录流程

        Returns:
            是否登录成功
        """
        print("=" * 50)
        print("🚀 头条号登录工具")
        print("=" * 50)
        print(f"\n📍 登录页面: {settings.TOUTIAO_LOGIN_URL}")
        print()

        # 启动浏览器（必须显示界面让用户扫码）
        self.page = await self.browser_manager.launch(headless=False, slow_mo=50)

        try:
            # 打开登录页面
            print("\n🔗 正在打开登录页面...")
            await self.page.goto(
                settings.TOUTIAO_LOGIN_URL,
                timeout=settings.PAGE_LOAD_TIMEOUT * 1000
            )
            await self.page.wait_for_load_state(
                "networkidle",
                timeout=settings.LONG_TIMEOUT * 1000
            )
            await asyncio.sleep(2)

            # 等待用户扫码登录
            login_success = await self._wait_for_login()

            if login_success:
                # 导航到发布页获取完整 Cookie
                print("\n🔄 正在导航到发布页以获取完整Cookie...")
                try:
                    await self.page.goto(
                        settings.TOUTIAO_PUBLISH_URL,
                        timeout=30000
                    )
                    await self.page.wait_for_load_state(
                        "networkidle",
                        timeout=30000
                    )
                    await asyncio.sleep(3)
                except Exception as e:
                    print(f"⚠️ 导航到发布页时出错（不影响登录）: {e}")
                    await asyncio.sleep(3)

                # 保存 Cookie
                cookies = await self.browser_manager.context.cookies()
                self.cookie_manager.save(cookies, settings.TOUTIAO_PUBLISH_URL)

                # 验证 sessionid
                if self.cookie_manager.has_sessionid(cookies):
                    print("\n✅ 登录成功！Cookie已保存（含sessionid）。")
                else:
                    print("\n⚠️ 登录成功，但未检测到sessionid，可能需要重新登录。")

                return True
            else:
                print("\n❌ 登录失败或已取消")
                return False

        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            raise
        finally:
            print("\n按任意键关闭浏览器...")
            input()
            await self.browser_manager.close()

    async def _wait_for_login(self) -> bool:
        """
        等待用户扫码登录

        Returns:
            是否登录成功
        """
        print("\n" + "=" * 50)
        print("📋 登录提示")
        print("=" * 50)
        print("请在浏览器中：")
        print("  1. 如果看到【抖音扫码】按钮，点击它")
        print("  2. 打开抖音APP → 右上角扫一扫")
        print("  3. 扫码完成后等待页面跳转")
        print("=" * 50)
        print("\n⏳ 等待用户扫码登录（超时10分钟）...")

        try:
            while True:
                await asyncio.sleep(1)

                # 检查URL是否跳转到首页
                current_url = self.page.url
                if "profile" in current_url or "publish" in current_url:
                    print(f"\n🔔 检测到登录成功，URL: {current_url}")
                    await asyncio.sleep(2)
                    return True

                # 检查是否出现用户头像元素
                try:
                    avatar = await self.page.query_selector(
                        SELECTORS["user_avatar"]
                    )
                    if avatar:
                        print("\n🔔 检测到用户头像，登录成功！")
                        await asyncio.sleep(2)
                        return True
                except Exception:
                    pass

        except asyncio.CancelledError:
            print("\n⏰ 登录超时")
            return False

        return False

    async def validate_cookie(self) -> bool:
        """
        验证 Cookie 是否有效

        Returns:
            True 表示 Cookie 有效
        """
        cookies = self.cookie_manager.load()
        if not cookies:
            return False

        # 检查 sessionid 是否存在且未过期
        if self.cookie_manager.is_expired(cookies):
            logger.warning("⚠️ Cookie 已过期，需要重新登录")
            return False

        # 通过访问首页验证
        try:
            page = await self.browser_manager.launch(headless=True)
            await self.browser_manager.context.add_cookies(cookies)
            await page.goto(
                settings.TOUTIAO_HOME_URL,
                timeout=settings.TIMEOUT * 1000
            )
            await page.wait_for_load_state("networkidle", timeout=10000)

            if "login" in page.url.lower():
                logger.warning("⚠️ Cookie 已失效，被重定向到登录页")
                return False

            logger.info("✅ Cookie 有效")
            return True
        except Exception as e:
            logger.error(f"❌ Cookie 验证失败: {e}")
            return False
        finally:
            await self.browser_manager.close()
