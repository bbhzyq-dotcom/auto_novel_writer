# Requirements Document - GUI客户端重构

## Introduction

将自动长篇小说写作系统从 Web 架构（Vue3 + Node.js + Python）重构为 PyInstaller 可打包的桌面图形化客户端，简化部署和运行流程。

## Glossary

- **GUI Client**: 基于 PyQt5/PyQt6 的桌面图形化应用程序
- **Agent Layer**: 现有的 Python 智能体层（WriterAgent, ReviewerAgent, MemoryAgent）
- **RAG**: 检索增强生成，用于保持长期记忆一致性
- **Project**: 小说写作项目，包含大纲、章节、审稿记录等

## Requirements

### RQ-001: 桌面客户端框架

**User Story:** AS a 用户, I want 使用独立的桌面客户端, so that 不需要启动多个服务和浏览器即可创作小说

#### Acceptance Criteria

1. WHEN 用户启动客户端可执行文件, THEN 系统 SHALL 直接显示主界面，无需额外安装或配置
2. WHEN 用户双击客户端图标, THEN 系统 SHALL 在 5 秒内完成启动并显示主窗口
3. THE 系统 SHALL 支持 Windows/macOS/Linux 三大平台
4. THE 系统 SHALL 可通过 PyInstaller 打包为单文件可执行程序

### RQ-002: 多AI平台支持

**User Story:** AS a 用户, I want 在客户端中配置AI API, so that 可以选择不同的AI平台进行写作

#### Acceptance Criteria

1. WHEN 用户打开设置界面, THEN 系统 SHALL 显示所有支持的AI平台配置选项
2. WHEN 用户选择OpenAI平台, THEN 系统 SHALL 要求用户输入 API Key 和选择模型
3. WHEN 用户选择Anthropic平台, THEN 系统 SHALL 要求用户输入 API Key 和选择模型
4. WHEN 用户选择Ollama平台, THEN 系统 SHALL 要求用户配置本地服务地址和模型名
5. WHEN 用户选择Azure OpenAI平台, THEN 系统 SHALL 要求用户输入 Endpoint、API Key 和部署名称
6. WHEN 用户选择Custom API平台, THEN 系统 SHALL 要求用户输入 Base URL、API Key 和模型名
7. WHEN 用户点击保存配置, THEN 系统 SHALL 将配置写入本地配置文件
8. THE 系统 SHALL 支持为不同智能体配置不同的AI平台和模型

### RQ-003: 项目管理功能

**User Story:** AS a 用户, I want 创建和管理多个小说项目, so that 可以同时进行多本小说的创作

#### Acceptance Criteria

1. WHEN 用户点击新建项目, THEN 系统 SHALL 显示项目创建对话框
2. WHEN 用户填写小说标题、简介、大纲后点击创建, THEN 系统 SHALL 创建新项目并保存到本地存储
3. WHEN 用户在项目列表中选择一个项目, THEN 系统 SHALL 显示项目详情和章节列表
4. WHEN 用户点击删除项目, THEN 系统 SHALL 弹出确认对话框，确认后删除项目和所有相关数据
5. THE 系统 SHALL 支持项目数据的导入导出

### RQ-004: 写作流程控制

**User Story:** AS a 用户, I want 一键启动写作, so that 系统自动执行写-审-记循环直到完成

#### Acceptance Criteria

1. WHEN 用户在项目详情页点击开始写作, THEN 系统 SHALL 启动写作流程：写3章→审稿→记忆
2. WHEN 系统正在执行写作, THEN 界面 SHALL 实时显示当前进度（正在写作第X章/审稿中/存储记忆中）
3. WHEN 用户点击暂停, THEN 系统 SHALL 停止当前写作流程并保存进度
4. WHEN 章节评分达标（≥8分）且无高严重性错误, THEN 系统 SHALL 自动将章节标记为已定稿
5. WHEN 章节评分不达标, THEN 系统 SHALL 自动触发重写（最多3次）
6. WHEN 重写次数超过限制仍未达标, THEN 系统 SHALL 提示用户人工介入
7. WHEN 全部章节写作完成, THEN 系统 SHALL 显示完成通知

### RQ-005: 章节查看与编辑

**User Story:** AS a 用户, I want 查看和编辑章节内容, so that 可以了解写作进度并手动调整

#### Acceptance Criteria

1. WHEN 用户在章节列表中选择一个章节, THEN 系统 SHALL 在右侧显示章节内容和版本历史
2. WHEN 用户点击版本历史中的某个版本, THEN 系统 SHALL 显示该版本的内容
3. WHEN 用户点击导出小说, THEN 系统 SHALL 将所有已定稿章节合并为文本文件并保存
4. THE 系统 SHALL 支持章节内容的复制

### RQ-006: 审稿历史记录

**User Story:** AS a 用户, I want 查看审稿评分和修改意见, so that 了解章节质量变化

#### Acceptance Criteria

1. WHEN 用户切换到审稿记录标签, THEN 系统 SHALL 显示所有章节的评分历史
2. THE 系统 SHALL 显示每个版本的风格分、逻辑分、细节分和综合分
3. THE 系统 SHALL 显示每次审稿的修改意见

### RQ-007: RAG知识库管理

**User Story:** AS a 用户, I want 管理RAG知识库, so that 可以查看和控制记忆存储

#### Acceptance Criteria

1. WHEN 用户进入项目设置页面, THEN 系统 SHALL 显示RAG知识库的当前状态（章节数、角色数、世界观设定数）
2. WHEN 用户点击清除记忆, THEN 系统 SHALL 弹出确认对话框，确认后清除该项目的所有RAG数据
3. THE 系统 SHALL 在写作过程中自动将定稿章节存入RAG知识库

### RQ-008: 配置管理

**User Story:** AS a 用户, I want 管理应用配置, so that 可以调整写作参数

#### Acceptance Criteria

1. WHEN 用户进入设置页面, THEN 系统 SHALL 显示当前AI配置
2. WHEN 用户调整写作参数（每批章节数、最大重写次数、目标字数等）, THEN 系统 SHALL 保存配置
3. THE 系统 SHALL 支持配置导入导出

### RQ-009: 错误处理与日志

**User Story:** AS a 用户, I want 查看运行日志, so that 可以排查问题和了解系统状态

#### Acceptance Criteria

1. WHEN AI调用失败, THEN 系统 SHALL 在日志面板显示错误信息并提供重试选项
2. WHEN 系统发生异常, THEN 系统 SHALL 记录错误日志并显示友好的错误提示
3. THE 日志 SHALL 支持滚动查看和日志级别过滤
