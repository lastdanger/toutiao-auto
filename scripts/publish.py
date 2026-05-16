# -*- coding: utf-8 -*-
"""
发布脚本 - 头条号文章发布
支持保存草稿和直接发布两种模式
"""
import argparse
import asyncio
import logging
import os
import sys

# 确保项目根目录在 sys.path 中
sys.path.insert(0, ".")

from core.publisher import ToutiaoPublisher
from config import settings


def setup_logging(debug: bool = False):
    """配置日志"""
    level = "DEBUG" if debug else settings.LOG_LEVEL
    logging.basicConfig(
        level=getattr(logging, level),
        format=settings.LOG_FORMAT
    )


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="头条号自动发布工具 - 支持保存草稿和直接发布"
    )

    parser.add_argument(
        "--title", "-t",
        required=True,
        help="文章标题"
    )
    parser.add_argument(
        "--content", "-c",
        required=True,
        help="文章正文（支持 HTML/Markdown/纯文本，自动识别格式）"
    )
    parser.add_argument(
        "--cover", "-i",
        help="封面图片本地路径（可选）"
    )
    parser.add_argument(
        "--cover-keyword", "-k",
        help="免费图库搜索关键词（可选，与 --cover 互斥）"
    )
    parser.add_argument(
        "--images",
        help="正文中插入的图片路径，多张用逗号分隔（可选）"
    )
    parser.add_argument(
        "--images-pos",
        help="图片插入位置（段落索引），多张用逗号分隔（可选）"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["auto", "html", "markdown", "text"],
        default="auto",
        help="内容格式: auto(自动检测) | html | markdown | text (默认: auto)"
    )
    parser.add_argument(
        "--mode", "-m",
        choices=["draft", "publish"],
        default="draft",
        help="发布模式: draft(保存草稿) | publish(直接发布) (默认: draft)"
    )
    parser.add_argument(
        "--debug", "-d",
        action="store_true",
        help="调试模式（浏览器可见）"
    )

    return parser.parse_args()


def read_file_content(file_path):
    """读取文件内容"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"❌ 文件不存在: {file_path}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 读取文件失败: {e}")
        sys.exit(1)


def main():
    """主入口"""
    args = parse_args()

    # 调试模式
    if args.debug:
        settings.DEBUG = True
        settings.LOG_LEVEL = "DEBUG"
        settings.BROWSER_CONFIG["headless"] = False

    setup_logging(args.debug)

    # 检查内容是否是文件路径
    content = args.content
    if os.path.isfile(content):
        print(f"📖 正在读取文件: {content}")
        content = read_file_content(content)
        print(f"📄 文件内容长度: {len(content)} 字符")

    # 处理图片参数
    images = None
    if args.images:
        images = [img.strip() for img in args.images.split(",")]

    images_pos = None
    if args.images_pos:
        images_pos = [int(pos.strip()) for pos in args.images_pos.split(",")]

    publisher = ToutiaoPublisher()

    try:
        success = asyncio.run(publisher.publish(
            title=args.title,
            content=content,
            cover_image=args.cover,
            cover_keyword=args.cover_keyword,
            images=images,
            images_pos=images_pos,
            content_format=args.format,
            mode=args.mode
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