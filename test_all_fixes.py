#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试所有修复的功能
验证标题、列表、图片等功能是否正常工作
"""
import asyncio
import logging
import os
from pathlib import Path

from utils.markdown_parser import MarkdownParser
from core.publisher import ToutiaoPublisher

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_markdown_parser():
    """测试 Markdown 解析器"""
    print("\n" + "="*50)
    print("🧪 测试 Markdown 解析器")
    print("="*50)
    
    # 测试内容
    test_markdown = """# 测试文章标题

## 副标题

### 1. 列表测试
- 第一项
- 第二项
- 第三项

### 2. 多行列表测试
- 第一项第一行
  第一项第二行
- 第二项
- 第三项

### 3. 图片测试
![封面图片](cover.jpg)

![正文图片1](img1.jpg)

![正文图片2](img2.jpg)

### 4. 引用测试
> 这是一个引用文本

### 5. 代码块测试
```python
def hello_world():
    print("Hello, World!")
    return "success"
```

### 6. 加粗和斜体测试
这是**加粗文本**，这是*斜体文本*。

### 7. 链接测试
[点击访问示例](https://www.example.com)
"""
    
    print("📝 原始 Markdown 内容:")
    print("-" * 30)
    print(test_markdown)
    print("-" * 30)
    
    # 转换为 HTML
    html_content = MarkdownParser.to_html(test_markdown)
    
    print("\n📄 转换后的 HTML 内容:")
    print("-" * 30)
    print(html_content)
    print("-" * 30)
    
    # 验证转换结果
    checks = [
        ("标题", "<h1>" in html_content and "测试文章标题" in html_content),
        ("副标题", "<h2>" in html_content and "副标题" in html_content),
        ("三级标题", "<h3>" in html_content and "1. 列表测试" in html_content),
        ("列表项", "<ul>" in html_content and "<li>" in html_content),
        ("多行列表", html_content.count("<li>") >= 6),  # 应该有6个列表项
        ("图片", "<img" in html_content and "src=" in html_content),
        ("引用", "<blockquote>" in html_content),
        ("代码块", "<pre><code>" in html_content),
        ("加粗", "<strong>" in html_content),
        ("斜体", "<em>" in html_content),
        ("链接", "<a href=" in html_content),
    ]
    
    print("\n✅ 转换结果验证:")
    all_passed = True
    for name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"{status} {name}: {'通过' if passed else '失败'}")
        if not passed:
            all_passed = False
    
    return all_passed


async def test_publisher():
    """测试发布器（不实际发布）"""
    print("\n" + "="*50)
    print("🧪 测试发布器（模拟）")
    print("="*50)
    
    # 创建发布器实例
    publisher = ToutiaoPublisher()
    
    # 测试内容准备
    test_content = """# 测试文章

## 测试副标题

这是一个测试文章，用于验证发布器的功能。

### 1. 功能列表
- 功能1：标题处理
- 功能2：列表处理
- 功能3：图片处理

### 2. 代码测试
```python
print("Hello, World!")
```

### 3. 引用测试
> 这是一个引用文本。

### 4. 链接测试
[访问示例](https://example.com)
"""
    
    # 测试内容准备
    prepared_content = publisher._prepare_content(test_content, "markdown")
    print("📝 准备后的内容长度:", len(prepared_content))
    
    # 检查内容是否包含正确的 HTML 标签
    checks = [
        ("标题", "<h1>" in prepared_content),
        ("副标题", "<h2>" in prepared_content),
        ("列表", "<ul>" in prepared_content and "<li>" in prepared_content),
        ("代码块", "<pre><code>" in prepared_content),
        ("引用", "<blockquote>" in prepared_content),
        ("链接", "<a href=" in prepared_content),
    ]
    
    print("\n✅ 内容准备验证:")
    all_passed = True
    for name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"{status} {name}: {'通过' if passed else '失败'}")
        if not passed:
            all_passed = False
    
    return all_passed


async def main():
    """主测试函数"""
    print("🚀 开始测试所有修复")
    print("="*60)
    
    # 测试 1: Markdown 解析器
    markdown_test_passed = test_markdown_parser()
    
    # 测试 2: 发布器
    publisher_test_passed = await test_publisher()
    
    # 总结
    print("\n" + "="*60)
    print("📊 测试结果总结")
    print("="*60)
    
    print(f"📝 Markdown 解析器: {'✅ 通过' if markdown_test_passed else '❌ 失败'}")
    print(f"📋 发布器: {'✅ 通过' if publisher_test_passed else '❌ 失败'}")
    
    if markdown_test_passed and publisher_test_passed:
        print("\n🎉 所有测试通过！修复成功！")
        return True
    else:
        print("\n⚠️ 部分测试失败，需要进一步检查")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)