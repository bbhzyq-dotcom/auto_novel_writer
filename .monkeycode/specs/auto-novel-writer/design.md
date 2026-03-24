# Auto Novel Writer - Technical Design Specification

Feature Name: auto-novel-writer
Updated: 2026-03-24

## Description

一个多智能体协作的自动长篇小说写作系统，通过写作智能体、审稿智能体和记忆智能体的循环协作，解决长篇创作中的记忆一致性和逻辑连贯性问题。

## System Architecture

### 整体架构

```mermaid
graph TB
    subgraph "前端层 (Node.js)"
        UI[Web UI]
        API[API Server]
    end
    
    subgraph "调度层 (Node.js)"
        Scheduler[调度协调器]
    end
    
    subgraph "智能体层 (Python)"
        Writer[写作智能体]
        Reviewer[审稿智能体]
        Memory[记忆智能体]
    end
    
    subgraph "数据层"
        SQLite[(SQLite RAG)]
        FS[文件系统]
        Cache[(Redis缓存)]
    end
    
    UI --> API
    API --> Scheduler
    Scheduler --> Writer
    Scheduler --> Reviewer
    Scheduler --> Memory
    Writer --> Memory
    Memory --> SQLite
    Reviewer --> FS
    Scheduler --> Cache
```

### 技术选型

| 组件 | 技术栈 | 说明 |
|------|--------|------|
| 前端 | Vue3 + Vite | 响应式Web界面 |
| 后端API | Node.js + Express | RESTful API服务 |
| 智能体运行时 | Python 3.11+ | AI模型调用 |
| AI通信 | REST API / stdio | Node-Python进程通信 |
| 向量数据库 | SQLite + sqlite-vss | 轻量级RAG存储 |
| 缓存 | Redis | 进度状态缓存 |
| 文件存储 | 本地文件系统 | 章节内容JSON |

---

## Components and Interfaces

### 1. 前端组件

#### 1.1 Web UI (Vue3)

| 组件 | 功能 |
|------|------|
| `OutlineInput` | 大纲文本输入，支持Markdown格式 |
| `ChapterDisplay` | 章节内容展示，支持版本切换 |
| `ProgressPanel` | 写作进度展示 |
| `ScoreCard` | 评分雷达图展示 |
| `ReviewPanel` | 审稿意见展示 |

#### 1.2 API Server (Node.js)

```
端口: 3000
Base Path: /api/v1
```

| 接口 | 方法 | 功能 |
|------|------|------|
| `/projects` | POST | 创建新写作项目 |
| `/projects/:id` | GET | 获取项目详情 |
| `/projects/:id/outline` | PUT | 更新大纲 |
| `/projects/:id/chapters` | GET | 获取章节列表 |
| `/projects/:id/chapters/:num` | GET | 获取单章内容 |
| `/projects/:id/write` | POST | 启动/继续写作 |
| `/projects/:id/review/:start/:end` | POST | 手动触发审稿 |
| `/projects/:id/rag` | GET | 获取RAG知识库状态 |
| `/projects/:id/export` | GET | 导出小说文本 |

### 2. Python智能体

#### 2.1 写作智能体 (Writer Agent)

**Prompt模板结构:**

```python
SYSTEM_PROMPT = """你是一位专业的小说作家，擅长{genre}类型创作。
当前写作上下文:
{context}

写作要求:
- 字数: {word_count}字
- 风格: {style}
- 第三章必须紧接前一章的剧情发展
"""
```

**接口:**

```python
class WriterAgent:
    def write_chapters(self, outline: Outline, context: List[str], 
                       chapter_nums: List[int], word_target: int) -> List[Chapter]
    def rewrite_chapter(self, chapter: Chapter, review_feedback: ReviewFeedback) -> Chapter
```

#### 2.2 审稿智能体 (Reviewer Agent)

**评分维度:**

| 维度 | 权重 | 评分标准 |
|------|------|----------|
| 风格一致性 | 30% | 与已定稿章节的文风匹配度 |
| 前后逻辑 | 40% | 情节衔接自然，无矛盾 |
| 细节准确性 | 30% | 人物设定、世界观一致 |

**接口:**

```python
class ReviewerAgent:
    def review_chapters(self, chapters: List[Chapter], 
                        context: List[str]) -> ReviewResult
```

**ReviewResult结构:**

```python
@dataclass
class ReviewResult:
    chapter_scores: List[ChapterScore]  # 每章评分
    overall_score: float                # 综合评分
    need_rewrite: bool                  # 是否需要重写
    feedback: str                      # 修改意见
    logic_issues: List[LogicIssue]     # 逻辑问题列表
```

