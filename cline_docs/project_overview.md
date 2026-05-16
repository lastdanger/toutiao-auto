# 项目概览

> 基于 Playwright 的头条号文章自动发布工具，支持保存草稿和直接发布。

---

## 核心信息

| 项目 | 内容 |
|------|------|
| **项目名** | toutiao-auto |
| **创建日期** | 2026-03 |
| **核心目标** | 自动化发布文章到今日头条（头条号） |
| **主要用户** | 个人创作者 / AI Agent |

## 功能列表

- [x] 扫码登录（抖音APP扫码，Cookie持久化）
- [x] 保存草稿（将文章保存到头条号草稿箱）
- [x] 直接发布（一键直接发布文章）
- [x] 富文本支持（HTML/Markdown/纯文本三种格式）
- [x] 正文图片（支持在正文中插入多张图片）
- [x] 封面设置（本地上传 + 免费图库搜索）
- [x] 自动重试（失败自动重试，指数退避）
- [x] 调试截图（自动保存操作截图）

## 技术栈

| 类别 | 选型 |
|------|------|
| 语言 | Python 3.8+ |
| 框架 | Playwright (async) |
| 数据库 | 无（Cookie 文件存储） |
| 部署 | 本地运行 |
| 其他关键依赖 | playwright, asyncio |

## 目录结构

```
toutiao-auto/
├── config/          → 配置管理（settings + selectors）
├── core/            → 核心逻辑（browser/auth/publisher/retry）
├── utils/           → 工具函数（cookie/markdown）
├── scripts/         → 入口脚本（login/publish）
├── tests/           → 测试
├── debug_screenshots/ → 调试截图
├── cline_docs/      → 项目文档
├── config.py        → 向后兼容
├── toutiao_login.py → 向后兼容
├── toutiao_publish.py → 向后兼容
└── README.md        → 使用文档
```

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt
playwright install chromium

# 登录
python scripts/login.py

# 保存草稿
python scripts/publish.py -t "标题" -c "内容"

# 直接发布
python scripts/publish.py -t "标题" -c "内容" -m publish

# 调试模式
python scripts/publish.py -d -t "测试" -c "测试内容"
```

## 相关文档

- `cline_docs/architecture.md` — 架构说明
- `cline_docs/decision_log.md` — 架构决策记录
- `cline_docs/active_context.md` — 当前任务上下文
</｜｜DSML｜｜parameter>
</｜｜DSML｜｜invoke>
</｜｜DSML｜｜tool_calls>