# -*- coding: utf-8 -*-
"""
头条号发布工具 - 薄封装层
委托给 core/publisher.py 执行核心逻辑

保留此文件以确保旧命令 `python toutiao_publish.py` 仍可工作。
例如: python toutiao_publish.py --title "标题" --content "内容" --cover cover.jpg --debug
"""
import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.publisher import ToutiaoPublisher
from config import settings


def setup_logging(debug: bool = False):
    """配置日志"""
    level = "DEBUG" if debug else settings.LOG_LEVEL
    # 临时设置以便 logging.basicConfig 能读取
    settings.LOG_LEVEL = level
    logging.basicConfig(
        level=getattr(logging, level),
        format=settings.LOG_FORMAT
    )


def main():
    """主入口 - 兼容旧版 CLI 接口"""
    parser = argparse.ArgumentParser(description="头条号自动发布工具")
    parser.add_argument("--title", "-t", required=True, help="文章标题")
    parser.add_argument(
        "--content", "-c", required=True,
        help="文章正文（支持 HTML/Markdown/纯文本路径）"
    )
    parser.add_argument("--cover", "-i", help="封面图片路径（可选）")
    parser.add_argument(
        "--debug", "-d", action="store_true", help="调试模式（浏览器可见）"
    )

    args = parser.parse_args()

    # 调试模式
    if args.debug:
        settings.BROWSER_CONFIG["headless"] = False

    setup_logging(args.debug)

    # 检查 content 是否是文件路径
    content = args.content
    if os.path.isfile(content):
        print(f"📖 正在读取文件: {content}")
        try:
            with open(content, "r", encoding="utf-8") as f:
                content = f.read()
            print(f"📄 文件内容长度: {len(content)} 字符")
        except Exception as e:
            print(f"❌ 读取文件失败: {e}")
            sys.exit(1)

    # cover 参数：如果指定了图片路径，检查是否存在
    cover_image = args.cover
    if cover_image and not os.path.exists(cover_image):
        print(f"❌ 封面图不存在: {cover_image}")
        sys.exit(1)

    publisher = ToutiaoPublisher()

    try:
        success = asyncio.run(publisher.publish(
            title=args.title,
            content=content,
            cover_image=cover_image,
            mode="draft"
        ))
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ 程序异常: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()