# 自动长篇小说写作系统

多智能体协作的AI小说创作引擎，支持PyInstaller打包为桌面图形化客户端。

## 功能介绍

### 核心功能

| 功能 | 说明 |
|------|------|
| **项目管理** | 创建、选择、查看、删除、导入导出多项目 |
| **写作引擎** | 集成WriterAgent智能生成章节内容 |
| **审稿评分** | 集成ReviewerAgent评分（风格30% + 逻辑40% + 细节30%），显示修改意见 |
| **RAG记忆** | SQLite本地存储，自动检索上下文，支持查看状态和清除 |
| **多AI平台** | 支持 OpenAI/Claude/Azure/Ollama/Custom API |
| **版本历史** | 保存所有历史版本，支持查看历史内容 |
| **一键导出** | 导出完整小说文本txt，或导出完整项目数据 |

### 写作流程

```
写作 → 审稿 → 记忆 → 下一批章节
 ↓        ↓
不达标   重写（最多3次）
 ↓
评分≥8分 → 定稿
```

## 系统要求

- Python 3.11+
- Windows/macOS/Linux

## 安装依赖

```bash
# 安装GUI依赖
pip install -r requirements-gui.txt --break-system-packages

# 安装智能体依赖
cd agents && pip install -r requirements.txt --break-system-packages
```

## 快速开始

### 1. 运行GUI客户端

```bash
python gui/main.py
```

### 2. 配置AI平台

首次使用需要在「设置」标签中配置AI API：

- **OpenAI**: 输入API Key和选择模型（gpt-4o/gpt-4o-mini）
- **Anthropic**: 输入API Key和选择模型（claude-sonnet-4）
- **Azure**: 配置Endpoint、API Key和部署名
- **Ollama**: 配置本地地址（默认http://localhost:11434）和模型
- **Custom**: 配置Base URL、API Key和模型名

### 3. 创建项目

1. 点击「项目」标签
2. 点击「新建项目」
3. 填写小说标题
4. 填写故事简介
5. 编写章节大纲（格式：`章节名|简介`）

```
第一章 觉醒|主角在实验室醒来，发现记忆全无
第二章 逃离|发现真相后决定逃离实验室
第三章 冒险|进入外面的世界，遭遇各种挑战
```

6. 设置目标字数和每章字数
7. 点击「创建」

### 4. 开始写作

1. 在项目列表中选择刚创建的项目
2. 点击「开始写作」
3. 系统自动执行写-审-记循环
4. 实时查看进度、章节内容和审稿评分

### 5. 导出小说

1. 在项目详情页点击「导出小说」
2. 选择保存位置
3. 获取完整小说文本文件

## PyInstaller打包

```bash
# 打包为可执行文件
pip install pyinstaller --break-system-packages
pyinstaller auto_novel_writer.spec --clean

# 打包完成后，可执行文件位于
dist/AutoNovelWriter
```

## 目录结构

```
/workspace/
├── gui/                      # GUI客户端
│   ├── main.py              # 入口文件
│   ├── main_window.py       # 主窗口
│   ├── config.py            # 配置管理
│   ├── controllers/         # 控制器
│   └── views/               # 视图组件
│
├── agents/                   # 智能体层
│   ├── writer/              # 写作智能体
│   ├── reviewer/            # 审稿智能体
│   ├── memory/              # 记忆智能体(RAG)
│   └── common/              # 共享模块
│
├── storage/                  # 数据存储
│   ├── projects/            # 项目数据(JSON)
│   └── rag/                 # RAG向量数据库
│
├── config.yaml               # 配置文件
├── requirements-gui.txt      # GUI依赖
└── auto_novel_writer.spec   # PyInstaller配置
```

## 常见问题

### Q: 写作时提示"AI调用失败"
A: 检查「设置」中的API Key是否正确配置，以及网络是否能访问AI平台。

### Q: 如何使用本地模型(Ollama)?
A: 确保Ollama服务运行在 `localhost:11434`，然后在设置中选择Ollama平台并配置模型名。

### Q: 章节评分一直不达标怎么办?
A: 可以在设置中调整最大重写次数，或降低通过分数阈值（默认8.0）。

## License

MIT
