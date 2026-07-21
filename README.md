# Frank Knowledge Workbench

一个本地优先的 AI 知识工作台：把 PDF / Markdown 原材料、知识库对话和个人写作放在同一个三栏网页中。

### 在线体验

- **[产品介绍与引导式 Demo](https://frank-knowledge-workbench-demo.frank1020.chatgpt.site)**：无需安装或 API key，不调用模型、不上传数据；适合先快速理解产品界面、核心流程和设计取舍。
- **[真实模型 Demo](https://frank-knowledge-workbench-real.frank1020.chatgpt.site)**：使用脱敏示例材料和访客自己的 Gemini API key，真实运行材料选择、连续问答、来源展示和 Markdown 编辑。API key 仅保存在当前浏览器会话，并直接发送给 Google Gemini，本站不保存。

> 当前状态：可运行的 MVP，用于验证“材料进入 → AI 读取 → 连续问答 → 人工编辑 → 再次取回”的知识闭环。它不是已经完成多用户、权限和云端隔离的生产级 SaaS。

## 它解决什么问题

传统 AI 对话很容易把材料、聊天和最终形成的个人知识拆散。这个项目尝试把三者放进同一个工作流：

```text
PDF / Markdown 原材料
→ 转成可编辑 Markdown
→ Agent 按问题自主搜索和读取
→ 回答展示实际引用来源
→ 用户继续编辑、写下自己的知识
→ 保存后的内容进入下一轮可读范围
```

## 已实现

- PDF 转 Markdown：支持本地解析和 Gemini 原生 PDF 理解，并保留基础事实核验结果。
- 知识库 Agent：默认由模型决定查看目录、搜索、读取整篇或指定章节，也可用 `@文件名` 明确指定材料。
- 连续对话：把当前会话历史带入下一轮，支持“刚才第三个项目”一类指代追问。
- 三栏工作台：左侧文件树、中间聊天、右侧 Markdown 编辑 / 预览；左右面板可以隐藏和调整宽度。
- Markdown 双链：预览中支持 `[[文件名]]` 与 `[[文件名|别名]]` 跳转，并显示反向链接及引用次数。
- 可检查来源：回答展示本轮实际读取的文件、章节和字符数，引用可以直接打开对应文档。
- 本地密钥管理：Gemini API key 只保存在后端环境变量或本机私密配置中，不回显到前端。
- 首次配置引导：检测到未配置 Gemini 时自动打开设置窗口，每位使用者填写自己的 API key。

## 技术结构

```text
Next.js / React / TypeScript 前端（localhost:3000）
                    ↓ HTTP API
FastAPI Python 后端（localhost:8000）
                    ↓
Markdown 文件 + PDF 转换器 + Gemini Knowledge Agent
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 22.13+
- npm
- Gemini API key（仅模型转换和知识库问答需要）

### 一键启动正式网页

macOS 可以双击 `start-web.command`，或者在终端运行：

```bash
chmod +x start-web.command
./start-web.command
```

脚本会创建 Python 虚拟环境、安装缺失依赖，并启动：

- 前端：http://localhost:3000
- 后端接口文档：http://localhost:8000/docs

也可以分别启动：

```bash
# 终端 1：后端
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn api:app --reload --port 8000

# 终端 2：前端
cd frontend
npm install
npm run dev
```

首次打开后，可以在左下角设置中保存 Gemini API key；也可以在启动前设置环境变量：

```bash
export GEMINI_API_KEY="your_key_here"
```

本机设置会写入被 Git 忽略的 `.streamlit/secrets.toml`。不要把真实 key 写进代码、Markdown 或提交记录。

## 数据位置

运行后会自动使用以下本地目录：

```text
data/sources/   # 转换后的原材料 Markdown
data/notes/     # 用户自己的知识笔记
data/originals/ # 原始 PDF
```

整个 `data/` 目录默认不进入 Git，避免把私人材料和测试简历发布到公开仓库。

## 验证

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests
cd frontend
npm run lint
npm run build
```

当前回归覆盖后端文件接口、双链解析、反向链接，以及前端正式构建。产品验收还需要使用熟悉的真实材料人工验证“上传 → 连续问答 → 引用 → 编辑保存 → 再次取回”。

## 当前边界

- 公开真实模型 Demo 使用内置脱敏示例材料和浏览器会话存储；它用于验证真实交互，不等同于本地完整版的私人文件系统与 Python Agent。
- 目前是单机、单用户 MVP，没有账号、权限、多租户和云端数据隔离。
- 会话尚未持久化，刷新或重启服务后不承诺保留聊天记录。
- 检索先使用“模型工具调用 + 本地关键词搜索”，尚未加入 embedding、向量数据库或 rerank；只有真实 bad case 证明召回不足时才增加复杂度。
- `@文件名` 支持明确指定材料，但还没有输入联想下拉。
- 双链已支持跳转和反向链接，还没有关系图谱、重命名同步和不存在笔记的一键创建。
- PDF 是排版格式，复杂多栏、扫描件或表格仍可能需要 OCR 和人工校对。
- 当前 CORS 与启动脚本面向本机开发；公开部署前需要改为平台 Secret、正式域名和后端访问控制。

## 旧版实验界面

仓库仍保留 Streamlit 实验版用于对照：

```bash
source .venv/bin/activate
streamlit run app.py
```

正式演示和后续开发以 Next.js / React 三栏网页为主。
