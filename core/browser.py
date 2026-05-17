# -*- coding: utf-8 -*-
"""
浏览器管理 - 封装 Playwright 浏览器的启动、关闭和上下文管理
"""
import asyncio
import logging
from typing import Optional

from playwright.async_api import (Browser, BrowserContext, Page,
                                  async_playwright)
from playwright_stealth import Stealth

from config import settings

logger = logging.getLogger(__name__)


class BrowserManager:
    """浏览器管理器 - 负责浏览器的生命周期管理"""

    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def launch(self, headless: bool = None, slow_mo: int = None) -> Page:
        """
        启动浏览器并创建页面

        Args:
            headless: 是否无头模式，None 则使用配置
            slow_mo: 操作延迟（毫秒），None 则使用配置

        Returns:
            创建的 Page 对象
        """
        if headless is None:
            headless = settings.BROWSER_CONFIG["headless"]
        if slow_mo is None:
            slow_mo = settings.BROWSER_CONFIG.get("slow_mo", 100)

        self.playwright = await async_playwright().start()

        logger.info("📱 启动浏览器...")
        self.browser = await self.playwright.chromium.launch(
            headless=headless,
            slow_mo=slow_mo,
            args=settings.BROWSER_CONFIG["args"]
        )

        # 创建上下文（指纹防止被检测）
        self.context = await self.browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN"
        )

        self.page = await self.context.new_page()

        # 应用 stealth 补丁，隐藏自动化浏览器指纹
        await Stealth().apply_stealth(self.page)

        return self.page

    async def close(self):
        """关闭浏览器，清理资源"""
        if self.page:
            try:
                await self.page.close()
            except Exception:
                pass
            self.page = None

        if self.context:
            try:
                await self.context.close()
            except Exception:
                pass
            self.context = None

        if self.browser:
            try:
                await self.browser.close()
            except Exception:
                pass
            self.browser = None

        if self.playwright:
            try:
                await self.playwright.stop()
            except Exception:
                pass
            self.playwright = None

        logger.info("🔒 浏览器已关闭")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
