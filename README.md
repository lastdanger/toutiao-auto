# 头条号自动发布工具

基于 Playwright 的头条号文章自动发布工具，支持保存草稿和直接发布。

## 功能特性

- ✅ **扫码登录** - 抖音 APP 扫码登录，Cookie 持久化
- ✅ **保存草稿** - 将文章保存到头条号草稿箱
- ✅ **直接发布** - 支持一键直接发布文章
- ✅ **富文本支持** - 支持 HTML/Markdown/纯文本三种格式
- ✅ **正文图片** - 支持在正文中插入多张图片
- ✅ **封面设置** - 支持本地上传和免费图库搜索
- ✅ **自动重试** - 失败自动重试，提升稳定性
- ✅ **调试截图** - 自动保存操作截图，方便排查问题

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 登录

```bash
python scripts/login.py
```

会弹出浏览器窗口，使用抖音 APP 扫码登录。登录成功后 Cookie 会自动保存。

### 3. 发布文章

**保存草稿（默认）**：
```bash
python scripts/publish.py --title "文章标题" --content "文章内容"
```

**直接发布**：
```bash
python scripts/publish.py --title "文章标题" --content "文章内容" --mode publish
```

## 使用示例

### 基本用法

```bash
# 保存草稿
python scripts/publish.py -t "我的文章" -c "这是正文内容"

# 直接发布
python scripts/publish.py -t "我的文章" -c "这是正文内容" -m publish

# 调试模式（浏览器可见）
python scripts/publish.py -d -t "测试" -c "测试内容"
```

### 带封面的文章

```bash
# 本地上传封面
python scripts/publish.py -t "标题" -c "内容" --cover "cover.jpg"

# 免费图库搜索封面
python scripts/publish.py -t "标题" -c "内容" --cover-keyword "科技 电脑"
```

### 带正文图片的文章

```bash
# 插入多张图片
python scripts/publish.py -t "标题" -c "内容" --images "img1.jpg,img2.jpg"

# 指定图片插入位置（段落索引，从0开始）
python scripts/publish.py -t "标题" -c "内容" --images "img1.jpg,img2.jpg" --images-pos "1,3"
```

### Markdown 格式

```bash
# 自动检测 Markdown 格式
python scripts/publish.py -t "标题" -c "# 一级标题\n**加粗文字**"

# 指定 Markdown 格式
python scripts/publish.py -t "标题" -c "内容" -f markdown
```

### 完整示例

```bash
python scripts/publish.py \
    --title "头条号自动发布教程" \
    --content "article.md" \
    --cover-keyword "科技 编程" \
    --images "screenshot1.jpg,screenshot2.jpg" \
    --images-pos "2,5" \
    --format markdown \
    --mode publish
```

## 命令行参数

| 参数 | 缩写 | 说明 | 默认值 |
|------|------|------|--------|
| `--title` | `-t` | 文章标题（必填） | - |
| `--content` | `-c` | 文章正文（必填） | - |
| `--cover` | `-i` | 封面图片路径 | 无 |
| `--cover-keyword` | `-k` | 免费图库搜索关键词 | 无 |
| `--images` | | 正文图片路径（逗号分隔） | 无 |
| `--images-pos` | | 图片插入位置（逗号分隔） | 无 |
| `--format` | `-f` | 内容格式: auto/html/markdown/text | auto |
| `--mode` | `-m` | 发布模式: draft/publish | draft |
| `--debug` | `-d` | 调试模式（浏览器可见） | 否 |

## 项目结构

```
toutiao-auto/
├── config/
│   ├── settings.py       # 配置管理
│   └── selectors.py      # 选择器配置
├── core/
│   ├── browser.py        # 浏览器管理
│   ├── auth.py           # 认证模块
│   ├── publisher.py      # 发布核心逻辑
│   └── retry.py          # 重试装饰器
├── utils/
│   ├── cookie_manager.py # Cookie 管理
│   └── markdown_parser.py# Markdown 解析
├── scripts/
│   ├── login.py          # 登录脚本
│   └── publish.py        # 发布脚本
├── config.py             # 向后兼容
├── toutiao_login.py      # 向后兼容
├── toutiao_publish.py    # 向后兼容
├── requirements.txt      # 依赖清单
└── README.md             # 本文件
```

## 注意事项

1. **首次使用**需要先运行 `login.py` 完成登录
2. **Cookie 有效期**不定，过期后需要重新登录
3. **直接发布**模式会真实发布文章，请谨慎使用
4. **免费图库**功能依赖头条号平台支持，可能随平台更新而变化
5. 建议先使用 `draft` 模式测试，确认无误后再使用 `publish` 模式

## 向后兼容

原有脚本保持不变，仍可使用旧方式运行：

```bash
python toutiao_login.py
python toutiao_publish.py -t "标题" -c "内容" -i "cover.jpg"
```
