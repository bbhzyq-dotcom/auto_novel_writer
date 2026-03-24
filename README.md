# 自动长篇小说写作系统

多智能体协作的AI小说创作引擎，解决长篇创作中的记忆一致性和逻辑连贯性问题。

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                         用户界面 (Vue3 Web)                  │
├─────────────────────────────────────────────────────────────┤
│                      API服务 (Node.js)                      │
│                      调度协调器 (Scheduler)                  │
├────────────────┬────────────────┬─────────────────────────┤
│  写作智能体    │   审稿智能体    │      记忆智能体          │
│  (Writer)      │   (Reviewer)   │      (Memory)           │
│                │                │                         │
│  生成章节内容   │  评分+修改意见  │  RAG知识库管理          │
├────────────────┴────────────────┴─────────────────────────┤
│                    AI模型层 (多平台支持)                     │
│         OpenAI / Anthropic / Azure / Ollama / Custom      │
└─────────────────────────────────────────────────────────────┘
```

## 核心特性

### 三阶段循环迭代

1. **写作阶段**: 写作智能体根据大纲和RAG上下文生成三章内容
2. **审稿阶段**: 审稿智能体从三个维度评分（风格30%、逻辑40%、细节30%）
3. **记忆阶段**: 审稿通过后，记忆智能体将定稿内容存入RAG知识库

### 智能重写机制

- 评分标准: 综合评分 ≥ 8分 且 无高严重性逻辑错误
- 不达标时自动触发重写（单章最多3次）
- 超过重写次数限制时提醒人工介入

### 多AI平台支持

| 平台 | 模型示例 | 配置键 |
|------|----------|--------|
| OpenAI | GPT-4o, GPT-4o-mini | `OPENAI_API_KEY` |
| Anthropic | Claude Sonnet, Claude 3 | `ANTHROPIC_API_KEY` |
| Azure OpenAI | GPT-4o (Azure部署) | `AZURE_OPENAI_*` |
| Ollama | llama3, qwen2.5 (本地) | `OLLAMA_*` |
| 自定义API | 智谱GLM-4等 | `CUSTOM_API_*` |

## 项目管理

- 多项目并行管理
- 每项目独立RAG知识库
- 实时进度跟踪
- 审稿历史记录
- 一键导出小说文本

## 快速开始

### 环境要求

- Node.js >= 18.0
- Python >= 3.11
- AI API Key (可选，用于实际写作)

### 1. 克隆并安装依赖

```bash
# 克隆项目
git clone <repo-url>
cd auto-novel-writer

# 安装Python依赖
cd agents && pip install -r requirements.txt --break-system-packages

# 安装Node.js依赖
cd ../backend && npm install
cd ../frontend && npm install
```

### 2. 配置AI平台

复制 `.env.example` 为 `.env` 并配置:

```bash
# .env

# 选择默认AI平台
DEFAULT_AI_PROVIDER=openai

# OpenAI配置
OPENAI_API_KEY=sk-your-key-here

# 可选：为不同智能体配置不同平台
WRITER_AI_PROVIDER=openai
WRITER_MODEL=gpt-4o
WRITER_TEMPERATURE=0.8

REVIEWER_AI_PROVIDER=anthropic
REVIEWER_MODEL=claude-sonnet-4-20250514
REVIEWER_TEMPERATURE=0.3
```

### 3. 启动服务

```bash
# 启动所有服务
cd scripts && chmod +x dev.sh && ./dev.sh

# 或手动启动

# 终端1: Python智能体服务 (端口8000)
cd agents
python3 -m uvicorn agents.main:app --host 0.0.0.0 --port 8000

# 终端2: Node.js后端 (端口3001)
cd backend && npm run dev

# 终端3: Vue前端 (端口3000)
cd frontend && npm run dev
```

### 4. 访问界面

打开浏览器访问: http://localhost:3000

## 使用流程

### 创建项目

1. 点击「创建新项目」
2. 填写小说标题
3. 填写故事简介
4. 编写章节大纲（每行一章，格式: `章节名|简介`）

```
第一章 觉醒|主角在实验室醒来，发现记忆全无...
第二章 逃离|发现真相后决定逃离实验室...
第三章 冒险|进入外面的世界，遭遇各种挑战...
```

5. 设置目标字数（可选）
6. 点击「创建项目」

### 启动写作

1. 进入项目详情页
2. 点击「开始写作」或「继续写作」
3. 系统自动执行写-审-记循环
4. 实时查看进度和审稿评分

### 查看章节

1. 在「章节」标签页选择章节
2. 查看章节内容
3. 查看版本历史和评分

### 审稿历史

1. 切换到「审稿记录」标签
2. 查看每章的评分变化
3. 查看修改意见

### 项目设置

1. 切换到「设置」标签
2. 修改项目信息
3. 调整目标字数
4. 查看RAG知识库状态
5. 清除RAG记忆（重置）

## 配置文件说明

### config.yaml

```yaml
app:
  host: "0.0.0.0"
  port: 3000

