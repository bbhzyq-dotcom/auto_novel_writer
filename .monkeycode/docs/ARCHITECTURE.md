# Architecture Design - 系统架构设计

## 1. 系统分层

### 1.1 前端层 (Frontend Layer)

**技术栈**: Vue3 + Vite + TypeScript + Pinia

| 组件 | 职责 |
|------|------|
| `OutlineInput.vue` | 大纲编辑和提交 |
| `ChapterList.vue` | 章节列表展示 |
| `ChapterEditor.vue` | 单章内容查看 |
| `ProgressDashboard.vue` | 进度仪表盘 |
| `ReviewResult.vue` | 审稿结果展示 |

### 1.2 API服务层 (API Layer)

**技术栈**: Node.js + Express + TypeScript

| 模块 | 职责 |
|------|------|
| `ProjectController` | 项目管理API |
| `ChapterController` | 章节读写API |
| `AgentController` | 智能体调用API |
| `SchedulerService` | 调度协调逻辑 |

### 1.3 智能体层 (Agent Layer)

**技术栈**: Python 3.11+ + LangChain

| 智能体 | 职责 |
|--------|------|
| `WriterAgent` | 根据大纲和上下文生成章节 |
| `ReviewerAgent` | 审阅章节并给出评分 |
| `MemoryAgent` | 管理RAG知识库 |

---

## 2. 核心数据流

### 2.1 写作流程

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Scheduler
    participant Writer
    participant Memory
    participant Reviewer

    User->>Frontend: 提交大纲
    Frontend->>API: 创建项目
    API->>Scheduler: 初始化项目
    
    loop 每次三章
        Scheduler->>Memory: 获取上下文
        Memory-->>Scheduler: RAG检索结果
        
        Scheduler->>Writer: 生成三章
        Writer-->>Scheduler: 章节内容
        
        Scheduler->>Reviewer: 提交审稿
        Reviewer-->>Scheduler: 评分+意见
        
        alt 评分<8或有错误
            Scheduler->>Writer: 重写请求
            Writer-->>Scheduler: 新章节
            Scheduler->>Reviewer: 再次审稿
        end
        
        Scheduler->>Memory: 入库
        Memory-->>Scheduler: 完成
    end
    
    Scheduler-->>Frontend: 完成通知
```

---

## 3. 调度状态机

```mermaid
stateDiagram-v2
    [*] --> IDLE: 项目创建
    IDLE --> WRITING: start_write
    WRITING --> REVIEWING: chapters_generated
    REVIEWING --> MEMORIZING: approved(score>=8)
    REVIEWING --> WRITING: need_rewrite(score<8)
    MEMORIZING --> WRITING: next_batch
    MEMORIZING --> COMPLETED: all_done
    WRITING --> IDLE: pause
    COMPLETED --> [*]
    
    WRITING --> WRITING: rewrite_iteration
```

---

## 4. RAG知识库设计

### 4.1 向量存储

使用 `sqlite-vss` 实现轻量级向量检索：

```sql
-- 章节向量表
CREATE VIRTUAL TABLE chapters_vss USING sqlite-vss(
    embedding(384)
);

-- 检索时基于语义相似度
SELECT c.*, vss_search(chapters_vss, embedding) as similarity
FROM chapters c
JOIN chapters_vss ON c.id = chapters_vss.rowid
WHERE vss_search(chapters_vss, query_embedding, 5)
ORDER BY similarity DESC;
```

### 4.2 上下文窗口

- 每章分块: 500字/块
- 检索返回: Top-5 相关块
- 写作上下文: 当前章节前后各1章的关键信息

---

## 5. 错误处理策略

| 错误类型 | 处理方式 |
|----------|----------|
| AI超时 | 重试3次，指数退避 |
| AI不可用 | 切换备用模型 |
| RAG失败 | 回退到关键词检索 |
| Python崩溃 | 自动重启 |

---

## 6. 扩展性设计

### 6.1 智能体可插拔

```python
class AgentInterface:
    async def execute(self, action: str, payload: dict) -> AgentResponse:
        pass

# 新增智能体只需实现接口并注册
AgentRegistry.register("new_agent", NewAgent())
```

### 6.2 存储后端可切换

```python
class VectorStoreInterface:
    def add(self, chunks: List[Chunk]) -> None
    def search(self, query: str, top_k: int) -> List[Chunk]
    
# 从SQLite切换到Milvus只需实现接口
VectorStoreRegistry.register("milvus", MilvusStore())
```
