# -*- coding: utf-8 -*-
"""
选择器配置 - 集中管理所有页面元素选择器
方便页面变更时统一修改
"""

# 登录页面选择器
LOGIN_SELECTORS = {
    "qrcode_container": '[class*="qrcode"], [class*="qr-code"], [class*="scan"]',
    "login_by_douyin": 'a[href*="douyin"], div:has-text("抖音扫码"), button:has-text("抖音")',
    "user_avatar": '[class*="avatar"], [class*="user-avatar"], img[alt*="头像"]',
    "logout_btn": 'a[href*="logout"], button:has-text("退出")',
}

# 发布页面选择器
PUBLISH_SELECTORS = {
    # 标题
    "title_input": [
        'textarea[placeholder*="文章标题"]',
        'input[placeholder*="标题"]',
        'div.editor-title textarea',
        'textarea[placeholder*="30"]',
        '[class*="title"] textarea',
        '[class*="title"] input',
        'input[placeholder*="请输入"]',
        'textarea[placeholder*="请输入"]',
        'div[role="textbox"][placeholder*="标题"]',
        'div[role="textbox"][placeholder*="请输入"]',
        '.input-title input',
        '.input-title textarea',
    ],

    # 正文编辑器
    "content_editor": [
        '.ProseMirror',
        'div.ProseMirror[contenteditable="true"]',
        '[contenteditable="true"][role="textbox"]',
        '[contenteditable="true"]',
    ],

    # 封面
    "cover_add_area": [
        'div.article-cover-add',
        '[class*="cover-add"]',
        'div.cover-wrapper',
        'div[class*="cover"] button',
        'div[class*="cover"] div',
    ],
    # 正文图片上传
    "image_upload_btn": [
        'button:has-text("插入图片"), button:has-text("上传图片"), [class*="image"] button',
        'div[title*="图片"], div[title*="image"], [class*="image-btn"] button',
        'button[title*="图片"], button[title*="image"]',
        'div[role="button"]:has-text("图片")',
        'div[class*="toolbar"] button:has-text("图片")',
    ],
    "image_file_input": [
        'input[type="file"][accept*="image"]',
        'input[accept*="jpg"], input[accept*="jpeg"], input[accept*="png"]',
        'input[accept*="gif"], input[accept*="webp"]',
        'input[accept*="*"]',  # 通用文件选择器
    ],

    # 声明选项
    "ai_checkbox": 'input[type="checkbox"][id*="ai"], input[type="checkbox"][name*="ai"], [class*="ai"] input[type="checkbox"]',
    "ai_label": 'label[for*="ai"], [class*="ai"]:has(input[type="checkbox"])',

    # 保存/发布
    "draft_btn": 'button:has-text("存草稿"), button:has-text("保存草稿"), [class*="submit"] button',
    "publish_btn": 'button:has-text("发布"), button:has-text("提交"), [class*="publish"] button:not([disabled])',
    "preview_btn": 'button:has-text("预览"):not(:has-text("发布"))',
    "confirm_publish_btn": 'button:has-text("确认发布"), button.byte-btn-primary:has-text("发布")',

    # 状态提示
    "draft_saved_text": 'text=草稿已保存',
    "auto_saved_text": 'text=已自动保存',

    # 免费图库
    "free_image_tab": [
        'div[class*="tab"]:has-text("免费图库")',
        'span:has-text("免费图库")',
        'button:has-text("免费图库")',
        '[role="tab"]:has-text("免费图库")',
        'text=免费图库',
    ],
    "free_image_search_input": [
        'input[placeholder*="搜索"]',
        'input[placeholder*="关键词"]',
        'input[class*="search"] input',
        '.byte-input input',
    ],
    "free_image_search_btn": [
        'button:has-text("搜索")',
        'span:has-text("搜索"):not(:has-text("免费图库"))',
        '[class*="search"] button',
    ],
    "free_image_first_item": [
        '.free-image-item:first-child img',
        '[class*="image-item"]:first-child img',
        '[class*="image-list"] img:first-child',
        'img[class*="thumb"]',
    ],
    "free_image_confirm_btn": [
        'button:has-text("确定")',
        'button:has-text("使用")',
        '.byte-btn-primary',
    ],
}

# 所有选择器合并导出
SELECTORS = {}
SELECTORS.update(LOGIN_SELECTORS)
SELECTORS.update(PUBLISH_SELECTORS)