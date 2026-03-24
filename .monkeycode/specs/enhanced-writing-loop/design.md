# Design Document - 增强型写作循环控制

Feature Name: enhanced-writing-loop
Updated: 2026-03-24

## Description

为GUI客户端添加用户可控的写作-审稿-记忆循环控制机制，支持手动/自动模式切换、阶段重做、提示词自定义和RAG增强管理。

## Architecture

### 增强后的循环状态机

```mermaid
stateDiagram-v2
    [*] --> IDLE: 项目创建
    IDLE --> WRITING: start_write
    
    WRITING --> WRITING: 手动模式暂停
    WRITING --> REVIEW: 写作完成/确认
    
    REVIEW --> REVIEW: 手动模式暂停
    REVIEW --> MEMORIZING: 审稿完成/确认
    REVIEW --> WRITING: 用户重做
    
    MEMORIZING --> MEMORIZING: 手动模式暂停
    MEMORIZING --> WRITING: 记忆完成/下一循环
    MEMORIZING --> COMPLETED: 全部完成
    
    WRITING --> IDLE: 用户停止
    REVIEW --> IDLE: 用户停止
    MEMORIZING --> IDLE: 用户停止
```

### 阶段确认流程

```mermaid
sequenceDiagram
    participant User
    participant GUI
    participant WritingController
    participant Agent
    
    Agent->>GUI: 阶段完成
    GUI->>User: 显示结果+确认按钮
    User->>GUI: 确认/重做/跳过
    alt 确认
        GUI->>WritingController: 进入下一阶段
    else 重做
        GUI->>WritingController: 重新执行当前阶段
    else 跳过
        GUI->>WritingController: 跳过当前阶段
    end
```

## Data Models

### 循环控制配置

```python
@dataclass
class LoopControlConfig:
    mode: Literal["manual", "auto"] = "manual"
    auto_loop_count: int = 1
    current_loop: int = 1
    current_stage: Literal["writing", "review", "memorizing", "idle"] = "idle"

@dataclass
class StageResult:
    stage: str
    success: bool
    data: Any
    message: str

@dataclass
class PromptTemplates:
    writer_system: str = ""
    writer_user: str = ""
    reviewer_system: str = ""
    reviewer_user: str = ""
```

### 项目配置扩展

```python
@dataclass
class ProjectConfig:
    # ... existing fields ...
    loop_config: LoopControlConfig = None
    prompt_templates: PromptTemplates = None
    
    def __post_init__(self):
        if self.loop_config is None:
            self.loop_config = LoopControlConfig()
        if self.prompt_templates is None:
            self.prompt_templates = PromptTemplates()
```

## Components and Interfaces

### WritingController 增强

```python
class WritingController:
    def __init__(self, ...):
        # ... existing ...
        self.loop_config = LoopControlConfig()
        self.stage_callback = None  # 阶段完成回调
        
    async def start_writing(self, project_id: str, mode: str = "manual", auto_count: int = 1):
        """启动写作，支持手动/自动模式"""
        
    async def execute_writing_stage(self, batch_chapters) -> StageResult:
        """执行写作阶段，返回结果供用户确认"""
        
    async def execute_review_stage(self, chapters) -> StageResult:
        """执行审稿阶段，返回结果供用户确认"""
        
    async def execute_memorizing_stage(self, chapters) -> StageResult:
        """执行记忆阶段，返回结果供用户确认"""
        
    def pause_for_confirmation(self, result: StageResult):
        """暂停等待用户确认"""
        
    def redo_stage(self, stage: str):
        """重做指定阶段"""
```

### 新增UI组件

| 组件 | 描述 |
|------|------|
| `LoopControlPanel` | 循环控制面板：模式选择、循环次数设置 |
| `StageConfirmDialog` | 阶段确认对话框：显示结果，确认/重做/跳过按钮 |
| `PromptEditorWidget` | 提示词编辑器：查看和修改提示词模板 |
| `RAGEditorWidget` | RAG增强编辑器：增删改查RAG内容 |

### RAGEditorWidget 功能

```python
class RAGEditorWidget(QWidget):
    def __init__(self, memory_agent, parent=None):
        self.memory_agent = memory_agent
        
    def load_content(self, project_id: str):
        """加载项目所有RAG内容"""
        
    def add_content(self, chapter_num: int, content: str, summary: str):
        """新增RAG条目"""
        
    def edit_content(self, entry_id: int, new_content: str, new_summary: str):
        """编辑RAG条目"""
        
    def delete_content(self, entry_id: int):
        """删除RAG条目"""
        
    def search_content(self, keyword: str):
        """搜索RAG内容"""
```

## Prompt Templates Storage

提示词模板存储在项目配置中，每个项目独立保存：

```json
{
  "id": "project-id",
  "title": "小说标题",
  "prompt_templates": {
    "writer_system": "你是一位专业的小说作家...",
    "writer_user": "请根据以下大纲写第{chapter_num}章...",
    "reviewer_system": "你是一位专业的小说审稿编辑...",
    "reviewer_user": "请审阅以下章节内容..."
  }
}
```

默认提示词从 `agents/writer/prompts.py` 和 `agents/reviewer/prompts.py` 读取。

## File Structure Changes

```
gui/
├── controllers/
│   └── writing.py      # 增强：添加阶段控制逻辑
├── views/
│   ├── writing.py      # 增强：添加LoopControlPanel
│   ├── settings.py     # 增强：添加PromptEditorWidget
│   └── rag_editor.py  # 新增：RAG增强编辑器
└── main.py            # 增强：集成新组件
```

## Implementation Steps

1. **Phase 1: Loop Control Foundation**
   - 添加 `LoopControlConfig` 数据结构
   - 修改 `WritingController` 支持手动/自动模式
   - 添加阶段确认回调机制

2. **Phase 2: Stage Confirmation UI**
   - 创建 `StageConfirmDialog` 对话框
   - 创建 `LoopControlPanel` 面板
   - 修改 `WritingView` 集成阶段控制

3. **Phase 3: Prompt Editor**
   - 添加 `PromptTemplates` 数据结构
   - 创建 `PromptEditorWidget`
   - 修改 Agent 调用支持自定义提示词

4. **Phase 4: RAG Enhancement**
   - 扩展 `MemoryAgent` 支持 CRUD 操作
   - 创建 `RAGEditorWidget`
   - 添加搜索功能

## Error Handling

| 场景 | 处理方式 |
|------|----------|
| 阶段执行失败 | 显示错误，提供重试选项 |
| 用户取消操作 | 暂停循环，等待用户决定 |
| RAG操作失败 | 显示错误，保留操作界面 |
| 提示词格式错误 | 验证并提示用户修正 |
