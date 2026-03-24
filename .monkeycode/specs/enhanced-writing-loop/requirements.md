# Requirements Document - 增强型写作循环控制

## Introduction

为GUI客户端添加用户可控的写作-审稿-记忆循环控制机制，支持手动/自动模式切换、阶段重做、提示词自定义和RAG增强管理。

## Glossary

- **WritingLoop**: 写作-审稿-记忆三阶段作为一个原子循环单元
- **ManualMode**: 手动模式，每完成一个阶段需要用户确认才进入下一阶段
- **AutoMode**: 自动模式，用户定义循环次数后自动执行
- **StageRedo**: 阶段重做，用户对某个阶段结果不满意可要求重新执行
- **PromptTemplate**: 用户可自定义的提示词模板
- **RAGEditor**: RAG知识库的手动编辑界面

## Requirements

### RQ-001: 三阶段循环控制

**User Story:** AS a 用户, I want 控制写作循环的执行方式, so that 灵活掌控写作进度和质量

#### Acceptance Criteria

1. WHEN 用户启动写作, THEN 系统 SHALL 显示循环控制面板供用户选择模式
2. WHEN 用户选择手动模式, THEN 系统 SHALL 在每个阶段完成后暂停等待用户确认
3. WHEN 用户选择自动模式, THEN 系统 SHALL 提示用户输入自动循环次数并自动执行
4. THE 用户 SHALL 能够在写作过程中切换手动/自动模式

### RQ-002: 阶段重做机制

**User Story:** AS a 用户, I want 对不满意的阶段结果要求重新执行, so that 提高内容质量

#### Acceptance Criteria

1. WHEN 写作阶段完成, THEN 系统 SHALL 显示「重新写作」按钮供用户选择
2. WHEN 审稿阶段完成, THEN 系统 SHALL 显示「重新审稿」按钮供用户选择
3. WHEN 记忆阶段完成, THEN 系统 SHALL 显示「重新记忆」按钮供用户选择
4. WHEN 用户点击重新执行, THEN 系统 SHALL 使用相同的上下文重新执行该阶段
5. THE 重做次数 SHALL 受最大重写次数限制

### RQ-003: 提示词自定义

**User Story:** AS a 用户, I want 查看和修改写作/审稿提示词, so that 优化生成内容的风格和质量

#### Acceptance Criteria

1. WHEN 用户进入设置页面, THEN 系统 SHALL 显示写作提示词模板和审稿提示词模板
2. THE 系统 SHALL 支持查看完整提示词内容
3. THE 系统 SHALL 支持编辑修改提示词模板
4. WHEN 用户修改提示词并保存, THEN 系统 SHALL 将修改保存到项目配置
5. WHEN 写作/审稿执行时, THEN 系统 SHALL 使用用户修改后的提示词
6. THE 用户 SHALL 能够重置提示词为默认模板

### RQ-004: RAG增强管理

**User Story:** AS a 用户, I want 手动管理RAG知识库内容, so that 人机结合更紧密

#### Acceptance Criteria

1. WHEN 用户进入RAG管理页面, THEN 系统 SHALL 显示当前项目的所有RAG内容条目
2. THE 系统 SHALL 支持查看每条RAG内容的详情（章节号、内容摘要、相似度等）
3. THE 系统 SHALL 支持新增RAG条目
4. THE 系统 SHALL 支持编辑现有RAG条目的内容
5. THE 系统 SHALL 支持删除RAG条目
6. THE 系统 SHALL 支持按关键词搜索RAG内容
7. WHEN 用户新增或修改RAG内容, THEN 系统 SHALL 立即更新向量数据库

### RQ-005: 循环状态显示

**User Story:** AS a 用户, I want 实时了解当前循环进度, so that 掌握写作状态

#### Acceptance Criteria

1. WHEN 写作进行中, THEN 界面 SHALL 显示当前阶段（写作/审稿/记忆）
2. WHEN 写作进行中, THEN 界面 SHALL 显示当前批次和总批次
3. WHEN 写作进行中, THEN 界面 SHALL 显示已完成循环次数和目标循环次数
4. THE 状态 SHALL 支持暂停、继续、停止操作

### RQ-006: 阶段执行结果确认

**User Story:** AS a 用户, I want 在每个阶段完成后查看结果并决定下一步, so that 控制写作流程

#### Acceptance Criteria

1. WHEN 写作阶段完成, THEN 系统 SHALL 显示生成的章节预览供用户确认
2. WHEN 审稿阶段完成, THEN 系统 SHALL 显示评分结果和修改意见供用户确认
3. WHEN 记忆阶段完成, THEN 系统 SHALL 显示记忆存储状态供用户确认
4. WHEN 用户确认, THEN 系统 SHALL 进入下一阶段
5. WHEN 用户选择重做, THEN 系统 SHALL 重新执行当前阶段
6. WHEN 用户选择跳过, THEN 系统 SHALL 跳过当前阶段进入下一阶段
