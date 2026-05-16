# -*- coding: utf-8 -*-
"""
头条号登录工具 - 薄封装层
委托给 scripts/login.py 执行核心逻辑（使用新版 core/auth.py）

保留此文件以确保旧命令 `python toutiao_login.py` 仍可工作。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from scripts.login import main

if __name__ == "__main__":
    main()