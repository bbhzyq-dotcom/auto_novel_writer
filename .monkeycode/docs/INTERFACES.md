# Interfaces - API接口定义

## 1. Node.js API Server

**Base URL**: `http://localhost:3000/api/v1`

### 1.1 项目管理

#### 创建项目
```
POST /projects
```

**Request Body:**
```json
{
    "title": "我的小说",
    "outline": {
        "synopsis": "故事梗概",
        "chapters": [
            {"title": "第一章", "summary": "章节简介"}
        ],
        "characters": [
            {"name": "张三", "description": "主角"}
        ],
        "world_settings": {}
    },
    "words_per_chapter": 4000
}
```

**Response:**
```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "idle",
    "created_at": "2026-03-24T10:00:00Z"
}
```

#### 获取项目详情
```
GET /projects/:id
```

**Response:**
```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "我的小说",
    "outline": {...},
    "status": "writing",
    "progress": {
        "total_chapters": 50,
        "completed_chapters": 12
    }
}
```

### 1.2 章节操作

#### 获取章节列表
```
GET /projects/:id/chapters
```

**Response:**
```json
{
    "chapters": [
        {
            "number": 1,
            "title": "第一章",
            "status": "finalized",
            "word_count": 3850,
            "score": 8.5
        }
    ]
}
```

#### 获取单章内容
```
GET /projects/:id/chapters/:num
```

**Response:**
```json
{
    "number": 1,
    "title": "第一章",
    "content": "章节正文...",
    "word_count": 3850,
    "status": "finalized",
    "versions": [
        {"version": 1, "score": 7.2, "finalized": false},
        {"version": 2, "score": 8.5, "finalized": true}
    ]
}
```

### 1.3 写作控制

#### 启动/继续写作
```
POST /projects/:id/write
```

**Request:**
```json
{
    "action": "start" | "continue"
}
```

**Response:**
```json
{
    "task_id": "task-uuid",
    "status": "writing",
    "current_batch": {
        "start": 13,
        "end": 15
    }
}
```

#### 获取进度
```
GET /projects/:id/progress
```

**Response:**
```json
{
    "total_chapters": 50,
    "completed_chapters": 12,
    "current_batch": {"start": 13, "end": 15},
    "batch_status": {
        "13": {"status": "finalized", "score": 8.2},
        "14": {"status": "finalized", "score": 8.0},
        "15": {"status": "writing"}
    }
}
```

### 1.4 RAG状态

#### 获取RAG知识库状态
```
GET /projects/:id/rag
```

**Response:**
```json
{
    "indexed_chapters": 12,
    "characters": [
        {"name": "张三", "first_appearance": 1}
    ],
    "world_settings": [
        {"key": "年代", "value": "2080"}
    ]
}
```

---

## 2. Python Agent Server

**Base URL**: `http://localhost:8000/agent`

### 2.1 写作智能体

#### 生成章节
```
POST /agent/write
```

**Request:**
```json
{
    "request_id": "req-001",
    "project_id": "project-uuid",
    "chapters": [
        {"number": 1, "title": "第一章", "summary": "..."},
        {"number": 2, "title": "第二章", "summary": "..."},
        {"number": 3, "title": "第三章", "summary": "..."}
    ],
    "context": [
        {"chapter": 0, "content": "...", "summary": "..."}
    ],
    "word_target": 4000,
    "style": "科幻"
}
```

**Response:**
```json
{
    "request_id": "req-001",
    "success": true,
    "data": {
        "chapters": [
            {
                "number": 1,
                "title": "第一章",
                "content": "生成的正文...",
                "word_count": 3850
            }
        ]
    }
}
```

#### 重写章节
```
POST /agent/rewrite
```

**Request:**
```json
{
    "request_id": "req-002",
    "chapter": {
        "number": 1,
        "content": "原内容..."
    },
    "feedback": {
        "issues": ["人物性格不一致", "情节推进太快"],
        "suggestions": ["保持主角冷静的性格"]
    }
}
```

### 2.2 审稿智能体

#### 审稿
```
POST /agent/review
```

**Request:**
```json
{
    "request_id": "req-003",
    "chapters": [
        {"number": 1, "content": "章节内容..."},
        {"number": 2, "content": "章节内容..."},
        {"number": 3, "content": "章节内容..."}
    ],
    "context": [
        {"chapter": 0, "summary": "..."}
    ]
}
```

**Response:**
```json
{
    "request_id": "req-003",
    "success": true,
    "data": {
        "reviews": [
            {
                "chapter_num": 1,
                "style_score": 8.5,
                "logic_score": 7.0,
                "detail_score": 8.0,
                "overall": 7.83
            }
        ],
        "overall_score": 7.8,
        "need_rewrite": true,
        "feedback": "第二章存在逻辑问题：主角前一秒还在地球，下一秒突然出现在火星。",
        "logic_issues": [
            {
                "chapter": 2,
                "location": "第3段",
                "description": "地理位置突变缺乏过渡",
                "severity": "high"
            }
        ]
    }
}
```

### 2.3 记忆智能体

#### 添加章节到RAG
```
POST /agent/memory/add
```

**Request:**
```json
{
    "request_id": "req-004",
    "project_id": "project-uuid",
    "chapters": [
        {
            "number": 1,
            "content": "章节正文...",
            "summary": "章节摘要"
        }
    ]
}
```

#### 检索上下文
```
POST /agent/memory/search
```

**Request:**
```json
{
    "request_id": "req-005",
    "project_id": "project-uuid",
    "query": "关于主角张三小时候的描写",
    "top_k": 5
}
```

**Response:**
```json
{
    "request_id": "req-005",
    "success": true,
    "data": {
        "results": [
            {
                "chapter_num": 1,
                "content": "张三小时候...",
                "similarity": 0.85
            }
        ]
    }
}
```

---

## 3. WebSocket事件

**端点**: `ws://localhost:3000/ws/:project_id`

| 事件 | 方向 | 数据 |
|------|------|------|
| `writing:start` | Server→Client | `{batch: [1,2,3]}` |
| `chapter:generated` | Server→Client | `{chapter: 1, content: "..."}` |
| `review:start` | Server→Client | `{chapters: [1,2,3]}` |
| `review:completed` | Server→Client | `{scores: {...}}` |
| `chapter:finalized` | Server→Client | `{chapter: 1, score: 8.5}` |
| `project:completed` | Server→Client | `{total_words: 200000}` |
| `error` | Server→Client | `{message: "..."}` |
