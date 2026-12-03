# 应用说明 — 多Agent临床医学智能助手

基于 **LangGraph + FastAPI + Streamlit + GraphRAG + PostgreSQL** 构建。

当前版本已支持**中文优先输入**：
- 完整临床分析接口支持中文病历描述
- ICD-10 搜索支持中文关键词
- DDI 检查支持常见中文药名
- Streamlit WebUI 支持多Agent协同过程可视化展示
- 系统内部仍保留英文标准编码和字段规范，保证兼容性

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的模型配置
# OpenAI 示例：
#   OPENAI_API_KEY=sk-...
#   OPENAI_MODEL=gpt-4o-mini
#
# DeepSeek 示例（OpenAI 兼容接口）：
#   OPENAI_API_KEY=sk-...
#   OPENAI_MODEL=deepseek-chat
#   OPENAI_BASE_URL=https://api.deepseek.com/v1
#
# GraphRAG 默认是离线模式；如需启用 Neo4j 在线图谱检索：
#   GRAPHRAG_BACKEND=neo4j
#   NEO4J_BOOTSTRAP_ON_STARTUP=true
# API 启动时会自动导入 app/data/neo4j_seed.cypher
#
# WebUI 默认通过 STREAMLIT_API_BASE_URL 连接 API
# 本地运行可保持默认：
#   STREAMLIT_API_BASE_URL=http://localhost:8000
#
# 如果使用 docker compose，系统会自动把数据库和 API 地址切换为容器内服务地址

# 3. 启动 FastAPI 服务
uvicorn src.api.main:app --reload --port 8000

# 4. 新开终端，启动 Streamlit WebUI
streamlit run streamlit_app.py --server.port 8501

# 5. 打开页面
# http://localhost:8000/docs
# http://localhost:8501
```

## Docker 启动

```bash
docker compose up -d
```

启动后默认可访问：
- FastAPI 文档：`http://localhost:8000/docs`
- Streamlit WebUI：`http://localhost:8501`

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/clinical/analyze` | 运行完整5-Agent Pipeline |
| POST | `/api/v1/clinical/icd10/search` | 搜索ICD-10编码 |
| GET  | `/api/v1/clinical/icd10/{code}` | 查询特定ICD-10编码 |
| POST | `/api/v1/clinical/ddi/check` | 药物交互检查 |
| GET  | `/health` | 健康检查 |

## 运行测试

```bash
pytest tests/ -v
```

## WebUI 功能

- 多Agent协同分析流程展示
- ICD-10 中文搜索
- 药物交互检查
- API 健康检查
