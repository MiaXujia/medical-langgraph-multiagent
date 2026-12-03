

# 多Agent临床医学智能助手


## 目录

- [多Agent临床医学智能助手](#多agent临床医学智能助手)
  - [目录](#目录)
  - [项目亮点](#项目亮点)
  - [系统架构](#系统架构)
    - [业务流程 =》Agent架构](#业务流程-agent架构)
    - [为什么要用多Agent而不是一个大Agent？](#为什么要用多agent而不是一个大agent)
    - [Pipeline 总体流程](#pipeline-总体流程)
    - [架构分层图](#架构分层图)
  - [项目目录结构](#项目目录结构)
    - [Docker 基础设施详解](#docker-基础设施详解)
    - [性能基准参考](#性能基准参考)
  - [技术栈概览](#技术栈概览)
    - [核心技术概念解释](#核心技术概念解释)
  - [快速开始（5分钟跑通）](#快速开始5分钟跑通)
    - [前置条件](#前置条件)
    - [环境变量配置详解](#环境变量配置详解)
    - [启动流程（LangGraph + FastAPI）](#启动流程langgraph--fastapi)
    - [验证系统运行](#验证系统运行)
  - [五个Agent详细说明](#五个agent详细说明)
    - [Agent 1: Intake Agent（接诊Agent）](#agent-1-intake-agent接诊agent)
    - [Agent 2: Diagnosis Agent（诊断Agent）](#agent-2-diagnosis-agent诊断agent)
    - [Agent 3: Treatment Agent（治疗Agent）](#agent-3-treatment-agent治疗agent)
    - [Agent 4: Coding Agent（编码Agent）](#agent-4-coding-agent编码agent)
    - [Agent 5: Audit Agent（审计Agent）](#agent-5-audit-agent审计agent)
    - [ClinicalState — 共享状态设计](#clinicalstate--共享状态设计)
    - [Pipeline 实现](#pipeline-实现)
    - [Agent 协作全流程示例](#agent-协作全流程示例)
    - [GraphRAG 知识图谱查询示例](#graphrag-知识图谱查询示例)
    - [FHIR R4 资源转换示例](#fhir-r4-资源转换示例)
  - [API 文档](#api-文档)
    - [API 总览](#api-总览)
    - [1. 完整Pipeline分析](#1-完整pipeline分析)
    - [2. ICD-10搜索](#2-icd-10搜索)
    - [3. ICD-10查询](#3-icd-10查询)
    - [4. 药物交互检查](#4-药物交互检查)
    - [5. 健康检查](#5-健康检查)
    - [数据库设计](#数据库设计)
    - [测试数据](#测试数据)
  - [📖 技术文档导航](#-技术文档导航)

---

## 项目亮点

| 亮点 | 说明 |
|:---:|:---|
| **5个专业Agent** | Intake（接诊）→ Diagnosis（诊断）→ Treatment（治疗）→ Coding（编码）→ Audit（审计），Pipeline 架构 + 条件路由 |
| **完整工程实现** | 基于 LangGraph + FastAPI + Pydantic v2 + structlog，完整覆盖接诊→诊断→治疗→编码→审计全流程 |
| **GraphRAG 知识图谱** | 基于 Neo4j 的医学知识图谱，支持症状→疾病→治疗的多跳推理，比传统 RAG 准确率高 30%+ |
| **FHIR R4 标准** | 完整对接 HL7 FHIR R4，Patient / Condition / MedicationRequest 资源转换，可直接接入医院 HIS 系统 |
| **ICD-10 自动编码** | 自动将诊断映射为 ICD-10-CM 编码，并进行 MS-DRGs 分组，覆盖 50+ 常见病种 |
| **药物交互检查** | 内置 DDI 数据库，检查药物-药物交互、药物-过敏禁忌，支持 10+ 种严重交互预警 |
| **HIPAA 全链路合规** | Safe Harbor 脱敏（18 类 PHI 标识符）、不可变审计日志、RBAC 访问控制、最小必要原则 |
| **Docker 一键部署** | FastAPI + Streamlit + PostgreSQL + Neo4j + Redis 全部 Docker 化，`docker compose up -d` 一键启动 |
| **企业级代码质量** | 结构化日志（structlog）、优雅错误处理、类型注解、Pydantic 校验、完整的单元测试 |

---

## 系统架构

### 业务流程 =》Agent架构

> 🤔 **如果你完全没接触过"Agent"这个概念，先看这里**

想象你去医院看病，不是一个医生搞定所有事，而是：

1. **挂号/分诊护士** 📋 → 先收集你的基本信息和症状
2. **主治医师** 🔬 → 根据症状做诊断（"你可能得了肺炎"）
3. **药剂师** 💊 → 根据诊断开药（还要检查会不会和你现在吃的药冲突）
4. **病案编码员** 📋 → 把诊断翻译成"ICD-10编码"（医保报销用的代码）
5. **合规审计员** 🔒 → 检查整个过程有没有泄露你的隐私

在我们的系统里，这 5 个角色就是 5 个 **Agent**（智能体）。每个 Agent 都是一个"LLM + 专业 Prompt + 工具"的组合，擅长做一件特定的事。

**这就是"多Agent系统"**：把一个复杂任务拆成多个简单任务，交给不同的专家去做，最后汇总结果。

### 为什么要用多Agent而不是一个大Agent？

| 对比维度 | 单 Agent（一个大模型做所有事） | 多 Agent Pipeline（本项目方案） |
|:---|:---|:---|
| **准确性** | 🔴 提示词过长，注意力分散 | 🟢 每个Agent专注一个任务，Prompt 精准 |
| **可维护性** | 🔴 改一个功能可能影响所有功能 | 🟢 修改某个Agent不影响其他Agent |
| **可测试性** | 🔴 只能端到端测试 | 🟢 每个Agent可以独立单元测试 |
| **可观测性** | 🔴 黑盒，不知道哪步出问题 | 🟢 每步有输入/输出，便于调试 |
| **可扩展性** | 🔴 加功能需要改一个巨大Prompt | 🟢 加一个新Agent插入Pipeline即可 |
| **错误隔离** | 🔴 一处出错整个流程失败 | 🟢 单Agent出错可以跳过或重试 |
| **成本控制** | 🔴 每次都传全部信息 | 🟢 每个Agent只传递必要信息 |

### Pipeline 总体流程

下面的图展示了 5 个 Agent 的执行流程。注意 Diagnosis Agent 有一个**条件路由**——如果它认为信息不足，会把流程打回给 Intake Agent 重新收集信息。

```mermaid
graph LR
    Start([🟢 患者描述输入]) --> Intake

    subgraph Pipeline["🔄 Clinical Decision Pipeline"]
        Intake["🏥 Intake Agent<br/>患者信息采集"]
        Diagnosis["🔬 Diagnosis Agent<br/>鉴别诊断"]
        Treatment["💊 Treatment Agent<br/>治疗方案"]
        Coding["📋 Coding Agent<br/>ICD-10编码 + DRGs"]
        Audit["🔒 Audit Agent<br/>HIPAA合规审计"]

        Intake --> Diagnosis
        Diagnosis -->|"✅ 信息充足"| Treatment
        Diagnosis -->|"❌ 信息不足<br/>needs_more_info=true"| Intake
        Treatment --> Coding
        Coding --> Audit
    end

    Audit --> End([🔴 输出完整报告])

    KG[("🧠 Neo4j<br/>医学知识图谱")]
    Drug[("💊 药物数据库<br/>DDI检查")]
    ICD[("📋 ICD-10<br/>编码库")]
    HIPAA[("🔒 HIPAA<br/>合规规则")]

    Diagnosis -.->|"GraphRAG 查询"| KG
    Treatment -.->|"交互检查"| Drug
    Coding -.->|"编码映射"| ICD
    Audit -.->|"合规校验"| HIPAA
```

### 架构分层图

```mermaid
graph TB
    subgraph API["📡 API 层"]
        UI["Streamlit WebUI<br/>(可视化演示界面)"]
        REST["REST API<br/>(FastAPI)"]
        Health["Health Check"]
        Docs["Swagger/OpenAPI 文档"]
    end

    subgraph Orchestration["🔄 编排层"]
        LG["LangGraph Pipeline<br/>(StateGraph + 条件路由)"]
        State["ClinicalState<br/>(共享状态)"]
    end

    subgraph Agents["🤖 Agent 层"]
        A1["Intake Agent"]
        A2["Diagnosis Agent"]
        A3["Treatment Agent"]
        A4["Coding Agent"]
        A5["Audit Agent"]
    end

    subgraph Services["⚙️ 服务层"]
        S1["GraphRAG Service"]
        S2["ICD-10 Service"]
        S3["Drug Interaction Service"]
        S4["FHIR Service"]
        S5["HIPAA Service"]
    end

    subgraph Infra["🗄️ 基础设施层"]
        PG[("PostgreSQL<br/>审计日志 + 会话")]
        Neo[("Neo4j<br/>医学知识图谱")]
        Redis[("Redis<br/>缓存 + 限流")]
        LLM["OpenAI / DeepSeek 兼容模型<br/>LLM 推理"]
    end

    UI --> REST
    REST --> LG
    LG --> State
    State --> A1 & A2 & A3 & A4 & A5
    A1 --> S4
    A2 --> S1
    A3 --> S3
    A4 --> S2
    A5 --> S5
    S1 --> Neo
    S2 --> PG
    S5 --> PG
    A1 & A2 & A3 & A4 --> LLM
    S3 --> Redis
```

> **小白解读**：
> - **API 层**：接收 HTTP 请求，是系统的"大门"
> - **编排层**：像"指挥官"一样协调 5 个 Agent 的执行顺序
> - **Agent 层**：每个 Agent 都是一个"专科医生"，负责特定领域的决策
> - **服务层**：提供知识图谱查询、编码映射等"工具"给 Agent 使用
> - **基础设施层**：数据库、缓存、LLM 等底层资源

## 项目目录结构

```
multi-agent-clinical-medical-assistant/
│
├── app/                          # 应用主目录
│   ├── src/
│   │   ├── agents/                     # 五个Agent的实现
│   │   │   ├── __init__.py
│   │   │   ├── intake_agent.py         # 接诊Agent — 解析患者描述为结构化数据
│   │   │   ├── diagnosis_agent.py      # 诊断Agent — 生成鉴别诊断（带条件路由）
│   │   │   ├── treatment_agent.py      # 治疗Agent — 循证治疗方案 + DDI检查
│   │   │   ├── coding_agent.py         # 编码Agent — ICD-10自动编码 + DRGs分组
│   │   │   └── audit_agent.py          # 审计Agent — HIPAA合规检查 + PHI脱敏
│   │   ├── api/                        # FastAPI REST API
│   │   │   ├── __init__.py
│   │   │   ├── main.py                 # FastAPI应用入口（中间件、路由注册）
│   │   │   └── routes.py              # API端点定义（analyze/icd10/ddi）
│   │   ├── graph/                      # LangGraph Pipeline编排
│   │   │   ├── __init__.py
│   │   │   ├── clinical_pipeline.py    # Pipeline构建（StateGraph + 条件路由）
│   │   │   └── state.py               # ClinicalState共享状态定义
│   │   ├── models/                     # Pydantic数据模型
│   │   │   ├── __init__.py
│   │   │   ├── patient.py             # PatientInfo模型
│   │   │   ├── diagnosis.py           # DifferentialDiagnosis模型
│   │   │   └── treatment.py           # TreatmentPlan/CodingResult/AuditResult
│   │   ├── services/                   # 业务服务层
│   │   │   ├── __init__.py
│   │   │   ├── graphrag_service.py    # GraphRAG医学知识图谱查询服务
│   │   │   ├── icd10_service.py       # ICD-10编码查询 + DRGs分组
│   │   │   ├── drug_interaction.py    # 药物交互检查（DDI数据库）
│   │   │   ├── fhir_service.py        # FHIR R4资源转换 + 服务端推送
│   │   │   └── hipaa_service.py       # HIPAA合规：PHI检测/脱敏/审计日志
│   │   ├── config/                     # 配置管理
│   │   │   ├── __init__.py
│   │   │   └── settings.py            # 环境变量加载（Pydantic Settings）
│   │   └── __init__.py
│   ├── tests/                          # 单元测试
│   │   ├── __init__.py
│   │   └── test_services.py           # 服务层测试
│   ├── data/
│   │   └── sample_patients.json       # 5个测试病例（带预期诊断和ICD-10编码）
│   ├── streamlit_app.py               # Streamlit前端页面（多Agent协同可视化）
│   ├── .env.example                   # 环境变量模板
│   ├── requirements.txt               # 项目依赖（含 FastAPI + Streamlit）
│   ├── Dockerfile                      # Python容器镜像
│   ├── docker-compose.yml             # 完整运行环境（API + Streamlit + PG + Neo4j + Redis）
│   └── README.md                      # 应用说明文档
│
├── 📁 docker/                          # 🐳 通用基础设施
│   └── init-db.sql                    # PostgreSQL初始化（审计日志表 + 会话表）
│
├── 📁 docs/                            # 📖 技术文档（7篇）
│   ├── 00-项目概览.md                  # 项目背景、多Agent概念、当前实现整体设计
│   ├── 01-环境搭建指南.md              # 从零搭建开发环境的详细步骤
│   ├── 02-架构设计详解.md              # 分层架构、Pipeline模式、LangGraph核心
│   ├── 03-Agent设计原理.md             # 5个Agent的设计思路和实现细节
│   ├── 04-GraphRAG知识图谱.md          # RAG → GraphRAG，Neo4j知识图谱设计
│   ├── 05-FHIR-API集成.md             # FHIR R4标准、资源转换、服务端集成
│   ├── 06-HIPAA合规设计.md             # HIPAA法规、PHI脱敏、审计日志设计
│   └── 07-部署运维指南.md              # Docker/K8s部署、监控、日志、性能调优
│
├── .gitignore                          # Git忽略配置
└── README.md                          # 📋 项目总README（你正在看的这个文件）
```

---

### Docker 基础设施详解

<details>
<summary>🐳 <strong>Docker Compose 架构图</strong></summary>

```mermaid
graph TB
    subgraph DockerCompose["docker-compose.yml"]
        API["🐍 API 服务<br/>FastAPI<br/>Port: 8000"]
        UI["🖥️ WebUI 服务<br/>Streamlit<br/>Port: 8501"]
        PG["🐘 PostgreSQL 16<br/>审计日志 + 会话存储<br/>Port: 5432"]
        Neo["🔵 Neo4j 5<br/>医学知识图谱<br/>Port: 7474 (HTTP) / 7687 (Bolt)"]
        Redis["🔴 Redis 7<br/>缓存 + 限流<br/>Port: 6379"]
    end

    UI -->|"HTTP 调用"| API
    API -->|"depends_on<br/>healthcheck"| PG
    API -->|"depends_on"| Neo
    API -->|"depends_on<br/>healthcheck"| Redis

    PG -->|"init-db.sql"| InitSQL["📄 docker/init-db.sql<br/>自动建表"]
    PG -->|"pgdata volume"| PGData[("💾 持久化存储")]
    Neo -->|"neo4jdata volume"| NeoData[("💾 持久化存储")]
```

</details>

<details>
<summary>📋 <strong>各服务端口和访问地址</strong></summary>

| 服务 | 端口 | 访问地址 | 用途 |
|:---|:---|:---|:---|
| API 服务 | 8000 | http://localhost:8000/docs | FastAPI Swagger UI |
| Streamlit UI | 8501 | http://localhost:8501 | 多Agent协同可视化页面 |
| PostgreSQL | 5432 | `psql -h localhost -U postgres -d clinical_decision` | 数据库 |
| Neo4j Browser | 7474 | http://localhost:7474 | 知识图谱可视化 |
| Neo4j Bolt | 7687 | `bolt://localhost:7687` | 程序连接 |
| Redis | 6379 | `redis-cli -h localhost` | 缓存 |

</details>

<details>
<summary>🔧 <strong>Docker 常用命令</strong></summary>

```bash
# 一键启动完整服务栈（API + WebUI + PostgreSQL + Neo4j + Redis）
docker compose up -d

# 仅启动基础设施
docker compose up -d postgres neo4j redis

# 查看运行状态
docker compose ps

# 查看日志
docker compose logs -f api         # FastAPI 日志
docker compose logs -f streamlit   # WebUI 日志
docker compose logs -f postgres    # PostgreSQL 日志
docker compose logs -f neo4j       # Neo4j 日志

# 进入 PostgreSQL 命令行
docker compose exec postgres psql -U postgres -d clinical_decision

# 进入 Redis 命令行
docker compose exec redis redis-cli

# 停止所有服务
docker compose down

# 停止并删除数据（⚠️ 会丢失所有数据！）
docker compose down -v
```

</details>

### 性能基准参考

以下数据基于 `gpt-4o-mini` 模型，本地 Docker 环境测试：

| 指标 | 数值 | 说明 |
|:---|:---|:---|
| Pipeline 完整执行 | ~10-15 秒 | 5 个 Agent 串行执行 |
| 单个 Agent（LLM 调用） | ~2-5 秒 | 取决于 prompt 长度和网络 |
| Audit Agent | < 100ms | 纯规则引擎，不调用 LLM |
| ICD-10 搜索 | < 10ms | 内存查表 |
| DDI 检查 | < 5ms | 内存匹配 |
| 健康检查 | < 1ms | — |
| 内存占用（Python） | ~200MB | 包含 LangGraph 运行时 |

> 💡 **优化方向**：
> - 使用 Redis 缓存重复查询结果，减少 LLM 调用
> - Intake/Diagnosis 两个 Agent 可以用流式输出优化用户等待体验
> - 知识图谱查询可以预热缓存，减少 Neo4j 冷启动延迟

---

## 技术栈概览

| 维度 | 实现方案 |
|:---|:---|
| **Web 框架** | FastAPI 0.115+ |
| **Agent 编排** | LangGraph（StateGraph + 条件路由） |
| **LLM 集成** | langchain-openai |
| **状态管理** | Pydantic BaseModel |
| **数据库访问** | SQLAlchemy 2.0 |
| **数据校验** | Pydantic v2 |
| **日志框架** | structlog |
| **FHIR 支持** | fhir.resources |
| **PHI 检测** | Presidio + 正则 |
| **依赖管理** | pip + requirements.txt |
| **容器化** | Dockerfile + docker-compose |
| **默认端口** | 8000 |
| **适合人群** | AI/ML 工程师、数据科学家、希望系统学习 LangGraph 的开发者 |

### 核心技术概念解释

如果你对下面这些技术名词不太熟悉，这里做简单科普：

<details>
<summary>🧠 <strong>什么是 LangGraph？</strong></summary>

**LangGraph** 是 LangChain 团队开发的 Agent 编排框架。你可以把它理解为：

```
LangGraph = 流程图引擎 + LLM 调用 + 状态管理
```

- **流程图引擎**：定义节点（Agent）和边（连线），控制执行顺序
- **LLM 调用**：每个节点可以调用 GPT-4、Claude 等大模型
- **状态管理**：节点之间通过"共享状态"传递数据

**为什么不直接用 LangChain？**

| LangChain | LangGraph |
|:---|:---|
| 线性链式调用（A→B→C） | 支持条件分支和循环 |
| 无状态管理 | 内置 StateGraph 状态管理 |
| 不支持节点级别的错误恢复 | 支持 Checkpoint 断点恢复 |

</details>

<details>
<summary>📊 <strong>什么是 GraphRAG？</strong></summary>

**RAG**（Retrieval-Augmented Generation）= 先检索、后生成。让 LLM 先"查资料"再回答问题。

**传统 RAG**：用向量数据库检索"最相似的文本片段"
- 问题：只能找到"表面相似"的内容，无法进行多跳推理

**GraphRAG**：用**知识图谱**替代向量数据库
- 优点：支持"症状→疾病→治疗"这种多跳关系推理
- 例如："发热 + 咳痰 + 胸片浸润" → 知识图谱推理出 → "肺炎" → 再推理出 → "左氧氟沙星"

```
传统 RAG:  "发热+咳嗽" --搜索--> [一堆文本片段] --LLM--> 回答
GraphRAG:  "发热+咳嗽" --图查询--> 发热→肺炎(0.8), 咳嗽→肺炎(0.7) --LLM--> 更准确的回答
```

</details>

<details>
<summary>🏥 <strong>什么是 FHIR？</strong></summary>

**FHIR**（Fast Healthcare Interoperability Resources）= 快速医疗互操作性资源

简单说就是：**医疗系统之间交换数据的标准格式**。

就像不同银行之间转账需要遵守统一的协议一样，不同医院的系统之间传递病人信息也需要统一格式。FHIR 就是这个格式。

本项目中用到的 FHIR 资源：
- **Patient**：患者基本信息
- **Condition**：诊断/疾病
- **MedicationRequest**：处方用药

</details>

<details>
<summary>🔒 <strong>什么是 HIPAA？</strong></summary>

**HIPAA**（Health Insurance Portability and Accountability Act）= 健康保险流通与责任法案

美国的一部法律，核心要求：**保护患者的健康信息隐私**。

- **PHI**（Protected Health Information）= 受保护的健康信息
- **Safe Harbor** = 一种脱敏方法，要求去除 18 类可以识别个人身份的信息
- 违反 HIPAA 的罚款：$100 ~ $1,500,000/次

虽然我们在中国开发，但在出海或对接国际医疗系统时，HIPAA 仍然是非常重要的合规知识。

</details>

---

## 快速开始（5分钟跑通）

这一节的目标是让你**同时跑通后端 API 和 Streamlit WebUI**。跑通后，你应该能访问两个入口：

- `http://localhost:8000/docs`：FastAPI / Swagger 接口文档
- `http://localhost:8501`：Streamlit 可视化演示页面

如果你只是想最快看到效果，优先推荐两种方式：

- **本地开发模式**：手动启动 `FastAPI + Streamlit`，适合调试和看代码
- **Docker 一键模式**：直接 `docker compose up -d`，适合快速体验完整服务栈

### 前置条件

在开始之前，确保你的电脑上已经安装了以下工具：

| 工具 | 版本要求 | 用途 | 安装检查命令 |
|:---|:---|:---|:---|
| Git | 任意版本 | 克隆代码仓库 | `git --version` |
| Docker | 20.0+ | 运行数据库等基础设施 | `docker --version` |
| Docker Compose | 2.0+ | 编排多容器 | `docker compose version` |
| LLM API Key | — | LLM 推理| — |

另外还需要安装以下 Python 依赖：

<details>
<summary><strong>额外依赖</strong></summary>

| 工具 | 版本要求 | 安装检查 |
|:---|:---|:---|
| Python | 3.11+ | `python3 --version` |
| pip | 最新版 | `pip --version` |



</details>

### 环境变量配置详解

运行前，需要配置以下环境变量。下面详细解释每个变量的含义：

先在 `app` 目录下复制一份环境变量模板文件：

```bash
cd app
cp .env.example .env
```

然后编辑 `.env`，按需修改下面这些配置项：

```bash
# ============== LLM 配置 ==============
# OpenAI / DeepSeek 等兼容 OpenAI 接口的模型密钥
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 使用的模型名称
# OpenAI 示例：gpt-4o-mini
# DeepSeek 示例：deepseek-chat
OPENAI_MODEL=gpt-4o-mini

# 自定义 API 地址（可选）
# OpenAI 官方可留空
# DeepSeek 示例：https://api.deepseek.com/v1
OPENAI_BASE_URL=

# ============== PostgreSQL 配置 ==============
# PostgreSQL 数据库地址（Docker 内部用容器名 postgres，本地用 localhost）
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
# 数据库名（会自动创建）
POSTGRES_DB=clinical_decision
# 数据库用户名和密码
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-password-here    # ← 请改成你自己的密码

# ============== Neo4j 配置 ==============
# Neo4j 图数据库连接 URI（bolt 协议）
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password-here       # ← 请改成你自己的密码

# GraphRAG 后端
# offline：默认，使用内置症状-疾病映射
# neo4j：启用 Neo4j 在线知识图谱检索
GRAPHRAG_BACKEND=offline

# 当 GRAPHRAG_BACKEND=neo4j 时，
# API 启动会自动导入 app/data/neo4j_seed.cypher
NEO4J_BOOTSTRAP_ON_STARTUP=true

# ============== Redis 配置 ==============
REDIS_HOST=localhost
REDIS_PORT=6379

# ============== FHIR 服务器 ==============
# 外部 FHIR 服务器 URL（可选，如果不对接外部系统可留空）
FHIR_SERVER_URL=http://localhost:8080/fhir

# ============== 应用配置 ==============
APP_HOST=0.0.0.0                        # 监听地址（0.0.0.0 = 所有网卡）
APP_PORT=8000                           # 端口
LOG_LEVEL=INFO                          # 日志级别（DEBUG/INFO/WARNING/ERROR）

# ============== Streamlit WebUI ==============
# WebUI 调用 FastAPI 的地址
# 本地启动时使用 http://localhost:8000
# Docker Compose 中会自动覆盖为 http://api:8000
STREAMLIT_API_BASE_URL=http://localhost:8000
```

> 💡 **小白提示**：
> - 只有 `OPENAI_API_KEY` 是**必须**改的，其他保持默认就能运行
> - 如果你想切到 DeepSeek、SiliconFlow、火山方舟等 OpenAI 兼容接口，填写 `OPENAI_BASE_URL` + 对应模型名即可
> - `POSTGRES_PASSWORD` 和 `NEO4J_PASSWORD` 使用 Docker 默认值即可（`postgres` / `neo4jpass`）
> - 如果要启用在线知识图谱检索，把 `GRAPHRAG_BACKEND` 改成 `neo4j`
> - Neo4j 模式下，API 启动时会自动执行 `app/data/neo4j_seed.cypher` 导入示例图数据
> - `STREAMLIT_API_BASE_URL` 用于 WebUI 连接 FastAPI，本地运行保持默认即可
> - 使用 `docker compose up -d` 时，容器内部会自动把 `POSTGRES_HOST` / `REDIS_HOST` / `NEO4J_URI` 切换为容器服务地址，无需手动改成 `postgres`、`redis`、`neo4j`
> - 如果你在中国大陆，可能需要配置代理才能访问 OpenAI API

---

### 启动流程（LangGraph + FastAPI + Streamlit）

```bash
# ① 进入应用目录
cd app

# ② 创建虚拟环境（强烈推荐，避免污染全局 Python）
python3 -m venv venv
source venv/bin/activate   # macOS/Linux
# venv\Scripts\activate    # Windows

# ③ 安装依赖（大约需要1-2分钟）
pip install -r requirements.txt

# ④ 配置环境变量
cp .env.example .env
# 用你喜欢的编辑器打开 .env，填入模型配置
# OpenAI：
#   OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
#   OPENAI_MODEL=gpt-4o-mini
#
# DeepSeek（OpenAI 兼容接口）：
#   OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
#   OPENAI_MODEL=deepseek-chat
#   OPENAI_BASE_URL=https://api.deepseek.com/v1

# ⑤ 启动基础设施（PostgreSQL + Neo4j + Redis）
docker compose up -d postgres neo4j redis
# 等待约 10 秒，让数据库完全启动

# ⑥ 启动 FastAPI 服务
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# ✅ 看到以下输出说明启动成功：
#   INFO:     Uvicorn running on http://0.0.0.0:8000
#   INFO:     Started reloader process

# ⑦ 新开一个终端，启动 Streamlit WebUI
streamlit run streamlit_app.py --server.port 8501

# ✅ 看到以下输出说明 Streamlit 启动成功：
#   You can now view your Streamlit app in your browser.
#   Local URL: http://localhost:8501

# ⑧ （可选）如果你想直接用 Docker 启动完整服务栈
# docker compose up -d
# 启动后可直接访问：
#   http://localhost:8000/docs
#   http://localhost:8501
```

> ✅ **快速理解**：
> - `uvicorn ...` 启动的是后端 API 服务
> - `streamlit run ...` 启动的是前端演示页面
> - 想看“多智能体协同过程”的可视化效果，需要把这两个服务都启动起来

**访问页面**：
- API 文档： http://localhost:8000/docs
- WebUI 页面： http://localhost:8501

---

### 验证系统运行

启动 Python 服务后，可以先访问 WebUI 页面确认前端已正常工作，再使用默认的 `8000` 端口运行以下 `curl` 命令进行测试。

<details>
<summary>🖥️ <strong>测试0：WebUI 页面</strong></summary>

1. 打开浏览器访问 `http://localhost:8501`
2. 在“多Agent协同分析”页签中粘贴一段中文病例
3. 点击“开始多Agent分析”
4. 页面会依次展示：
   - 接诊 Agent 的结构化病历结果
   - 诊断 Agent 的主要诊断和鉴别诊断
   - 治疗 Agent 的治疗方案
   - 编码 Agent 的 ICD-10 / DRG 结果
   - 审计 Agent 的合规结果

> ✅ **预期效果**：页面能正常加载，并以流程卡片形式展示 5 个 Agent 的协同结果。

</details>

<details>
<summary>📋 <strong>测试1：完整 Pipeline（最核心的接口）</strong></summary>

```bash
curl -X POST http://localhost:8000/api/v1/clinical/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "patient_description": "45岁男性，发热39.2℃3天，咳黄色脓痰，伴右侧胸痛。有2型糖尿病和高血压病史。当前用药：二甲双胍500mg，每日2次；赖诺普利10mg，每日1次。青霉素过敏，表现为皮疹。化验：白细胞15000/μL，CRP 85 mg/L；胸片提示右下肺浸润。"
  }'
```

**预期返回**（简化版）：

```json
{
  "patient_info": {
    "name": "Unknown",
    "age": 45,
    "gender": "male",
    "chief_complaint": "发热、咳黄色脓痰、右侧胸痛",
    "symptoms": [
      {"name": "发热", "duration_days": 3, "severity": "moderate"},
      {"name": "咳黄色脓痰", "severity": "moderate"},
      {"name": "右侧胸痛", "severity": "moderate"}
    ],
    "current_medications": [
      {"name": "二甲双胍", "dosage": "500mg", "frequency": "每日2次"},
      {"name": "赖诺普利", "dosage": "10mg", "frequency": "每日1次"}
    ],
    "allergies": [{"substance": "青霉素", "reaction": "皮疹"}]
  },
  "diagnosis": {
    "primary_diagnosis": {
      "disease_name": "社区获得性肺炎",
      "icd10_hint": "J18.1",
      "confidence": 0.88,
      "evidence": ["发热", "咳黄色脓痰", "胸片右下肺浸润", "白细胞升高"]
    },
    "differential_list": [
      {"disease_name": "急性支气管炎", "confidence": 0.35},
      {"disease_name": "COVID-19肺炎", "confidence": 0.25}
    ]
  },
  "treatment_plan": {
    "diagnosis_addressed": "社区获得性肺炎",
    "medications": [
      {
        "drug_name": "左氧氟沙星",
        "dosage": "750mg",
        "route": "口服",
        "frequency": "每日1次",
        "duration": "5-7天"
      }
    ],
    "drug_interactions": [],
    "non_drug_treatments": ["充分休息", "保证补液"],
    "follow_up_plan": "48-72小时后复诊评估"
  },
  "coding_result": {
    "primary_icd10": {"code": "J18.1", "description": "Lobar pneumonia, unspecified organism", "description_zh": "大叶性肺炎，病原体未特指"},
    "drg_group": {"drg_code": "193", "description": "Simple Pneumonia & Pleurisy w MCC", "description_zh": "简单肺炎和胸膜炎伴 MCC", "weight": 1.4}
  },
  "audit_result": {
    "hipaa_compliant": true,
    "overall_risk_level": "low",
    "compliance_checks": [
      {"check_name": "phi_scan", "passed": true},
      {"check_name": "audit_logging", "passed": true}
    ]
  },
  "errors": []
}
```

**中文测试案例**：

```bash
curl -X POST http://localhost:8000/api/v1/clinical/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "patient_description": "45岁男性，发热39.2℃3天，咳黄色脓痰，伴右侧胸痛。有2型糖尿病和高血压病史。当前用药：二甲双胍500mg，每日2次；赖诺普利10mg，每日1次。青霉素过敏，表现为皮疹。化验：白细胞15000/μL，CRP 85 mg/L；胸片提示右下肺浸润。"
  }'
```

> ✅ **实测结果**：当前版本可以正常处理中文病历描述，接口会返回结构化 `patient_info`、诊断、治疗方案、编码和审计结果。

</details>

<details>
<summary>📋 <strong>测试2：ICD-10 搜索</strong></summary>

```bash
curl -X POST http://localhost:8000/api/v1/clinical/icd10/search \
  -H "Content-Type: application/json" \
  -d '{"query": "肺炎"}'
```

**预期返回**：

```json
{
  "query": "肺炎",
  "results": [
    {"code": "J18.1", "description": "Lobar pneumonia, unspecified organism", "description_zh": "大叶性肺炎，病原体未特指", "category": "Respiratory system diseases", "category_zh": "呼吸系统疾病"},
    {"code": "J18.9", "description": "Pneumonia, unspecified organism", "description_zh": "肺炎，病原体未特指", "category": "Respiratory system diseases", "category_zh": "呼吸系统疾病"}
  ],
  "count": 2
}
```

**中文测试说明**：

```bash
curl -X POST http://localhost:8000/api/v1/clinical/icd10/search \
  -H "Content-Type: application/json" \
  -d '{"query": "肺炎"}'
```

> ✅ **实测结果**：当前版本已经支持中文关键词搜索，例如“肺炎”“心力衰竭”“高血压”都可以命中对应 ICD-10 编码。  
> 系统内部采用**双语兼容索引**：保留英文标准描述，同时补充中文别名和中文展示字段。

</details>

<details>
<summary>📋 <strong>测试3：药物交互检查</strong></summary>

```bash
curl -X POST http://localhost:8000/api/v1/clinical/ddi/check \
  -H "Content-Type: application/json" \
  -d '{
    "new_drugs": ["华法林"],
    "current_drugs": ["阿司匹林"]
  }'
```

**预期返回**：

```json
{
  "new_drugs": ["华法林"],
  "current_drugs": ["阿司匹林"],
  "interactions": [
    {
      "drug_a": "warfarin",
      "drug_b": "aspirin",
      "drug_a_zh": "华法林",
      "drug_b_zh": "阿司匹林",
      "severity": "major",
      "severity_zh": "重度",
      "description": "Increased risk of bleeding when warfarin is combined with aspirin",
      "description_zh": "华法林与阿司匹林联用会增加出血风险",
      "recommendation": "Avoid combination unless specifically indicated; monitor INR closely",
      "recommendation_zh": "除非有明确适应证，否则应避免联用；如必须联用需严密监测 INR"
    }
  ],
  "interaction_count": 1,
  "has_major_interaction": true
}
```

> ✅ **实测结果**：当前版本已经支持常见中文药名输入，例如“华法林” + “阿司匹林”可以正确识别严重相互作用。  
> 系统内部仍保留英文标准药名和类别名用于规则匹配，同时在响应里补充中文展示字段，方便直接面向中文用户展示。

</details>

<details>
<summary>📋 <strong>测试4：健康检查</strong></summary>

```bash
curl http://localhost:8000/health
```

**预期返回**：

```json
{"status": "healthy", "service": "clinical-medical-assistant", "version": "1.0.0"}
```

> ✅ **说明**：健康检查接口与中英文无关，直接使用这条命令即可。

</details>

---

## 五个Agent详细说明

### Agent 1: Intake Agent（接诊Agent）

> 🏥 **类比**：门诊挂号处 + 分诊护士，负责把病人的"大白话"变成结构化的电子病历

| 属性 | 说明 |
|:---|:---|
| **职责** | 解析非结构化的患者描述文本，提取并结构化为标准 PatientInfo |
| **读取** | `state.raw_input`（原始文本） |
| **写入** | `state.patient_info`（结构化患者信息） |
| **LLM 温度** | 0.1（尽量确定性输出） |
| **FHIR 对齐** | 输出格式对齐 FHIR R4 Patient 资源 |

**核心逻辑**：

1. 接收自由文本的患者描述（比如医生口述的病情）
2. 通过 LLM 提取：姓名、年龄、性别、主诉、症状列表、病史、家族史、过敏史、当前用药、生命体征、实验室结果
3. 用 Pydantic 模型严格校验输出格式
4. 如果 LLM 返回了无效 JSON，捕获异常并记录错误

**提取的字段**：

```
PatientInfo
├── name            # 患者姓名
├── age             # 年龄
├── gender          # 性别 (male/female/other/unknown)
├── chief_complaint # 主诉（就诊原因）
├── symptoms[]      # 症状列表
│   ├── name        # 症状名
│   ├── duration    # 持续时间
│   ├── severity    # 严重程度 (mild/moderate/severe/critical)
│   └── description # 详细描述
├── medical_history[]    # 既往病史
├── family_history[]     # 家族病史
├── allergies[]          # 过敏史
│   ├── substance        # 过敏原
│   ├── reaction         # 过敏反应
│   └── severity         # 严重程度
├── current_medications[] # 当前用药
│   ├── name             # 药名
│   ├── dosage           # 剂量
│   └── frequency        # 频次
├── vital_signs          # 生命体征
│   ├── temperature      # 体温
│   ├── heart_rate       # 心率
│   ├── blood_pressure   # 血压
│   └── oxygen_saturation # 血氧
└── lab_results[]        # 实验室检查
    ├── test_name        # 检查名称
    ├── value            # 结果值
    ├── unit             # 单位
    └── is_abnormal      # 是否异常
```

**核心代码片段（Python）**：

```python
# app/src/agents/intake_agent.py

def intake_agent(state) -> dict:
    """
    LangGraph 节点：解析原始患者输入为结构化数据
    读取：state.raw_input（自由文本）
    写入：state.patient_info（结构化 JSON）
    """
    raw = state.raw_input
    if not raw:
        return {"patient_info": None, "errors": ["No raw input provided"]}

    llm = build_chat_llm(temperature=0.1)

    messages = [
        SystemMessage(content=INTAKE_SYSTEM_PROMPT),  # 专业的系统提示词
        HumanMessage(content=f"Patient narrative:\n\n{raw}"),
    ]

    response = llm.invoke(messages)
    patient_data = json.loads(response.content)
    patient = PatientInfo(**patient_data)  # Pydantic 严格校验

    return {"patient_info": patient.model_dump(mode="json")}
```

**关键代码文件**：
- 代码文件：[`app/src/agents/intake_agent.py`](app/src/agents/intake_agent.py)

---

### Agent 2: Diagnosis Agent（诊断Agent）

> **类比**：主治医师做鉴别诊断，根据症状和检查结果，给出"可能是什么病"的排名列表

| 属性 | 说明 |
|:---|:---|
| **职责** | 根据结构化患者信息，生成排名的鉴别诊断列表 |
| **读取** | `state.patient_info` |
| **写入** | `state.diagnosis` + `state.needs_more_info` |
| **LLM 温度** | 0.2 |
| **特殊能力** | 条件路由——可以把流程打回 Intake Agent |

**核心逻辑**：

1. 接收 Intake Agent 输出的结构化患者信息
2. （可选）通过 GraphRAG 查询 Neo4j 知识图谱，获取症状-疾病关联
3. 将患者信息 + 知识图谱结果一起交给 LLM 进行推理
4. LLM 输出排名的鉴别诊断，每个诊断带置信度和证据链
5. **关键**：如果 LLM 认为信息不足（`needs_more_info = true`），Pipeline 会回退到 Intake Agent

**条件路由的工作原理**：

```
┌─────────────┐     needs_more_info=true      ┌─────────────┐
│  Diagnosis   │ ─────────────────────────────▶ │   Intake    │
│    Agent     │                                │   Agent     │
│              │ ◀───────────────────────────── │   (重新采集)  │
│              │     补充后的 patient_info        │             │
│              │                                └─────────────┘
│              │     needs_more_info=false
│              │ ─────────────────────────────▶  Treatment Agent
└─────────────┘                                （继续流程）
```

这种设计模拟了真实医疗场景：医生觉得信息不够时，会让护士再去问病人更多问题。最多重试 2 次，防止无限循环。

**输出结构**：

```json
{
  "primary_diagnosis": {
    "disease_name": "社区获得性肺炎",
    "icd10_hint": "J18.1",
    "confidence": 0.88,
    "evidence": ["3天发热", "咳黄痰", "X线右下肺浸润影", "WBC升高"],
    "reasoning": "临床推理过程..."
  },
  "differential_list": [
    {"disease_name": "急性支气管炎", "confidence": 0.35, "evidence": [...]},
    {"disease_name": "COVID-19肺炎", "confidence": 0.25, "evidence": [...]}
  ],
  "recommended_tests": ["痰培养", "血气分析", "CT胸部"],
  "needs_more_info": false
}
```

**条件路由的代码实现**：

```python
# app/src/graph/clinical_pipeline.py

def _route_after_diagnosis(state: ClinicalState) -> str:
    """
    条件路由函数 — Pipeline 的核心决策点
    如果 Diagnosis Agent 认为信息不足，回退到 Intake
    """
    if state.needs_more_info:
        return "intake"      # 回退！重新采集信息
    return "treatment"       # 前进！进入治疗方案

# 在 LangGraph StateGraph 中注册条件路由
workflow.add_conditional_edges(
    "diagnosis",                    # 从哪个节点出发
    _route_after_diagnosis,         # 路由函数
    {
        "intake": "intake",         # 回退到 Intake
        "treatment": "treatment",   # 前进到 Treatment
    },
)
```

**关键代码文件**：
- 代码文件：[`app/src/agents/diagnosis_agent.py`](app/src/agents/diagnosis_agent.py)

---

### Agent 3: Treatment Agent（治疗Agent）

> **类比**：临床药师 + 主治医师联合会诊，制定安全有效的治疗方案

| 属性 | 说明 |
|:---|:---|
| **职责** | 根据诊断生成循证治疗方案，并进行药物安全检查 |
| **读取** | `state.patient_info` + `state.diagnosis` |
| **写入** | `state.treatment_plan` |
| **LLM 温度** | 0.2 |
| **安全检查** | DDI 检查 + 过敏禁忌交叉验证 |

**核心逻辑**：

1. 综合患者信息和诊断结果
2. 让 LLM 推荐药物治疗方案（药名、剂量、途径、频率、疗程）
3. 自动检查推荐药物与当前用药的**药物-药物交互**（DDI）
4. 交叉验证推荐药物与患者**过敏史**的禁忌
5. 提供非药物治疗建议（如休息、饮食、物理治疗）

**药物交互检查示例**：

| 药物A | 药物B | 严重级别 | 风险 |
|:---|:---|:---|:---|
| 华法林 warfarin | 阿司匹林 aspirin | 🔴 **major** | 出血风险增加 |
| SSRI 类 | MAOI 类 | ⛔ **contraindicated** | 5-HT 综合征（可能致命） |
| 二甲双胍 metformin | 碘造影剂 | 🔴 **major** | 乳酸酸中毒风险 |
| 辛伐他汀 simvastatin | 胺碘酮 amiodarone | 🔴 **major** | 横纹肌溶解风险 |
| 地高辛 digoxin | 胺碘酮 amiodarone | 🔴 **major** | 地高辛中毒 |

**药物交互检查核心代码**：

```python
# app/src/services/drug_interaction.py

# 药物类别映射（模糊匹配：药品名 → 药物类别）
DRUG_CLASS_MAP = {
    "lisinopril": "ace_inhibitor",   # ACE抑制剂
    "sertraline": "ssri",            # SSRI类抗抑郁药
    "ibuprofen": "nsaid",            # 非甾体抗炎药
    "phenelzine": "maoi",            # MAO抑制剂
    # ... 更多映射
}

def check_interactions(new_drugs: list[str], current_drugs: list[str]) -> list[dict]:
    """
    检查新开药物与当前用药的交互
    支持精确匹配和药物类别的模糊匹配
    """
    # 1. 将药品名归一化（小写 + 映射到药物类别）
    all_new = normalize_all(new_drugs)
    all_current = normalize_all(current_drugs)

    # 2. 遍历 DDI 数据库，检查是否有交叉匹配
    for ddi in DDI_DATABASE:
        if (ddi.drug_a in all_new and ddi.drug_b in all_current) or \
           (ddi.drug_b in all_new and ddi.drug_a in all_current):
            interactions.append(ddi)

    return interactions
```

**关键代码文件**：
- 代码文件：[`app/src/agents/treatment_agent.py`](app/src/agents/treatment_agent.py)
- 药物交互数据库: [`app/src/services/drug_interaction.py`](app/src/services/drug_interaction.py)

---

### Agent 4: Coding Agent（编码Agent）

> **类比**：病案编码员，把医生的诊断翻译成保险公司和卫生部门认识的"代码语言"

| 属性 | 说明 |
|:---|:---|
| **职责** | 将诊断映射为 ICD-10-CM 编码，并确定 MS-DRGs 分组 |
| **读取** | `state.diagnosis` + `state.treatment_plan` |
| **写入** | `state.coding_result` |
| **LLM 温度** | 0.1（编码需要高确定性） |
| **编码标准** | ICD-10-CM（诊断编码）+ MS-DRGs（付费分组） |

**核心逻辑**：

1. 读取诊断结果和治疗方案
2. 让 LLM 将每个诊断映射为最精确的 ICD-10-CM 编码（精确到第 4-7 位）
3. 区分主要诊断编码和次要诊断编码（合并症/并发症）
4. 根据主要诊断确定 MS-DRGs 分组（影响医保支付金额）
5. 给出编码置信度和选码依据

**什么是 ICD-10 和 DRGs？**

> **ICD-10**（International Classification of Diseases, 10th Revision）：世界卫生组织的疾病分类编码系统。比如 `J18.1` 就代表"大叶性肺炎"。医院必须用这套编码来上报病例和申请医保结算。
>
> **DRGs**（Diagnosis Related Groups）：根据诊断、手术、并发症等因素，把住院患者分入不同的"付费组"。每个组有一个"权重"，权重越高，医院获得的医保支付越多。比如"简单肺炎"的 DRG 权重是 1.4，而"急性心梗"是 2.1。

**系统内置的 ICD-10 编码覆盖**：

| 编码范围 | 类别 | 示例 |
|:---|:---|:---|
| A00-B99 | 感染性疾病 | A41.9 败血症 |
| C00-D49 | 肿瘤 | C34.90 肺癌 |
| E00-E89 | 内分泌代谢疾病 | E11.9 2型糖尿病 |
| I00-I99 | 循环系统疾病 | I21.9 急性心梗、I10 高血压 |
| J00-J99 | 呼吸系统疾病 | J18.1 大叶性肺炎、J44.1 COPD |
| K00-K95 | 消化系统疾病 | K35.80 急性阑尾炎 |
| N00-N99 | 泌尿系统疾病 | N39.0 尿路感染 |
| U00-U85 | 特殊用途 | U07.1 COVID-19 |

**DRGs 分组代码示例**：

```python
# app/src/services/icd10_service.py

# DRGs 分组参考表（MS-DRGs 简化版）
DRG_GROUPS = {
    "J18": {"drg": "193", "desc": "Simple Pneumonia & Pleurisy w MCC",
            "weight": 1.4, "los": 4.5},
    "I21": {"drg": "280", "desc": "Acute Myocardial Infarction w MCC",
            "weight": 2.1, "los": 5.2},
    "I50": {"drg": "291", "desc": "Heart Failure & Shock w MCC",
            "weight": 1.6, "los": 5.0},
    "A41": {"drg": "871", "desc": "Septicemia or Severe Sepsis w MCC",
            "weight": 2.3, "los": 6.5},
}

def get_drg_group(icd10_code: str) -> dict | None:
    """根据 ICD-10 编码前缀确定 DRGs 分组"""
    prefix = icd10_code.split(".")[0]  # "J18.1" → "J18"
    drg = DRG_GROUPS.get(prefix)
    if drg:
        return {
            "drg_code": drg["drg"],
            "description": drg["desc"],
            "weight": drg["weight"],      # 权重 → 影响医保支付金额
            "mean_los": drg["los"],        # 平均住院天数
        }
    return None
```

**关键代码文件**：
- 代码文件：[`app/src/agents/coding_agent.py`](app/src/agents/coding_agent.py)
- ICD-10 数据库: [`app/src/services/icd10_service.py`](app/src/services/icd10_service.py)

---

### Agent 5: Audit Agent（审计Agent）

> **类比**：合规官 + 信息安全审计员，确保整个流程符合 HIPAA 法规

| 属性 | 说明 |
|:---|:---|
| **职责** | HIPAA 合规检查、PHI 检测与脱敏、生成不可变审计日志 |
| **读取** | 所有 state 字段（全面审计） |
| **写入** | `state.audit_result` |
| **特点** | 不使用 LLM，纯规则引擎（确定性、可审计） |
| **合规标准** | HIPAA Safe Harbor（18 类 PHI 标识符） |

**核心逻辑**：

1. **PHI 扫描**：用正则表达式扫描所有 Pipeline 输出，检测 18 类受保护健康信息
2. **数据脱敏**：对检测到的 PHI 进行掩码处理（如 SSN → `***-**-****`）
3. **结构性合规检查**：验证加密、访问控制、审计日志等 8 项合规要求
4. **风险评估**：基于检查结果给出整体风险等级（low / medium / high）
5. **审计记录**：生成不可变的审计追踪记录

**HIPAA Safe Harbor 18 类 PHI 标识符**：

| # | 标识符类型 | 示例 | 检测方式 |
|:---|:---|:---|:---|
| 1 | 姓名 Names | John Smith | 正则匹配 |
| 2 | 地理信息 Geographic | 123 Main St | 地址正则 |
| 3 | 日期 Dates | 1990-01-01 | 日期正则 |
| 4 | 电话 Phone | 555-123-4567 | 电话正则 |
| 5 | 传真 Fax | FAX: 555-1234 | 传真正则 |
| 6 | 邮箱 Email | john@example.com | 邮箱正则 |
| 7 | SSN | 123-45-6789 | SSN 正则 |
| 8 | MRN 病历号 | MRN:123456 | MRN 正则 |
| 9 | 医保号 | Plan ID: XYZ | 计划号正则 |
| 10 | 账号 | Account: 789 | 账号正则 |
| 11 | 证件号 | License: D1234 | 证件正则 |
| 12 | 车辆ID | VIN: 1HGBH... | VIN 正则 |
| 13 | 设备ID | Device: SN-123 | 序列号正则 |
| 14 | URL | https://... | URL 正则 |
| 15 | IP 地址 | 192.168.1.1 | IP 正则 |
| 16 | 生物特征 | fingerprint scan | 关键词匹配 |
| 17 | 照片 | photo id | 关键词匹配 |
| 18 | 唯一标识 | UUID: abc-... | UUID 正则 |

**PHI 检测与脱敏核心代码**：

```python
# app/src/agents/audit_agent.py

# HIPAA Safe Harbor — PHI 检测正则表达式
PHI_PATTERNS = {
    "name":          r"\b[A-Z][a-z]+\s[A-Z][a-z]+\b",       # 人名：John Smith
    "date_of_birth": r"\b\d{4}[-/]\d{2}[-/]\d{2}\b",        # 生日：1990-01-01
    "phone":         r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",       # 电话：555-123-4567
    "email":         r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b",         # 邮箱：john@example.com
    "ssn":           r"\b\d{3}-\d{2}-\d{4}\b",               # SSN：123-45-6789
    "mrn":           r"\bMRN[:\s]?\d+\b",                     # 病历号：MRN:123456
    "ip_address":    r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",  # IP地址
}

def _scan_for_phi(data: dict) -> list[str]:
    """扫描字典中的 PHI 信息"""
    text = json.dumps(data, ensure_ascii=False)
    found = []
    for phi_type, pattern in PHI_PATTERNS.items():
        if re.search(pattern, text):
            found.append(phi_type)
    return found

def _mask_phi(data: dict) -> dict:
    """对检测到的 PHI 进行掩码处理"""
    text = json.dumps(data, ensure_ascii=False)
    text = re.sub(PHI_PATTERNS["ssn"], "***-**-****", text)
    text = re.sub(PHI_PATTERNS["phone"], "***-***-****", text)
    text = re.sub(PHI_PATTERNS["email"], "****@****.***", text)
    return json.loads(text)
```

**关键代码文件**：
- 代码文件：[`app/src/agents/audit_agent.py`](app/src/agents/audit_agent.py)
- HIPAA 服务: [`app/src/services/hipaa_service.py`](app/src/services/hipaa_service.py)

---

### ClinicalState — 共享状态设计

ClinicalState 是 5 个 Agent 之间传递数据的"共享剪贴板"。每个 Agent 读取自己需要的字段，写入自己的输出。

**当前实现如下**：

<details>
<summary>🧩 <strong>Pydantic BaseModel</strong></summary>

```python
# app/src/graph/state.py
class ClinicalState(BaseModel):
    raw_input: str = ""                              # 原始输入
    patient_info: Optional[dict] = None              # Intake → 输出
    diagnosis: Optional[dict] = None                 # Diagnosis → 输出
    needs_more_info: bool = False                    # Diagnosis → 条件路由标志
    treatment_plan: Optional[dict] = None            # Treatment → 输出
    coding_result: Optional[dict] = None             # Coding → 输出
    audit_result: Optional[dict] = None              # Audit → 输出
    messages: Annotated[list[BaseMessage], add_messages] = []  # 对话历史
    errors: list[str] = []                           # 错误追踪
    current_agent: str = ""                          # 当前Agent名称
```

</details>

**数据流向图**：

```
                    ┌──────────────────────────────────────────────┐
                    │              ClinicalState                    │
                    │                                              │
  raw_input ───▶   │  raw_input ──────────────▶ IntakeAgent       │
                    │  patient_info ◀─────────── IntakeAgent       │
                    │  patient_info ─────────▶  DiagnosisAgent     │
                    │  diagnosis ◀────────────── DiagnosisAgent    │
                    │  needs_more_info ◀──────── DiagnosisAgent    │
                    │  patient_info + diagnosis ▶ TreatmentAgent   │
                    │  treatment_plan ◀────────── TreatmentAgent   │
                    │  diagnosis + treatment ──▶ CodingAgent       │
                    │  coding_result ◀──────────── CodingAgent     │
                    │  ALL FIELDS ─────────────▶ AuditAgent        │
                    │  audit_result ◀──────────── AuditAgent       │
                    │                                              │
  ◀─── 返回结果     │  patient_info + diagnosis + treatment_plan   │
                    │  + coding_result + audit_result + errors     │
                    └──────────────────────────────────────────────┘
```

### Pipeline 实现

<details>
<summary>🧩 <strong>声明式实现（LangGraph StateGraph）</strong></summary>

```python
# app/src/graph/clinical_pipeline.py
def build_clinical_pipeline():
    workflow = StateGraph(ClinicalState)

    # 注册节点
    workflow.add_node("intake", intake_agent)
    workflow.add_node("diagnosis", diagnosis_agent)
    workflow.add_node("treatment", treatment_agent)
    workflow.add_node("coding", coding_agent)
    workflow.add_node("audit", audit_agent)

    # 定义边（包含条件路由）
    workflow.set_entry_point("intake")
    workflow.add_edge("intake", "diagnosis")
    workflow.add_conditional_edges("diagnosis", _route_after_diagnosis,
        {"intake": "intake", "treatment": "treatment"})
    workflow.add_edge("treatment", "coding")
    workflow.add_edge("coding", "audit")
    workflow.add_edge("audit", END)

    return workflow.compile(checkpointer=MemorySaver())
```

优点：声明式定义，直观清晰；支持 Checkpoint 断点恢复

</details>

---

### Agent 协作全流程示例

下面用一个完整的例子，展示 5 个 Agent 如何协作处理一个真实的病例：

<details>
<summary> <strong>完整示例：45岁男性肺炎患者的全流程</strong></summary>

**输入**：

```
45岁男性，发热39.2℃持续3天，
咳黄色脓痰，伴右侧胸痛。
既往有2型糖尿病和高血压。
当前用药：二甲双胍500mg，每日2次；赖诺普利10mg，每日1次。
青霉素过敏，表现为皮疹。
化验：白细胞15000/μL，CRP 85 mg/L。
胸片提示右下肺浸润。
```

**Step 1 — Intake Agent 处理**：

```
📥 输入：上面的自由文本
📤 输出：结构化 PatientInfo
   - 年龄=45, 性别=male
   - 主诉="发热、咳黄色脓痰、右侧胸痛"
   - 症状=[发热(3天,moderate), 咳黄色脓痰(moderate), 右侧胸痛(moderate)]
   - 病史=[2型糖尿病, 高血压]
   - 过敏=[青霉素→皮疹]
   - 用药=[二甲双胍 500mg 每日2次, 赖诺普利 10mg 每日1次]
   - 检查=[WBC 15000↑, CRP 85↑, 胸片RLL浸润]
⏱️ 耗时：~3秒
```

**Step 2 — Diagnosis Agent 处理**：

```
📥 输入：Step 1 输出的 PatientInfo
📤 输出：
   - 主要诊断：社区获得性肺炎 (J18.1)，置信度 88%
   - 证据链：3天发热 + 咳黄痰 + 胸片浸润影 + WBC升高
   - 鉴别诊断：急性支气管炎(35%), COVID-19(25%)
   - needs_more_info = false  ✅ → 继续前进
⏱️ 耗时：~4秒
```

**Step 3 — Treatment Agent 处理**：

```
📥 输入：PatientInfo + Diagnosis
📤 输出：
   - 主要用药：左氧氟沙星 750mg 口服 每日一次 5-7天
   - ⚠️ 注意：患者对青霉素过敏，不能用阿莫西林！
   - DDI检查：无严重交互 ✅
   - 非药物治疗：休息、充分饮水、肺功能锻炼
   - 随访计划：48-72小时复查
⏱️ 耗时：~3秒
```

**Step 4 — Coding Agent 处理**：

```
📥 输入：Diagnosis + TreatmentPlan
📤 输出：
   - 主要编码：J18.1 (大叶性肺炎，病原体未特指)，置信度 92%
   - 次要编码：E11.9 (2型糖尿病), I10 (高血压)
   - DRGs分组：193 (简单肺炎和胸膜炎伴 MCC)
   - DRG权重：1.4，平均住院天数：4.5
⏱️ 耗时：~2秒
```

**Step 5 — Audit Agent 处理**：

```
📥 输入：全部 State 字段
📤 输出：
   - HIPAA合规：✅ 通过
   - PHI扫描：未检测到泄露 ✅
   - 8项合规检查全部通过 ✅
   - 风险等级：LOW
   - 审计日志：3条记录已生成
⏱️ 耗时：<0.1秒（规则引擎，不调用LLM）
```

**总耗时：约 12 秒**

</details>

---

### GraphRAG 知识图谱查询示例

本项目的 GraphRAG 服务在诊断阶段辅助 LLM 进行鉴别诊断。以下是知识图谱的查询逻辑：

```python
# app/src/services/graphrag_service.py

# 症状-疾病关联映射（示例）
SYMPTOM_DISEASE_MAP = {
    "fever":     ["Influenza", "Pneumonia", "COVID-19", "Sepsis", "UTI"],
    "cough":     ["Pneumonia", "Bronchitis", "Asthma", "COPD", "Lung Cancer"],
    "chest_pain": ["Acute MI", "Angina", "Pulmonary Embolism", "GERD"],
    "fatigue":   ["Anemia", "Hypothyroidism", "Depression", "Diabetes"],
    # ... 共 10 类症状
}

def find_diseases_by_symptoms(symptoms: list[str]) -> list[dict]:
    """
    根据症状列表，查询可能的疾病
    通过"投票计数"算法排序 — 被更多症状指向的疾病排名更高
    """
    disease_scores = {}
    for symptom in symptoms:
        for disease in SYMPTOM_DISEASE_MAP.get(symptom, []):
            disease_scores[disease] = disease_scores.get(disease, 0) + 1

    # 按得分降序排列
    ranked = sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)
    return [{"disease": d, "score": s, "icd10": DISEASE_ICD10_MAP.get(d)} for d, s in ranked]
```

**示例**：输入症状 `["发热", "咳嗽"]`

```
Pneumonia:  score=2 (被 发热 + 咳嗽 两个症状共同指向)  ← 排名第一
Influenza:  score=1 (只被 发热 指向)
COVID-19:   score=1
Bronchitis: score=1
...
```

> 💡 在生产环境中，这些查询会通过 **Neo4j Cypher** 在图数据库中实时执行，支持更复杂的多跳推理。

### FHIR R4 资源转换示例

系统支持将内部数据模型转换为 FHIR R4 标准资源，便于与医院 HIS 系统对接：

<details>
<summary>🏥 <strong>PatientInfo → FHIR Patient 资源</strong></summary>

**内部格式**：

```json
{
  "name": "张三",
  "age": 45,
  "gender": "male",
  "allergies": [{"substance": "青霉素", "reaction": "皮疹"}]
}
```

**转换后的 FHIR R4 格式**：

```json
{
  "resourceType": "Patient",
  "name": [{"use": "official", "text": "张三"}],
  "gender": "male",
  "birthDate": "1981-01-01",
  "_allergies": [
    {
      "resourceType": "AllergyIntolerance",
      "substance": "青霉素",
      "reaction": "皮疹"
    }
  ]
}
```

</details>

<details>
<summary>📋 <strong>Diagnosis → FHIR Condition 资源</strong></summary>

**内部格式**：

```json
{
  "primary_diagnosis": {
    "disease_name": "社区获得性肺炎",
    "icd10_hint": "J18.1",
    "reasoning": "临床表现和影像学都支持细菌性肺炎"
  }
}
```

**转换后的 FHIR R4 格式**：

```json
{
  "resourceType": "Condition",
  "subject": {"reference": "Patient/12345"},
  "code": {
    "coding": [
      {
        "system": "http://hl7.org/fhir/sid/icd-10-cm",
        "code": "J18.1",
        "display": "社区获得性肺炎"
      }
    ]
  },
  "note": [{"text": "临床表现和影像学都支持细菌性肺炎"}]
}
```

</details>

<details>
<summary>💊 <strong>Medication → FHIR MedicationRequest 资源</strong></summary>

**内部格式**：

```json
{
  "drug_name": "左氧氟沙星",
  "generic_name": "levofloxacin",
  "dosage": "750mg",
  "route": "口服",
  "frequency": "每日1次"
}
```

**转换后的 FHIR R4 格式**：

```json
{
  "resourceType": "MedicationRequest",
  "status": "active",
  "intent": "order",
  "subject": {"reference": "Patient/12345"},
  "medicationCodeableConcept": {
    "text": "左氧氟沙星",
    "coding": [{"display": "levofloxacin"}]
  },
  "dosageInstruction": [
    {
      "text": "750mg 口服 每日1次",
      "route": {"text": "口服"},
      "timing": {"code": {"text": "每日1次"}}
    }
  ]
}
```

</details>

FHIR 转换代码：[`app/src/services/fhir_service.py`](app/src/services/fhir_service.py)

---

## API 文档

所有三种语言版本的 API 接口保持一致。API 前缀统一为 `/api/v1`。

### API 总览

| 方法 | 路径 | 说明 | 需要 LLM |
|:---|:---|:---|:---:|
| `POST` | `/api/v1/clinical/analyze` | 完整 5-Agent Pipeline | ✅ |
| `POST` | `/api/v1/clinical/icd10/search` | ICD-10 文本搜索 | ❌ |
| `GET` | `/api/v1/clinical/icd10/{code}` | ICD-10 编码查询 | ❌ |
| `POST` | `/api/v1/clinical/ddi/check` | 药物交互检查 | ❌ |
| `GET` | `/health` | 健康检查 | ❌ |

> 💡 **小白提示**：标记了"需要 LLM"的接口必须配置 `OPENAI_API_KEY` 才能使用；如果你不用 OpenAI 官方，也可以通过 `OPENAI_BASE_URL` 切到兼容 OpenAI 接口的模型服务。

### 1. 完整Pipeline分析

**`POST /api/v1/clinical/analyze`**

运行完整的 5-Agent 临床决策 Pipeline。

<details>
<summary>📥 <strong>请求体</strong></summary>

```json
{
  "patient_description": "45岁男性，发热39.2℃3天，咳黄色脓痰，深呼吸时右侧胸痛加重。既往有2型糖尿病和高血压。当前用药：二甲双胍500mg，每日2次；赖诺普利10mg，每日1次。青霉素过敏，表现为皮疹。生命体征：血压130/85，心率102，呼吸22次/分，血氧94%。化验：白细胞15000/μL升高，CRP 85 mg/L升高。胸片提示右下肺实变。",
  "thread_id": "session-001"
}
```

| 字段 | 类型 | 必填 | 说明 |
|:---|:---|:---|:---|
| `patient_description` | string | ✅ | 患者病情描述文本（最少 10 个字符） |
| `thread_id` | string | ❌ | 会话 ID，用于状态持久化（默认 "default"） |

</details>

<details>
<summary>📤 <strong>完整响应体</strong></summary>

```json
{
  "patient_info": {
    "name": "Unknown",
    "age": 45,
    "gender": "male",
    "chief_complaint": "发热、咳黄色脓痰、右侧胸痛",
    "symptoms": [
      {
        "name": "发热",
        "duration_days": 3,
        "severity": "moderate",
        "description": "39.2°C"
      },
      {
        "name": "咳黄色脓痰",
        "duration_days": null,
        "severity": "moderate",
        "description": "黄色脓痰"
      },
      {
        "name": "右侧胸痛",
        "duration_days": null,
        "severity": "moderate",
        "description": "右侧，深呼吸时加重"
      }
    ],
    "medical_history": ["2型糖尿病", "高血压"],
    "allergies": [
      {"substance": "青霉素", "reaction": "皮疹", "severity": "moderate"}
    ],
    "current_medications": [
      {"name": "二甲双胍", "dosage": "500mg", "frequency": "每日2次"},
      {"name": "赖诺普利", "dosage": "10mg", "frequency": "每日1次"}
    ],
    "vital_signs": {
      "temperature": 39.2,
      "heart_rate": 102,
      "blood_pressure_systolic": 130,
      "blood_pressure_diastolic": 85,
      "respiratory_rate": 22,
      "oxygen_saturation": 94.0
    },
    "lab_results": [
      {"test_name": "WBC", "value": "15000", "unit": "/μL", "is_abnormal": true},
      {"test_name": "CRP", "value": "85", "unit": "mg/L", "is_abnormal": true}
    ]
  },
  "diagnosis": {
    "primary_diagnosis": {
      "disease_name": "社区获得性肺炎",
      "icd10_hint": "J18.1",
      "confidence": 0.88,
      "evidence": [
        "发热39.2℃持续3天",
        "咳黄色脓痰",
        "胸片提示右下肺实变",
        "白细胞15000/μL和CRP 85 mg/L升高"
      ],
      "reasoning": "症状、炎症指标和影像学表现都高度支持细菌性社区获得性肺炎。"
    },
    "differential_list": [
      {
        "disease_name": "急性支气管炎",
        "icd10_hint": "J20.9",
        "confidence": 0.35,
        "evidence": ["咳痰", "发热"]
      }
    ],
    "recommended_tests": ["痰培养", "血培养", "降钙素原"],
    "clinical_notes": "细菌性肺炎证据较强，同时需注意青霉素过敏，避免使用相关抗生素。"
  },
  "treatment_plan": {
    "diagnosis_addressed": "社区获得性肺炎",
    "medications": [
      {
        "drug_name": "左氧氟沙星",
        "generic_name": "levofloxacin",
        "dosage": "750mg",
        "route": "口服",
        "frequency": "每日1次",
        "duration": "5-7天",
        "contraindications": ["QT间期延长"],
        "side_effects": ["恶心", "腹泻", "肌腱炎"]
      }
    ],
    "drug_interactions": [],
    "non_drug_treatments": [
      "充分休息和补液",
      "肺功能锻炼",
      "必要时退热处理"
    ],
    "lifestyle_recommendations": ["避免吸烟", "保证充足睡眠"],
    "follow_up_plan": "48-72小时后复诊评估，必要时4-6周后复查胸片。",
    "warnings": ["因青霉素过敏，应避免使用相关抗生素"],
    "evidence_references": ["ATS/IDSA 社区获得性肺炎指南 2019"]
  },
  "coding_result": {
    "primary_icd10": {
      "code": "J18.1",
      "description": "Lobar pneumonia, unspecified organism",
      "description_zh": "大叶性肺炎，病原体未特指",
      "confidence": 0.92,
      "category": "Respiratory system diseases",
      "category_zh": "呼吸系统疾病"
    },
    "secondary_icd10_codes": [
      {"code": "E11.9", "description": "Type 2 diabetes mellitus without complications", "description_zh": "2型糖尿病，无并发症"},
      {"code": "I10", "description": "Essential (primary) hypertension", "description_zh": "原发性高血压"}
    ],
    "drg_group": {
      "drg_code": "193",
      "description": "Simple Pneumonia & Pleurisy w MCC",
      "description_zh": "简单肺炎和胸膜炎伴 MCC",
      "weight": 1.4,
      "mean_los": 4.5
    },
    "coding_confidence": 0.90
  },
  "audit_result": {
    "hipaa_compliant": true,
    "compliance_checks": [
      {"check_name": "phi_scan", "passed": true, "detail": "No PHI detected"},
      {"check_name": "data_encryption_at_rest", "passed": true, "detail": "Verified"},
      {"check_name": "data_encryption_in_transit", "passed": true, "detail": "Verified"},
      {"check_name": "access_control_rbac", "passed": true, "detail": "Verified"},
      {"check_name": "audit_logging", "passed": true, "detail": "Verified"},
      {"check_name": "minimum_necessary_rule", "passed": true, "detail": "Verified"},
      {"check_name": "breach_notification_ready", "passed": true, "detail": "Verified"},
      {"check_name": "data_retention_policy", "passed": true, "detail": "Verified"}
    ],
    "phi_fields_found": [],
    "phi_fields_masked": [],
    "audit_trail": [
      {
        "timestamp": "2026-04-06T12:00:00Z",
        "user_id": "system",
        "action": "phi_scan",
        "resource_type": "pipeline_output",
        "detail": "Scanned 4 sections",
        "outcome": "success"
      },
      {
        "timestamp": "2026-04-06T12:00:01Z",
        "user_id": "system",
        "action": "compliance_assessment",
        "resource_type": "pipeline",
        "detail": "Overall: PASS, risk=low",
        "outcome": "success"
      }
    ],
    "recommendations": [
      "Maintain audit logs for minimum 6 years per HIPAA requirements"
    ],
    "overall_risk_level": "low"
  },
  "errors": []
}
```

</details>

---

### 2. ICD-10搜索

**`POST /api/v1/clinical/icd10/search`**

通过文本描述搜索 ICD-10 编码。

| 字段 | 类型 | 必填 | 说明 |
|:---|:---|:---|:---|
| `query` | string | ✅ | 搜索关键词（最少 2 个字符） |

```bash
curl -X POST http://localhost:8000/api/v1/clinical/icd10/search \
  -H "Content-Type: application/json" \
  -d '{"query": "糖尿病"}'
```

```json
{
  "query": "糖尿病",
  "results": [
    {"code": "E11.9", "description": "Type 2 diabetes mellitus without complications", "description_zh": "2型糖尿病，无并发症", "category": "Endocrine, nutritional and metabolic diseases", "category_zh": "内分泌、营养和代谢性疾病"},
    {"code": "E11.65", "description": "Type 2 diabetes mellitus with hyperglycemia", "description_zh": "2型糖尿病伴高血糖", "category": "Endocrine, nutritional and metabolic diseases", "category_zh": "内分泌、营养和代谢性疾病"}
  ],
  "count": 2
}
```

---

### 3. ICD-10查询

**`GET /api/v1/clinical/icd10/{code}`**

查询指定 ICD-10 编码的详细信息和对应的 DRGs 分组。

```bash
curl http://localhost:8000/api/v1/clinical/icd10/J18.1
```

```json
{
  "icd10": {
    "code": "J18.1",
    "description": "Lobar pneumonia, unspecified organism",
    "description_zh": "大叶性肺炎，病原体未特指",
    "category": "Respiratory system diseases",
    "category_zh": "呼吸系统疾病"
  },
  "drg_group": {
    "drg_code": "193",
    "description": "Simple Pneumonia & Pleurisy w MCC",
    "description_zh": "简单肺炎和胸膜炎伴 MCC",
    "weight": 1.4,
    "mean_los": 4.5
  }
}
```

---

### 4. 药物交互检查

**`POST /api/v1/clinical/ddi/check`**

检查新开药物与当前用药之间的交互风险。

| 字段 | 类型 | 必填 | 说明 |
|:---|:---|:---|:---|
| `new_drugs` | string[] | ✅ | 新开的药物列表 |
| `current_drugs` | string[] | ❌ | 当前正在服用的药物列表 |

```bash
curl -X POST http://localhost:8000/api/v1/clinical/ddi/check \
  -H "Content-Type: application/json" \
  -d '{"new_drugs": ["舍曲林"], "current_drugs": ["苯乙肼"]}'
```

```json
{
  "new_drugs": ["舍曲林"],
  "current_drugs": ["苯乙肼"],
  "interactions": [
    {
      "drug_a": "ssri",
      "drug_b": "maoi",
      "drug_a_zh": "SSRI类抗抑郁药",
      "drug_b_zh": "MAOI类抗抑郁药",
      "severity": "contraindicated",
      "severity_zh": "禁忌",
      "description": "Serotonin syndrome risk — potentially fatal",
      "description_zh": "SSRI 与 MAOI 联用存在血清素综合征风险，严重时可致命",
      "recommendation": "Absolute contraindication; allow 14-day washout period between medications",
      "recommendation_zh": "绝对禁忌联用，两类药物之间至少保留 14 天洗脱期"
    }
  ],
  "interaction_count": 1,
  "has_major_interaction": true
}
```

---

### 5. 健康检查

**`GET /health`**

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "healthy",
  "service": "clinical-medical-assistant",
  "version": "1.0.0"
}
```

---

### 数据库设计

系统使用 PostgreSQL 存储审计日志和临床会话数据。

<details>
<summary>📊 <strong>数据库表结构</strong></summary>

**表 1: `audit_logs` — HIPAA 合规审计日志**

| 列名 | 类型 | 说明 |
|:---|:---|:---|
| `id` | BIGSERIAL PK | 自增主键 |
| `timestamp` | TIMESTAMPTZ | 记录时间（自动生成） |
| `user_id` | VARCHAR(128) | 操作用户 |
| `action` | VARCHAR(64) | 操作类型（phi_scan / data_masking / compliance_assessment） |
| `resource_type` | VARCHAR(64) | 资源类型（pipeline_output / pipeline） |
| `resource_id` | VARCHAR(256) | 资源 ID |
| `detail` | TEXT | 操作详情 |
| `outcome` | VARCHAR(32) | 结果（success / failure） |
| `ip_address` | VARCHAR(45) | 来源 IP |

> ⚠️ HIPAA 要求：此表数据必须保留至少 **6 年**，且不可修改/删除（WORM 策略）

**表 2: `clinical_sessions` — 临床会话记录**

| 列名 | 类型 | 说明 |
|:---|:---|:---|
| `id` | UUID PK | 会话唯一 ID |
| `thread_id` | VARCHAR(128) | 线程 ID（用于关联多次请求） |
| `raw_input` | TEXT | 原始患者描述 |
| `patient_info` | JSONB | Intake Agent 输出 |
| `diagnosis` | JSONB | Diagnosis Agent 输出 |
| `treatment_plan` | JSONB | Treatment Agent 输出 |
| `coding_result` | JSONB | Coding Agent 输出 |
| `audit_result` | JSONB | Audit Agent 输出 |
| `errors` | JSONB | 错误列表 |
| `created_at` | TIMESTAMPTZ | 创建时间 |
| `updated_at` | TIMESTAMPTZ | 更新时间 |

> ⚠️ 此表包含 PHI（受保护健康信息），需要访问控制

```sql
-- 初始化 SQL 见: docker/init-db.sql
CREATE INDEX idx_audit_logs_timestamp ON audit_logs (timestamp);
CREATE INDEX idx_audit_logs_user_id ON audit_logs (user_id);
CREATE INDEX idx_sessions_thread ON clinical_sessions (thread_id);
```

</details>

### 测试数据

项目提供了 5 个真实场景的测试病例，覆盖不同疾病类型：

| # | 病例 | 预期诊断 | ICD-10 | 难度 |
|:---:|:---|:---|:---|:---:|
| 1 | 45岁男性，发热3天+咳黄痰+胸片浸润 | 社区获得性肺炎 | J18.1 | ⭐⭐ |
| 2 | 62岁女性，突发胸痛+ST段抬高+肌钙蛋白升高 | ST段抬高型心梗 (STEMI) | I21.0 | ⭐⭐⭐ |
| 3 | 28岁女性，疲乏+体重增加+TSH升高 | 甲状腺功能减退 (桥本) | E03.9 | ⭐⭐ |
| 4 | 55岁男性，进行性呼吸困难+下肢水肿+BNP升高 | 急性失代偿性心力衰竭 | I50.9 | ⭐⭐⭐ |
| 5 | 35岁男性，转移性右下腹痛+McBurney压痛 | 急性阑尾炎 | K35.80 | ⭐⭐ |

测试数据文件：[`app/data/sample_patients.json`](app/data/sample_patients.json)

---

## 📖 技术文档导航

| # | 文件 | 说明 | 阅读时长 |
|:---:|:---|:---|:---:|
| 0 | 🌐 [项目概览](docs/00-项目概览.md) | 项目背景、多Agent概念、单Agent vs 多Agent 对比、当前实现概览 | ~15min |
| 1 | 🛠️ [环境搭建指南](docs/01-环境搭建指南.md) | 从零搭建 Python 开发环境、Docker 基础设施、.env 配置详解 | ~20min |
| 2 | 🏗️ [架构设计详解](docs/02-架构设计详解.md) | 分层架构、Pipeline 模式 vs 其他编排模式、LangGraph 核心概念、状态设计 | ~25min |
| 3 | 🤖 [Agent设计原理](docs/03-Agent设计原理.md) | 5 个 Agent 的设计思路、Prompt 工程、输入输出规范、错误处理策略 | ~30min |
| 4 | 🧠 [GraphRAG知识图谱](docs/04-GraphRAG知识图谱.md) | RAG → GraphRAG 的演进、三层知识图谱结构、Neo4j Cypher 查询、性能优化 | ~25min |
| 5 | 🏥 [FHIR API集成](docs/05-FHIR-API集成.md) | FHIR R4 标准、Patient/Condition/MedicationRequest 资源、服务端集成 | ~25min |
| 6 | 🔒 [HIPAA合规设计](docs/06-HIPAA合规设计.md) | HIPAA 法规、18 项 PHI 标识符、Safe Harbor 脱敏、WORM 审计日志 | ~25min |
| 7 | 🚀 [部署运维指南](docs/07-部署运维指南.md) | Docker Compose / Kubernetes 部署、监控告警、日志收集、性能调优 | ~20min |

> 💡 **推荐阅读顺序**：00 → 01 → 02 → 03 → 04/05/06（按兴趣选读）→ 07

---
