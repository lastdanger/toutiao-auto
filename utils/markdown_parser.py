# -*- coding: utf-8 -*-
"""
Markdown 解析器 - 将 Markdown 文本转换为 HTML
支持头条编辑器可识别的 HTML 格式
"""
import logging
import re

logger = logging.getLogger(__name__)


class MarkdownParser:
    """Markdown 转 HTML 解析器"""

    @staticmethod
    def to_html(markdown_text: str) -> str:
        """
        将 Markdown 文本转换为 HTML

        支持:
        - 标题 (# h1, ## h2, ### h3)
        - 加粗 (**text**)
        - 斜体 (*text*)
        - 链接 [text](url)
        - 图片 ![alt](url)
        - 列表 (- item)
        - 引用 (> text)
        - 代码块 (```code```)
        - 段落 (空行分隔)

        Args:
            markdown_text: Markdown 格式的文本

        Returns:
            HTML 格式的文本
        """
        html = markdown_text

        # 转义 HTML 特殊字符（代码块除外）
        html = MarkdownParser._escape_html(html)

        # 处理代码块 (```code```)
        html = re.sub(
            r'```(\w*)\n(.*?)```',
            r'<pre><code>\2</code></pre>',
            html,
            flags=re.DOTALL
        )

        # 处理行内代码 (`code`)
        html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)

        # 处理图片 ![alt](url)
        html = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<img src="\2" alt="\1"/>', html)

        # 处理链接 [text](url)
        html = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', html)

        # 处理标题
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        
        # 处理标题后的空格（标题可能带有空格，需要去除）
        html = re.sub(r'<h([123])>\s*(.*?)\s*</h\1>', r'<h\1>\2</h\1>', html, flags=re.MULTILINE)

        # 处理加粗和斜体
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)

        # 处理引用
        html = re.sub(r'^> (.+)$', r'<blockquote>\1</blockquote>', html, flags=re.MULTILINE)

        # 处理无序列表
        lines = html.split('\n')
        in_list = False
        result_lines = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if re.match(r'^[-*+] (.+)$', line):
                if not in_list:
                    result_lines.append('<ul>')
                    in_list = True
                content = re.sub(r'^[-*+] (.+)$', r'\1', line)
                result_lines.append(f'<li>{content}</li>')
                
                # 检查是否有多行列表项
                j = i + 1
                while j < len(lines) and re.match(r'^\s+[-*+] (.+)$', lines[j]):
                    nested_content = re.sub(r'^\s+[-*+] (.+)$', r'\1', lines[j])
                    result_lines.append(f'<li>{nested_content}</li>')
                    j += 1
                
                if j > i + 1:
                    i = j - 1  # 跳过已处理的行
                
            else:
                if in_list:
                    result_lines.append('</ul>')
                    in_list = False
                result_lines.append(line)
            i += 1
        
        if in_list:
            result_lines.append('</ul>')
        html = '\n'.join(result_lines)

        # 处理段落（空行分隔的文本块）
        paragraphs = html.split('\n\n')
        processed = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            # 如果已经是块级元素，不包裹 <p>
            if re.match(r'^<(h[123]|ul|ol|li|blockquote|pre|table)', para):
                processed.append(para)
            else:
                # 将行内换行转为 <br>
                para = para.replace('\n', '<br>')
                processed.append(f'<p>{para}</p>')
        html = '\n'.join(processed)

        return html

    @staticmethod
    def _escape_html(text: str) -> str:
        """
        转义 HTML 特殊字符（代码块内容除外）

        Args:
            text: 原始文本

        Returns:
            转义后的文本
        """
        # 先保护代码块
        code_blocks = []
        def save_code(m):
            code_blocks.append(m.group(0))
            return f'%%CODE_BLOCK_{len(code_blocks)-1}%%'

        text = re.sub(r'```.*?```', save_code, text, flags=re.DOTALL)

        # 转义
        text = text.replace('&', '&')
        text = text.replace('<', '<')
        text = text.replace('>', '>')

        # 恢复代码块
        for i, block in enumerate(code_blocks):
            text = text.replace(f'%%CODE_BLOCK_{i}%%', block)

        return text

    @staticmethod
    def is_markdown(text: str) -> bool:
        """
        检测文本是否包含 Markdown 语法

        Args:
            text: 待检测文本

        Returns:
            是否包含 Markdown 语法
        """
        markdown_patterns = [
            r'^#',           # 标题
            r'\*\*',         # 加粗
            r'\*[^*]+\*',    # 斜体
            r'\[.+\]\(.+\)', # 链接
            r'!\[.+\]\(.+\)',# 图片
            r'^[-*+] ',      # 列表
            r'^> ',          # 引用
            r'```',          # 代码块
            r'`[^`]+`',      # 行内代码
        ]
        return any(re.search(p, text, re.MULTILINE) for p in markdown_patterns)