python_agent:
  host: "localhost"
  port: 8000

writing:
  words_per_chapter:
    min: 3000
    max: 5000
    target: 4000
  batch_size: 3              # 每批处理章节数
  max_rewrite_count: 3        # 最大重写次数
  pass_score_threshold: 8.0  # 通过分数

review:
  weights:
    style: 0.3               # 风格权重
    logic: 0.4               # 逻辑权重
    detail: 0.3              # 细节权重

rag:
  database: "storage/rag/novel.db"
  top_k: 5
  chunk_size: 500
```

## API接口

### 后端API (http://localhost:3001/api/v1)

| 接口 | 方法 | 功能 |
|------|------|------|
| `/projects` | GET | 列出所有项目 |
| `/projects` | POST | 创建新项目 |
| `/projects/:id` | GET | 获取项目详情 |
| `/projects/:id` | DELETE | 删除项目 |
| `/projects/:id/write` | POST | 启动写作 |
| `/projects/:id/chapters` | GET | 获取章节列表 |
| `/projects/:id/chapters/:num` | GET | 获取单章内容 |
| `/projects/:id/reviews` | GET | 获取审稿历史 |
| `/projects/:id/progress` | GET | 获取进度 |
| `/:id/export` | GET | 导出小说文本 |
| `/:id/rag` | GET | 获取RAG状态 |

### Python智能体API (http://localhost:8000/agent)

| 接口 | 方法 | 功能 |
|------|------|------|
| `/agent/write` | POST | 写作智能体生成章节 |
| `/agent/rewrite` | POST | 写作智能体重写 |
| `/agent/review` | POST | 审稿智能体审稿 |
| `/agent/memory/add` | POST | 记忆智能体添加章节 |
| `/agent/memory/search` | POST | 记忆智能体检索 |
| `/health` | GET | 健康检查 |

## 项目结构

```
/workspace/
├── config.yaml           # 配置文件
├── .env.example          # 环境变量示例
│
├── agents/               # Python智能体层
│   ├── main.py          # FastAPI服务入口
│   ├── writer/          # 写作智能体
│   ├── reviewer/         # 审稿智能体
│   ├── memory/           # 记忆智能体(RAG)
│   └── common/           # 共享模块
│       ├── types.py     # 数据类型定义
│       ├── config.py    # 配置管理
│       └── ai_client.py # AI客户端(多平台)
│
├── backend/              # Node.js后端
│   └── src/
│       ├── index.js     # Express服务入口
│       ├── routes/      # API路由
│       └── services/    # 调度协调器
│
├── frontend/             # Vue3前端
│   └── src/
│       ├── App.vue      # 主界面
│       └── components/  # UI组件
│
├── storage/             # 数据存储
│   ├── projects/        # 项目数据(JSON)
│   └── rag/            # RAG向量数据库
│
└── scripts/
    └── dev.sh          # 启动脚本
```

## 数据存储

### 项目数据

存储位置: `storage/projects/*.json`

```json
{
  "id": "uuid",
  "title": "小说标题",
  "outline": {
    "synopsis": "故事简介",
    "chapters": [{"title": "章节名", "summary": "简介"}],
    "characters": [{"name": "角色名", "description": "描述"}],
    "world_settings": {}
  },
  "chapters": [
    {
      "number": 1,
      "title": "第一章",
      "content": "章节内容...",
      "word_count": 3850,
      "status": "finalized",
      "score": 8.5,
      "scores": {"style": 8.5, "logic": 8.0, "detail": 9.0},
      "version": 2
    }
  ],
  "status": "writing",
  "rewrite_counts": {}
}
```

### RAG知识库

存储位置: `storage/rag/novel.db` (SQLite)

包含表:
- `chapters` - 已定稿章节内容
- `characters` - 人物设定
- `world_settings` - 世界观设定

## 开发指南

### 添加新的AI平台

在 `agents/common/ai_client.py` 中添加新的Provider类:

```python
class NewProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str):
        # 初始化客户端

    def chat(self, messages, model, temperature, max_tokens) -> str:
        # 调用逻辑
        pass
```

然后在 `AIManager._init_providers()` 中注册:

```python
self._providers["new_provider"] = NewProvider(...)
```

### 添加新的智能体

1. 在 `agents/` 下创建新目录
2. 实现 `execute()` 方法
3. 在 `main.py` 中添加路由

## 常见问题

### Q: 写作时提示"AI调用失败"
A: 检查 `.env` 中的API Key是否正确配置，以及网络是否能访问AI平台。

### Q: 如何使用本地模型(Ollama)?
A: 确保Ollama服务运行在 `localhost:11434`，然后在 `.env` 中配置:
```bash
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=llama3
WRITER_AI_PROVIDER=ollama
```

### Q: 章节评分一直不达标怎么办?
A: 可以手动调整评分权重，或在设置中增加重写次数限制。

### Q: 如何导出小说?
A: 在项目详情页点击「导出小说」按钮，或直接访问: `http://localhost:3001/:id/export`

## License

MIT
