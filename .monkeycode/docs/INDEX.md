# Auto Novel Writer - 自动长篇小说写作系统

## 项目概述

本项目是一个**多智能体协作的自动长篇小说写作系统**，通过写作智能体、审稿智能体和记忆智能体的协同工作，实现长篇小说的自动生成。

## 核心特性

- **多智能体协作**: 写作-审稿-记忆三阶段循环
- **RAG知识库**: 基于向量数据库保持长期记忆一致性
- **迭代优化**: 自动重写直到评分达标
- **Web服务**: 提供友好的交互界面

## 技术架构

```
前端 (Vue3) → API服务 (Node.js) → 调度器 → 智能体层 (Python)
                                                    ↓
                                          ┌──────┴──────┐
                                          ↓             ↓
                                     写作智能体    审稿智能体
                                          ↓
                                     记忆智能体 → SQLite RAG
```

## 文档结构

| 文档 | 说明 |
|------|------|
| [架构设计](./ARCHITECTURE.md) | 系统架构和组件设计 |
| [接口定义](./INTERFACES.md) | API接口规格 |
| [开发指南](./DEVELOPER_GUIDE.md) | 开发环境配置 |
| [specs/](../specs/auto-novel-writer/) | 详细需求和设计规格 |

## 快速开始

```bash
# 安装依赖
cd frontend && npm install
cd ../backend && npm install
cd ../agents && pip install -r requirements.txt

# 启动服务
./scripts/dev.sh
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue3 + Vite + Pinia |
| 后端 | Node.js + Express |
| 智能体 | Python 3.11+ |
| AI | OpenAI GPT-4o / Claude |
| RAG | SQLite + sqlite-vss |
