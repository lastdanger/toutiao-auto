# -*- coding: utf-8 -*-
"""
配置管理 - 集中管理所有配置项
"""
import os
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Settings:
    """应用配置"""

    # 路径配置
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    COOKIE_FILE: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "toutiao_cookies.json"
    )

    # URL 配置
    TOUTIAO_LOGIN_URL: str = "https://mp.toutiao.com/auth/page/login/"
    TOUTIAO_PUBLISH_URL: str = "https://mp.toutiao.com/profile_v4/graphic/publish"
    TOUTIAO_HOME_URL: str = "https://mp.toutiao.com/profile_v4/manage/draft"

    # 超时配置（秒）
    TIMEOUT: int = 30
    LONG_TIMEOUT: int = 120
    PAGE_LOAD_TIMEOUT: int = 60

    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(levelname)s - %(message)s"

    # 浏览器配置
    BROWSER_CONFIG: Dict = field(default_factory=lambda: {
        "headless": True,
        "slow_mo": 100,
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
        ]
    })

    # 调试配置
    DEBUG: bool = os.getenv("DEBUG", "0") == "1"
    SCREENSHOT_ON_ERROR: bool = True
    SCREENSHOT_DIR: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "debug_screenshots"
    )

    # 重试配置
    RETRY_MAX_ATTEMPTS: int = 3
    RETRY_DELAY: int = 2
    RETRY_BACKOFF: int = 2

    # 发布模式
    PUBLISH_MODES: List[str] = field(default_factory=lambda: ["draft", "publish"])

    def update_from_env(self):
        """从环境变量更新配置"""
        if os.getenv("DEBUG"):
            self.DEBUG = os.getenv("DEBUG") == "1"
        if os.getenv("LOG_LEVEL"):
            self.LOG_LEVEL = os.getenv("LOG_LEVEL")
        if os.getenv("HEADLESS"):
            self.BROWSER_CONFIG["headless"] = os.getenv("HEADLESS") == "1"


# 全局单例
settings = Settings()
settings.update_from_env()
