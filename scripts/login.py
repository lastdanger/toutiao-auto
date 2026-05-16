# -*- coding: utf-8 -*-
"""
登录脚本 - 头条号扫码登录
"""
import asyncio
import logging
import sys

# 确保项目根目录在 sys.path 中
sys.path.insert(0, ".")

from core.auth import ToutiaoAuth
from config import settings

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)


def main():
    """主入口"""
    auth = ToutiaoAuth()
    try:
        success = asyncio.run(auth.login())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ 程序异常退出: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