#### 2.3 记忆智能体 (Memory Agent)

**RAG流程:**

```mermaid
graph LR
    A[定稿章节] --> B[分块]
    B --> C[Embedding]
    C --> D[向量入库]
    D --> E[SQLite]
    
    F[查询] --> G[Embedding]
    G --> H[相似度检索]
    H --> I[Top-K结果]
    I --> J[返回上下文]
```

**接口:**

```python
class MemoryAgent:
    def add_chapters(self, chapters: List[Chapter]) -> None
    def search(self, query: str, top_k: int = 5) -> List[SearchResult]
    def get_context(self, chapter_num: int) -> List[str]
    def get_summary(self) -> ProjectSummary
```

### 3. 调度协调器 (Scheduler)

**状态机:**

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> WRITING: start_write
    WRITING --> REVIEWING: chapters_generated
    REVIEWING --> WRITING: need_rewrite
    REVIEWING --> MEMORIZING: approved
    MEMORIZING --> WRITING: continue
    MEMORIZING --> COMPLETED: all_chapters_done
    WRITING --> IDLE: pause
    COMPLETED --> [*]
```

**迭代控制:**

- 单章最大重写次数: 3次
- 超过后标记人工介入
- 记录每次迭代的评分变化

---

## Data Models

### 1. 项目 (Project)

```python
@dataclass
class Project:
    id: str                           # UUID
    title: str                         # 小说标题
    outline: Outline                   # 大纲
    total_words_target: int            # 目标总字数
    words_per_chapter: int            # 每章目标字数
    status: ProjectStatus             # 项目状态
    created_at: datetime
    updated_at: datetime
```

### 2. 大纲 (Outline)

```python
@dataclass
class Outline:
    synopsis: str                     # 故事梗概
    chapters: List[ChapterBrief]      # 章节简述
    characters: List[Character]      # 人物设定
    world_settings: WorldSettings     # 世界观设定
```

### 3. 章节 (Chapter)

```python
@dataclass
class Chapter:
    number: int                       # 章节序号
    title: str                        # 章节标题
    content: str                      # 正文内容
    word_count: int                   # 字数
    version: int                      # 版本号
    status: ChapterStatus             # 状态
    created_at: datetime
    finalized_at: Optional[datetime]   # 定稿时间
```

### 4. 审稿结果 (ReviewResult)

```python
@dataclass
class ChapterScore:
    chapter_num: int
    style_score: float                # 风格分 0-10
    logic_score: float                # 逻辑分 0-10
    detail_score: float               # 细节分 0-10
    overall: float                    # 综合分

@dataclass
class LogicIssue:
    chapter_num: int
    location: str                     # 问题位置
    description: str                  # 问题描述
    severity: Literal["high", "medium", "low"]
