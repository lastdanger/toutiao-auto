# -*- coding: utf-8 -*-
"""
向后兼容的顶层配置模块。

此文件仅用于旧脚本的 `import config` 导入方式。
所有配置定义已迁移至 config/settings.py 和 config/selectors.py。

新代码请使用:
    from config import settings, SELECTORS
"""

# 所有配置从 config/ 包导入（单一定义源）
from config import (
    BASE_DIR, COOKIE_FILE,
    TOUTIAO_LOGIN_URL, TOUTIAO_PUBLISH_URL, TOUTIAO_HOME_URL,
    TIMEOUT, LONG_TIMEOUT, PAGE_LOAD_TIMEOUT,
    SELECTORS, SELECTORS_OLD,
    LOG_LEVEL, LOG_FORMAT,
    BROWSER_CONFIG,
    DEBUG, SCREENSHOT_ON_ERROR, SCREENSHOT_DIR,
)