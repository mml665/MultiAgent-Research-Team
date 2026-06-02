# Multi-Agent Research Team

基于 **Multi-Agent 协作** 的智能研报生成系统。多个 Agent 模拟研究团队，协作完成从课题拆解、信息搜集、交叉验证到报告撰写的全流程。

## 项目特点

- 多 Agent 协作：Director、Researcher、Critic、Writer、Reviewer 五种角色分工明确
- 实时进度：WebSocket 实时推送 Agent 执行状态和耗时
- 可配置：通过 Web 界面调整模型、搜索参数、Agent 数量等
- Docker 一键部署：支持 Docker Compose 快速启动

## 项目架构

```
用户输入研究课题
       ↓
┌──────────────────────────┐
│  Director Agent          │  拆解课题为子研究方向
└──────────┬───────────────┘
           ↓
┌──────────────────────────┐
│  Researcher Agent × N    │  并行多轮搜索（最多 3 轮，Tool Calling）
└──────────┬───────────────┘
           ↓
┌──────────────────────────┐
│  Critic + Writer         │  并行：交叉验证 + 撰写报告
└──────────┬───────────────┘
           ↓
┌──────────────────────────┐
│  Reviewer Agent          │  终审校对，输出终版
└──────────────────────────┘
```

## 技术栈

| 模块 | 技术 |
|---|---|
| 前端 | Vue 3 + TypeScript + Element Plus + Vue Router |
| 后端 | FastAPI + WebSocket |
| Agent 编排 | LangChain + 自定义状态机 |
| LLM | DashScope（OpenAI 兼容接口，可切换） |
| 搜索 | Tavily API（可选，topic 可配置） |
| 存储 | SQLite（任务数据 + 系统配置） |

## 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Key

# 2. 构建前端
cd frontend
npm install
npm run build
cd ..

# 3. 启动服务
docker compose up --build
```

访问 http://localhost

### 方式二：开发模式

```bash
# 1. 后端
conda create -n multi-agent python=3.11 -y
conda activate multi-agent
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入 API Key
python -m uvicorn api.main:app --reload --port 8000

# 2. 前端
cd frontend
npm install
npm run dev
```

访问 http://127.0.0.1:5173

### 快速启动脚本

```bash
# 开发模式
./start.sh

# Docker 模式
./start.sh --docker
```

## 页面

| 路由 | 功能 |
|------|------|
| `/` | 研究工作台：输入课题、启动研究、实时查看 Agent 流程和耗时 |
| `/tasks` | 历史任务列表：状态筛选、查看详情、重跑、删除 |
| `/tasks/:id` | 任务详情：Director 拆解、Researcher 原始资料、Critic 审核意见、Writer 初稿、最终报告 |
| `/settings` | 系统配置：模型、搜索、Agent 参数 |

## Agent 角色

| Agent | 职责 |
|---|---|
| Director | 分析课题，拆解 2-4 个子任务，分配给研究员 |
| Researcher × N | 各自负责一个子方向，多轮搜索搜集信息（概念/背景、最新动态、数据/反方观点） |
| Critic | 交叉验证各研究员结果，发现矛盾和缺口 |
| Writer | 基于研究结果和审核反馈撰写报告，末尾生成参考来源 |
| Reviewer | 终审校对，确保事实准确、表述流畅 |

## 配置

### 环境变量（.env）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| LLM_API_KEY | - | LLM API 密钥 |
| LLM_BASE_URL | dashscope | API 基础 URL |
| LLM_MODEL | qwen3.7-plus | 模型名称 |
| TAVILY_API_KEY | - | Tavily 搜索 API 密钥（可选） |
| AGENT_POOL_SIZE | 16 | Agent 池大小 |
| MAX_SEARCH_ROUNDS | 3 | 最大搜索轮次 |
| LOG_LEVEL | INFO | 日志级别 |
| CORS_ORIGINS | * | CORS 允许来源 |

### Web 界面配置（/settings）

支持通过 Web 界面配置，保存到 SQLite，运行时热更新：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| model | qwen3.6-plus | LLM 模型名称 |
| temperature | 0 | 生成温度 (0-2) |
| search_enabled | true | 是否启用网络搜索 |
| tavily_topic | news | 搜索主题 (general/news) |
| tavily_max_results | 5 | 每次搜索返回结果数 |
| tavily_search_depth | advanced | 搜索深度 (basic/advanced) |
| researcher_count | 3 | Researcher 并行数量 (1-8) |
| agent_timeout | 900 | 单个 Agent 超时时间 (60-3600 秒) |
| max_search_rounds | 3 | Researcher 最大搜索轮次 (1-5) |

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/research/start` | 创建任务 |
| GET | `/api/research/tasks` | 任务列表 |
| GET | `/api/research/tasks/{id}` | 任务详情（含中间步骤） |
| DELETE | `/api/research/tasks/{id}` | 删除任务 |
| POST | `/api/research/tasks/{id}/rerun` | 重跑任务 |
| GET | `/api/config` | 获取配置 |
| PUT | `/api/config` | 更新配置 |
| WS | `/ws/research/{id}` | WebSocket 实时通信 |

## LLM 供应商切换

修改 `.env` 即可切换，无需改代码：

```env
# DashScope
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen3.6-plus

# DeepSeek
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```