```

### 5. RAG存储 (SQLite Schema)

```sql
CREATE TABLE chapters (
    id INTEGER PRIMARY KEY,
    project_id TEXT NOT NULL,
    chapter_num INTEGER NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE VIRTUAL TABLE chapters_vss USING sqlite-vss(
    embedding(384)
);

CREATE TABLE characters (
    id INTEGER PRIMARY KEY,
    project_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    first_appearance_chapter INTEGER
);

CREATE TABLE world_settings (
    id INTEGER PRIMARY KEY,
    project_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT,
    chapter_added INTEGER
);
```

---

## API Specifications

### 创建项目

```
POST /api/v1/projects
Request:
{
    "title": "我的小说",
    "outline": {
        "synopsis": "故事梗概...",
        "chapters": [
            {"title": "第一章", "summary": "..."},
            {"title": "第二章", "summary": "..."}
        ],
        "characters": [...],
        "world_settings": {...}
    },
    "words_per_chapter": 4000,
    "total_words_target": 200000
}

Response:
{
    "id": "uuid",
    "status": "idle",
    "created_at": "2026-03-24T10:00:00Z"
}
```

### 启动写作

```
POST /api/v1/projects/:id/write
Request:
{
    "action": "start" | "continue"
}

Response:
{
    "task_id": "uuid",
    "status": "writing",
    "current_chapters": [1, 2, 3]
}
```

### 获取进度

```
GET /api/v1/projects/:id/progress

Response:
{
    "total_chapters": 50,
    "completed_chapters": 15,
    "current_batch": {
        "start": 16,
        "end": 18
    },
    "batch_status": {
        "16": {"status": "finalized", "score": 8.5},
        "17": {"status": "finalized", "score": 8.3},
        "18": {"status": "reviewing"}
    }
}
```

---

## Node-Python 通信协议

### 方案选择

采用 **REST API** 方式，Python服务作为独立进程运行，Node.js通过HTTP调用。

### Python服务接口

```
端口: 8000
Base Path: /agent
```

| 接口 | 方法 | 功能 |
|------|------|------|
| `/agent/write` | POST | 写作智能体写章节 |
| `/agent/rewrite` | POST | 写作智能体重写 |
| `/agent/review` | POST | 审稿智能体审稿 |
| `/agent/memory/add` | POST | 记忆智能体添加章节 |
| `/agent/memory/search` | POST | 记忆智能体检索 |

### 请求/响应格式

```python
# 统一请求格式
@dataclass
class AgentRequest:
    request_id: str
    agent: Literal["writer", "reviewer", "memory"]
    action: str
    payload: dict

# 统一响应格式
@dataclass
class AgentResponse:
    request_id: str
    success: bool
    data: dict
    error: Optional[str]
```

---

## Correctness Properties

### 不变量 (Invariants)

1. **章节顺序不变性**: 已定稿的第N章内容不会被后续重写修改
2. **字数约束**: 每章最终字数在目标字数的±10%范围内
3. **评分单调性**: 同一章节的后续版本评分应不低于前一版本（除非人工干预）
4. **RAG一致性**: 检索结果中的章节N的内容必定是已定稿版本

### 约束 (Constraints)

1. **迭代上限**: 单章重写次数不超过3次
2. **批次大小**: 每批处理章节数固定为3章
3. **评分阈值**: 通过标准为综合评分 >= 8.0 且无高严重性逻辑错误

---

## Error Handling

### 错误分类

| 类别 | 处理策略 |
|------|----------|
| AI服务超时 | 重试3次，间隔指数退避 |
| AI服务不可用 | 切换备用模型或暂停任务 |
| RAG检索失败 | 回退到基于章节索引的检索 |
| 存储空间不足 | 警告用户，暂停写作 |
| Python进程崩溃 | 自动重启Python服务 |

### 降级策略

1. **RAG降级**: 当向量检索失败时，使用关键词匹配作为备选
2. **审稿降级**: 当评分服务不可用时，跳过自动审稿直接进入记忆阶段

---

## Test Strategy

### 单元测试

| 模块 | 测试内容 |
|------|----------|
| WriterAgent | Prompt构建、字数统计、格式输出 |
| ReviewerAgent | 评分计算、逻辑检测 |
| MemoryAgent | 向量存取、检索排序 |
| Scheduler | 状态转换、迭代控制 |

### 集成测试

1. **写-审-记循环**: 测试完整的三章生成-审稿-入库流程
2. **重写迭代**: 测试评分不足时的重写流程
3. **断点恢复**: 测试系统重启后的状态恢复

### 端到端测试

1. **全书生成**: 给定完整大纲，验证能否生成指定字数的小说
2. **一致性检验**: 验证最终小说中的人物设定、世界观是否前后一致

---

## File Structure

```
/workspace/
├── frontend/                    # Vue3前端
│   ├── src/
│   │   ├── components/
│   │   ├── views/
│   │   ├── stores/
│   │   └── api/
│   └── package.json
│
├── backend/                    # Node.js后端
│   ├── src/
│   │   ├── routes/
│   │   ├── controllers/
│   │   ├── services/
│   │   ├── models/
│   │   └── index.js
│   └── package.json
│
├── agents/                    # Python智能体
│   ├── writer/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── prompts.py
│   ├── reviewer/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── prompts.py
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── embeddings.py
│   ├── common/
│   │   ├── types.py
│   │   └── config.py
│   └── main.py               # Python服务入口
│
├── storage/                   # 数据存储
│   ├── projects/             # 项目数据
│   └── rag/                  # RAG向量数据
│
└── config.yaml               # 配置文件
```

---

## Configuration

```yaml
# config.yaml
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
  batch_size: 3
  max_rewrite_count: 3
  pass_score_threshold: 8.0

review:
  weights:
    style: 0.3
    logic: 0.4
    detail: 0.3

rag:
  database: "storage/rag/novel.db"
  top_k: 5
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"

ai:
  model: "gpt-4o"
  temperature: 0.8
  max_tokens: 4096
```

---

## References

- EARS Syntax: https://ears.nl/
- LangChain RAG: https://python.langchain.com/docs/modules/data_connection/
- sqlite-vss: https://github.com/asg017/sqlite-vss
