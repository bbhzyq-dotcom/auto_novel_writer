# Design Document - GUI客户端重构

Feature Name: gui-client
Updated: 2026-03-24

## Description

将自动长篇小说写作系统从 Web 架构（Vue3 + Node.js + Python）重构为基于 PyQt5/PyQt6 的桌面图形化客户端，通过 PyInstaller 打包为单文件可执行程序。

## Architecture

### 整体架构

```mermaid
graph TD
    subgraph GUI Layer
        MainWindow[主窗口]
        ProjectView[项目视图]
        WritingView[写作视图]
        SettingsView[设置视图]
        LogPanel[日志面板]
    end
    
    subgraph Controller Layer
        ProjectController[项目管理控制器]
        WritingController[写作流程控制器]
        ConfigController[配置控制器]
    end
    
    subgraph Agent Layer
        WriterAgent[写作智能体]
        ReviewerAgent[审稿智能体]
        MemoryAgent[记忆智能体]
    end
    
    subgraph Storage Layer
        ProjectStore[项目存储 JSON]
        RAGStore[RAG存储 SQLite]
        ConfigStore[配置存储]
    end
    
    MainWindow --> ProjectController
    MainWindow --> WritingController
    MainWindow --> ConfigController
    
    ProjectController --> ProjectStore
    WritingController --> WriterAgent
    WritingController --> ReviewerAgent
    WritingController --> MemoryAgent
    WritingController --> ProjectStore
    WritingController --> RAGStore
    ConfigController --> ConfigStore
    ConfigController --> WriterAgent
    ConfigController --> ReviewerAgent
```

### GUI层级结构

```mermaid
graph TD
    MainWindow[MainWindow 主窗口]
    TabWidget[QTabWidget 标签页]
    
    TabWidget --> ProjectTab[项目列表Tab]
    TabWidget --> WritingTab[写作进度Tab]
    TabWidget --> SettingsTab[设置Tab]
    
    ProjectTab --> ProjectListWidget[项目列表 QListWidget]
    ProjectTab --> ProjectDetailWidget[项目详情 QWidget]
    
    WritingTab --> ProgressWidget[进度显示 QWidget]
    WritingTab --> ChapterListWidget[章节列表 QListWidget]
    WritingTab --> ChapterContentWidget[章节内容 QTextEdit]
    
    SettingsTab --> AIConfigWidget[AI配置 QWidget]
    SettingsTab --> WritingConfigWidget[写作配置 QWidget]
    SettingsTab --> RAGManageWidget[RAG管理 QWidget]
    
    MainWindow --> LogDock[日志停靠面板 QDockWidget]
```

## Components and Interfaces

### GUI组件

| 组件 | 描述 | 主要控件 |
|------|------|----------|
| `MainWindow` | 主窗口，包含菜单栏、标签页、日志面板 | QMainWindow |
| `ProjectListWidget` | 项目列表，显示所有小说项目 | QListWidget + QStackedWidget |
| `ProjectDetailWidget` | 项目详情，包含章节列表和操作按钮 | QWidget + QVBoxLayout |
| `WritingControlWidget` | 写作控制，显示进度和开始/暂停按钮 | QWidget |
| `ChapterListWidget` | 章节列表，带版本和评分显示 | QListWidget |
| `ChapterContentWidget` | 章节内容查看器 | QTextEdit |
| `ReviewHistoryWidget` | 审稿历史，显示评分变化 | QTableWidget |
| `AIConfigWidget` | AI平台配置，支持多平台 | QTabWidget + QFormLayout |
| `WritingSettingsWidget` | 写作参数配置 | QFormLayout |
| `RAGManageWidget` | RAG知识库管理 | QLabel + QPushButton |
| `LogPanel` | 日志面板，显示运行日志 | QTextEdit |

### 控制器接口

| 控制器 | 职责 | 主要方法 |
|--------|------|----------|
| `ProjectController` | 项目的CRUD操作 | `create_project()`, `load_projects()`, `delete_project()`, `export_novel()` |
| `WritingController` | 写作流程调度 | `start_writing()`, `pause_writing()`, `get_progress()` |
| `ConfigController` | 配置管理 | `load_config()`, `save_config()`, `validate_api_key()` |

### 智能体接口（复用现有）

