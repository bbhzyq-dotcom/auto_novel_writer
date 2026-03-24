# Developer Guide - 开发者指南

## 环境要求

| 组件 | 版本 | 说明 |
|------|------|------|
| Node.js | >= 18.0 | 前端和API服务 |
| Python | >= 3.11 | 智能体服务 |
| npm | >= 9.0 | Node包管理 |
| pip | >= 23.0 | Python包管理 |

## 项目结构

```
/workspace/
├── frontend/          # Vue3前端
├── backend/           # Node.js后端
├── agents/            # Python智能体
├── storage/           # 数据存储
│   ├── projects/      # 项目数据
│   └── rag/           # RAG向量库
└── config.yaml        # 配置文件
```

## 环境配置

### 1. 配置文件

创建 `config.yaml`:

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
  batch_size: 3
  max_rewrite_count: 3
  pass_score_threshold: 8.0

ai:
  model: "gpt-4o"
  api_key: "${OPENAI_API_KEY}"
  temperature: 0.8
```

### 2. 环境变量

```bash
# .env
OPENAI_API_KEY=sk-...
```

## 安装步骤

### 1. 前端

```bash
cd frontend
npm install
```

### 2. 后端

```bash
cd backend
npm install
```

### 3. Python智能体

```bash
cd agents
pip install -r requirements.txt
```

**requirements.txt:**

```
langchain>=0.1.0
langchain-openai>=0.0.5
openai>=1.0.0
sqlite-vss>=0.1.0
sentence-transformers>=2.2.0
fastapi>=0.109.0
uvicorn>=0.27.0
pydantic>=2.0
```

## 启动服务

### 开发模式

```bash
# 终端1: 启动Python智能体服务
cd agents
uvicorn main:app --reload --port 8000

# 终端2: 启动Node.js后端
cd backend
npm run dev

# 终端3: 启动前端
cd frontend
npm run dev
```

### 生产模式

```bash
./scripts/deploy.sh
```

## 开发指南

### 添加新的智能体

1. 在 `agents/` 下创建新目录
2. 实现 `AgentInterface`
3. 在 `main.py` 中注册

```python
# agents/new_agent/agent.py
from common.types import AgentInterface, AgentRequest, AgentResponse

class NewAgent(AgentInterface):
    async def execute(self, action: str, payload: dict) -> AgentResponse:
        # 实现逻辑
        pass
```

```python
# main.py
from new_agent.agent import NewAgent

app.include_router(NewAgent().router)
```

### 修改RAG存储

当前使用SQLite，如需切换到Milvus:

```python
# agents/memory/store.py
from common.interfaces import VectorStoreInterface

class MilvusStore(VectorStoreInterface):
    def __init__(self, connection_uri: str):
        self.client = MilvusClient(uri=connection_uri)
    
    def add(self, chunks: List[Chunk]) -> None:
        # 实现
        pass
    
    def search(self, query: str, top_k: int) -> List[Chunk]:
        # 实现
        pass
```

## 测试

```bash
# Python智能体测试
cd agents
pytest tests/

# Node.js后端测试
cd backend
npm test

# 端到端测试
./scripts/e2e-test.sh
```

## 调试

### 查看Python日志

```bash
tail -f agents.log
```

### 查看Node日志

```bash
npm run dev  # 终端输出
```

## 部署

### Docker Compose

```yaml
services:
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
  
  backend:
    build: ./backend
    ports:
      - "3001:3001"
    environment:
      - PYTHON_AGENT_URL=http://agents:8000
  
  agents:
    build: ./agents
    ports:
      - "8000:8000"
```
