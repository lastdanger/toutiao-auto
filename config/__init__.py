# -*- coding: utf-8 -*-
"""
配置模块 - 兼容新旧两种导入方式

新代码使用:
    from config import settings, SELECTORS

旧代码使用:
    import config
    config.COOKIE_FILE  (等原有属性)
"""
from config.settings import Settings, settings
from config.selectors import SELECTORS

# ========== 向后兼容：所有顶层变量从 settings/settings/selectors 导入，消除重复定义 ==========
BASE_DIR = settings.BASE_DIR
COOKIE_FILE = settings.COOKIE_FILE

TOUTIAO_LOGIN_URL = settings.TOUTIAO_LOGIN_URL
TOUTIAO_PUBLISH_URL = settings.TOUTIAO_PUBLISH_URL
TOUTIAO_HOME_URL = settings.TOUTIAO_HOME_URL

TIMEOUT = settings.TIMEOUT
LONG_TIMEOUT = settings.LONG_TIMEOUT
PAGE_LOAD_TIMEOUT = settings.PAGE_LOAD_TIMEOUT

LOG_LEVEL = settings.LOG_LEVEL
LOG_FORMAT = settings.LOG_FORMAT

BROWSER_CONFIG = settings.BROWSER_CONFIG

DEBUG = settings.DEBUG
SCREENSHOT_ON_ERROR = settings.SCREENSHOT_ON_ERROR
SCREENSHOT_DIR = settings.SCREENSHOT_DIR

# 旧版扁平选择器（兼容依赖 config.SELECTORS_OLD 的旧脚本）
SELECTORS_OLD = SELECTORS

__all__ = [
    "Settings", "settings", "SELECTORS",
    # 向后兼容
    "COOKIE_FILE", "TOUTIAO_LOGIN_URL", "TOUTIAO_PUBLISH_URL", "TOUTIAO_HOME_URL",
    "TIMEOUT", "LONG_TIMEOUT", "PAGE_LOAD_TIMEOUT",
    "SELECTORS_OLD", "LOG_LEVEL", "LOG_FORMAT",
    "BROWSER_CONFIG", "DEBUG", "SCREENSHOT_ON_ERROR", "SCREENSHOT_DIR",
]