| 智能体 | 职责 | 主要方法 |
|--------|------|----------|
| `WriterAgent` | 生成章节内容 | `write_chapters()`, `rewrite_chapter()` |
| `ReviewerAgent` | 审稿评分 | `review_chapters()` |
| `MemoryAgent` | RAG知识库管理 | `add_chapters()`, `search()`, `get_summary()` |

## Data Models

### 配置数据结构

```python
@dataclass
class AIConfig:
    default_provider: str  # openai/anthropic/azure/ollama/custom
    providers: Dict[str, ProviderConfig]
    agent_configs: Dict[str, AgentAIConfig]  # writer/reviewer配置

@dataclass
class ProviderConfig:
    api_key: str
    base_url: Optional[str] = None
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None

@dataclass
class WritingConfig:
    words_per_chapter: int = 4000
    batch_size: int = 3
    max_rewrite_count: int = 3
    pass_score_threshold: float = 8.0
    review_weights: Dict[str, float] = None  # style/logic/detail
```

### 项目数据结构（复用现有）

项目数据继续使用现有的 JSON 结构，存储在 `storage/projects/` 目录。

## Correctness Properties

1. **启动正确性**: 客户端启动时必须验证所有必要目录存在，不存在则自动创建
2. **配置持久化**: 所有配置修改必须立即保存到本地文件
3. **进度可恢复**: 写作暂停后必须保存完整状态，重启后可继续
4. **线程安全**: 智能体调用必须在后台线程执行，UI响应不阻塞
5. **资源清理**: 窗口关闭时必须正确释放所有资源

## Error Handling

| 错误类型 | 处理策略 |
|----------|----------|
| AI API调用失败 | 记录日志到LogPanel，显示错误提示，提供重试按钮 |
| 网络不可用 | 检测网络状态，提示用户检查网络连接 |
| 存储空间不足 | 检测磁盘空间，不足时警告用户 |
| 配置文件损坏 | 自动备份并重新创建默认配置 |
| RAG数据库错误 | 记录错误，提供清除重建选项 |

## PyInstaller打包配置

```spec
# auto_novel_writer.spec
import sys
from PyInstaller.utils.qualifiers import Heimdall

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[
        ('./storage', 'storage'),  # 包含存储目录
    ],
    hiddenimports=[
        'agents.writer.agent',
        'agents.reviewer.agent',
        'agents.memory.agent',
        'agents.common.ai_client',
        'agents.common.config',
        'agents.common.types',
    ],
    ...
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name='AutoNovelWriter',
    debug=False,
    runtime_tmpdir=None,
    console=False,  # Windows下隐藏控制台
    ...
)

app = BUNDLE(
    exe,
    ...
)
```

## 文件结构

```
/workspace/
├── gui/                      # 新增：GUI客户端
│   ├── __init__.py
│   ├── main.py              # 入口文件
│   ├── main_window.py       # 主窗口
│   ├── controllers/         # 控制器
│   │   ├── __init__.py
│   │   ├── project.py
│   │   ├── writing.py
│   │   └── config.py
│   ├── views/               # 视图组件
│   │   ├── __init__.py
│   │   ├── project.py
│   │   ├── writing.py
│   │   ├── settings.py
│   │   └── log.py
│   └── utils/               # 工具函数
│       ├── __init__.py
│       └── thread.py
│
├── agents/                   # 现有：智能体层
│   ├── main.py              # FastAPI入口（保留供调试）
│   ├── writer/
│   ├── reviewer/
│   ├── memory/
│   └── common/
│
├── storage/                  # 数据存储
│   ├── projects/            # 项目JSON
│   └── rag/                 # RAG SQLite
│
├── config.yaml               # 配置文件
├── requirements-gui.txt      # 新增：GUI依赖
└── build.spec               # 新增：PyInstaller配置
```

## 依赖清单

```
# requirements-gui.txt
PyQt5>=5.15.0
pyinstaller>=6.0.0
```

## Test Strategy

### 单元测试
- 控制器逻辑测试
- 配置序列化测试
- 项目数据结构验证

### 集成测试
- GUI启动测试（无API Key场景）
- 项目CRUD测试
- 模拟写作流程测试

### 打包测试
- Windows打包测试
- macOS打包测试
- Linux打包测试
- 跨平台运行测试
