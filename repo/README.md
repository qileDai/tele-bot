# 缘分居命理风水智能体（学习增强版）

基于 LangChain 1.0 + LangGraph + Redis + Chroma 的智能体系统，提供八字测算、起名打分、灵签查询等9种命理工具，并具备从对话中学习、知识向量化存储的能力。

## 功能特性

- 9个专业命理工具
- 短期记忆（Redis 会话历史）
- 长期记忆（RedisVL 用户偏好）
- 向量知识库（Chroma）自动学习与检索增强
- 用户反馈学习（高质量问答入库）
- 流式输出（SSE）
- Docker 一键部署

## 快速开始

1. 复制环境变量文件并填写密钥：
   ```bash
   cp .env.example .env
   # 编辑 .env 填入 OPENAI_API_KEY 和 YUANFENJU_API_KEY