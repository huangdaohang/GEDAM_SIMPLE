# GEDAM — 工业物联网资产管理系统

从完整工业物联网项目中节选出的子集，包含资产管理、设备管理、维保计划、组织架构、RBAC 权限、自定义 JWT 认证等核心模块，并在此基础上实现了 **AI 故障诊断**（本地大模型推理 + RAG 向量检索知识沉淀）与 **Vue 3 前端**（故障申请、维修配置、维修工单全流程）。

## 目录结构

```
.
├── GEDAMAPI/            # Django 后端（下文所有命令均以该目录为工作目录）
│   ├── aiGateway/       # AI 推理适配层（OpenAI SDK + pydantic 契约 + prompt 模板 + Chroma 向量库）
│   ├── Dockerfile       # 后端容器镜像
│   └── entrypoint.sh    # 容器启动入口（自动 makemigrations + migrate）
├── frontend/            # Vue 3 前端（账号登录 + 菜单导航 + 故障申请/维修配置/维修工单等页面）
│   ├── Dockerfile       # 前端多阶段构建（Node 编译 + nginx 托管）
│   └── nginx.conf       # nginx 静态托管 + /api 反向代理
├── docker-compose.yml   # 一键编排：前端+后端+Celery+MySQL+Redis+MinIO+Ollama
├── README.md
└── .gitignore
```

## 系统架构图

```mermaid
flowchart LR
    subgraph 客户端
        B["浏览器<br/>Vue 3 + Element Plus"]
    end

    subgraph 部署["docker-compose 容器编排"]
        subgraph 前端层
            F["Nginx :80<br/>静态托管 + /api 反向代理"]
        end
        subgraph 应用层
            DJ["Django 5.1 + DRF :8000<br/>业务 API · RBAC · JWT<br/>aiGateway AI 适配层"]
            CE["Celery Worker<br/>异步任务：AI 诊断 / 向量同步"]
        end
        subgraph 数据层
            MY[("MySQL 8 :3306<br/>业务数据")]
            RE[("Redis 7 :6379<br/>缓存 DB10 · broker DB9")]
            MI[("MinIO :9000<br/>文件对象存储")]
            CH[("ChromaDB<br/>RAG 向量库")]
        end
        subgraph AI层
            OL["Ollama :11434<br/>qwen3:8b 推理<br/>nomic-embed-text 向量化"]
        end
    end

    B -->|HTTP| F
    F -->|"/api 代理"| DJ
    DJ -->|读写| MY
    DJ -->|缓存| RE
    DJ -->|文件上传下载| MI
    DJ -->|检索 / 写入向量| CH
    DJ -->|AI 推理<br/>OpenAI 兼容| OL
    DJ -->|发布任务| CE
    CE -.->|broker / 结果| RE
    CE -->|异步 AI 诊断| OL
    CE -->|验收后向量同步| CH
    CE -->|读写| MY
```

## 技术栈

| 组件 | 版本 |
|---|---|
| Python | 3.13 |
| Django | 5.1 |
| Django REST Framework | 3.15.2 |
| djangorestframework-simplejwt | 5.3.1 |
| MySQL | 8.x（本机开发 8.4） |
| APScheduler | 3.11.2（每日 06:00 自动生成维保任务，随进程启动） |
| pandas | 2.3.3（统计报表） |
| MinIO | 7.2.20（文件上传/下载，可选） |
| Redis | 7（Django 缓存 + Celery broker，DB 10/9 分离） |
| Celery | 5.4（异步任务：AI 诊断、Chroma 向量同步） |
| Ollama | 本地大模型（qwen3:8b 推理 + nomic-embed-text 向量化） |
| ChromaDB | 1.5.9（本地持久化向量库，RAG 检索） |
| openai | 1.109.1（OpenAI 兼容 SDK） |
| pydantic | 2.14（请求/响应结构化契约） |
| Vue | 3.5（前端） |
| Vite | 7（前端构建，Node 20.19+） |
| Element Plus | 2.9（前端 UI 组件库） |
| Docker | 20+（compose 一键部署全栈） |

## 应用模块

- `organization` — 公司/部门/班组组织架构
- `baseinfo` — 数据字典、资产类别/状态/厂商/品牌等基础信息
- `rbac` — 菜单/权限/角色管理
- `customAuth` — 自定义用户模型 + JWT 登录认证
- `assetManage` — 资产台账、流转单（入库/派发/借用/归还/调拨/处置/盘点等）
- `machineManage` — 设备台账、备件管理
- `maintenance` — 报修/巡检/保养计划与工单

## 环境准备

> 以下步骤均在 `GEDAMAPI/` 目录（Django 项目根目录）下执行。

### 1. 安装 Python 依赖

推荐使用 conda 创建 Python 3.13 环境（本机已有 `py313` 环境可直接使用）：

```bash
cd GEDAMAPI
pip install -r requirements.txt
```

> MySQL 驱动使用 PyMySQL（已在 `GEDAMAPI/GEDAMAPI/__init__.py` 中打补丁），无需安装 mysqlclient。

### 2. 配置环境变量

复制 `GEDAMAPI/.env.example` 为 `GEDAMAPI/.env` 后按需修改（`.env` 含本机数据库密码，已被 `.gitignore` 忽略，不入库）：

| 变量 | 默认值 | 说明 |
|---|---|---|
| DB_HOST / DB_PORT | localhost / 3306 | MySQL 地址 |
| DB_NAME | gedam | 数据库名 |
| DB_USER / DB_PASSWORD | root / root | 数据库账号 |
| TIME_ZONE | Asia/Shanghai | 时区 |
| REDIS_HOST / REDIS_PORT / REDIS_DB | 127.0.0.1 / 6379 / 10 | Redis（Django 缓存） |
| CELERY_REDIS_DB | 9 | Celery broker 使用的 Redis DB（与缓存 DB 分离） |
| MINIO_ENDPOINT / MINIO_ACCESS_KEY / MINIO_SECRET_KEY / MINIO_BUCKET_NAME | localhost:9000 / minioadmin / minioadmin / dydgedam | MinIO 对象存储（仅文件接口使用，未启动时仅打印警告） |
| AI_GATEWAY_BASE_URL | http://localhost:11434/v1 | AI 网关地址（OpenAI 兼容接口） |
| AI_GATEWAY_API_KEY | ollama | AI 网关密钥 |
| AI_GATEWAY_MODEL | qwen3:8b | 推理模型名 |
| AI_GATEWAY_EMBEDDING_MODEL | nomic-embed-text | 向量化模型名 |
| AI_GATEWAY_TIMEOUT | 120 | AI 调用超时（秒） |
| AI_GATEWAY_CHROMA_PATH | GEDAMAPI/chroma_data | Chroma 向量库本地存储路径 |

### 3. 初始化数据库

```bash
# MySQL 中创建数据库（如不存在）
mysql -uroot -proot -e "CREATE DATABASE IF NOT EXISTS gedam DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;"

python manage.py makemigrations
python manage.py migrate
```

> 仓库不提交迁移文件（`.gitignore` 已忽略 `migrations/`），克隆后需先执行 `makemigrations` 从模型生成全部应用的初始迁移，再执行 `migrate` 建表。

## 启动（本地开发）

### 依赖服务

本地开发需先启动 MySQL、Redis、MinIO（可选）、Ollama（AI 诊断必需，模型：`qwen3:8b`、`nomic-embed-text`）。也可直接用下文的 `docker compose` 起全栈。

### 后端

```bash
cd GEDAMAPI
python manage.py runserver
```

后台管理：<http://127.0.0.1:8000/admin/>（超级用户 admin / admin123）

### Celery worker（AI 诊断/向量同步异步任务，必需）

```bash
cd GEDAMAPI
celery -A GEDAMAPI worker -l info -P solo   # Windows 需 -P solo
```

### 前端

```bash
cd frontend
npm install        # 首次运行
npm run dev
```

访问 <http://localhost:5173>（账号同上）。开发服务器将 `/api` 请求代理到 `http://127.0.0.1:8000`，需先启动后端。

## Docker 一键部署

项目根目录提供 `docker-compose.yml`，包含全部服务：**frontend（nginx:80）、backend（:8000）、celery-worker、mysql、redis、minio（:9000/:9001 控制台）、ollama**。

```bash
# 项目根目录
docker compose up -d --build
```

- 首次启动 Ollama 容器会自动拉取 `qwen3:8b` 与 `nomic-embed-text`（约 6GB，耗时取决于网络）
- MinIO 端口与后端 `MINIO_ENDPOINT` 保持一致（默认 9000），调整方式：compose 同目录建 `.env` 写入 `MINIO_PORT=xxxx`
- 容器启动时后端 entrypoint 自动执行 `makemigrations` + `migrate`（迁移文件不入库，容器内从模型生成）
- 访问：前端 <http://localhost>、后端 <http://localhost:8000>、MinIO 控制台 <http://localhost:9001>
- 首次使用仍需在 admin 后台初始化菜单数据（见下文使用说明第 3 步）

## 使用说明

前后端都启动后，按以下顺序操作（首次运行必须完成第 3 步，否则前端导航无菜单）：

1. **启动后端**：`cd GEDAMAPI && python manage.py runserver`
2. **启动前端**：`cd frontend && npm run dev`
3. **在 admin 管理页初始化菜单数据**：
   1. 浏览器打开 <http://127.0.0.1:8000/admin/>，用超级用户 `admin / admin123` 登录
   2. 进入 **菜单 管理**：菜单权限———>菜单
   3. 在 **动作** 下拉框中选择 **初始化菜单和权限数据**，点击 **执行**，即可生成全部菜单数据（数据文件 `rbac/data/init_menu_permission.json`，按 code 幂等更新，可重复执行）

   > 若 Menu 列表为空（全新数据库尚无任何记录），先手动新建一条临时菜单记录，勾选后执行动作，完成后可将临时记录删除。
4. **登录 Vue 前端**：浏览器打开 <http://localhost:5173>，使用同一账号登录，左侧导航即显示第 3 步生成的菜单（来自 `/api/rbac/routes`）。目前已实现（真实调用后端接口）：
   - "设备管理 → 设备信息 → 设备资产"：设备增删改查
   - "设备管理 → 维修维护 → 故障申请"：故障申请增删改查、**AI 诊断**（本地大模型推理 + RAG 检索复用）、派单
   - "设备管理 → 维修维护 → 维修配置"：故障类别/故障原因/紧急程度管理、冲压故障配置一键初始化
   - "设备管理 → 维修维护 → 维修工单"：工单列表/详情/开始/执行/结束/验收全生命周期

   其余菜单点击后均为"仅展示故障诊断功能，其他功能暂未开放"占位页。

## 界面展示

### 派单弹框：RAG 检索复用 + 实时 AI 诊断

派单时后端自动检索系统中已有故障原因与历史已验证诊断（相似历史记录在上、AI 诊断结果在下），可直接采用；不满意时可点击「直接使用 AI 诊断」，基于故障描述实时调用本地大模型推理。

![派单弹框](微信图片_20261210162233_3_2.png)

### 手动创建维修工单（不满意 AI 诊断时）

在派单弹框基础上，若用户对检索记录与 AI 诊断结果均不满意，可在故障申请页点击「手动创建维修工单」自行填写派单（表单默认隐藏，提交时诊断标记 `is_adopted=False`，不参与知识验证沉淀）。

![不满意 AI 诊断时手动创建维修工单](微信图片_20261210170940_4_2.png)

## AI 故障诊断与 RAG 知识沉淀

故障申请提交后自动进入诊断流程（未选择故障原因时）：

```mermaid
flowchart TD
    A["故障申请创建 / 修改<br/>（未选择故障原因）"] --> B{"① 向量检索已有故障原因<br/>Chroma fault_reason 集合"}
    B -->|未命中| C{"② 检索已验证历史诊断<br/>Chroma verified_diagnosis 集合<br/>同 / 相似型号粗筛"}
    C -->|未命中| D["③ 异步调用本地大模型推理<br/>Celery → aiGateway → Ollama qwen3:8b"]
    B -->|命中| R["写入 RepairRetrievalRecord<br/>（不覆盖诊断记录）"]
    C -->|命中| R
    D --> G["生成 RepairAIDiagnosis<br/>知识状态：raw"]
    R --> P["前端派单弹窗<br/>采用该记录 / 直接使用 AI 诊断"]
    G --> P
```

- 检索命中结果写入 `RepairRetrievalRecord`（不覆盖诊断记录），前端派单弹窗可"采用该记录"或"直接使用AI诊断"
- AI 诊断记录（`RepairAIDiagnosis`）知识状态机：**raw（原始）→ 采用（is_adopted）→ verified（验收通过）→ promoted（后期晋升知识库）**
- 验收通过且被采纳的诊断自动向量化同步进 Chroma，供后续故障检索复用
- 相关接口：`POST /api/maintenance/aidiagnosis/by_order`（按报修单 id 直接触发 AI 诊断，RBAC 白名单）

### 诊断知识状态机

```mermaid
stateDiagram-v2
    [*] --> raw: 生成 AI 诊断记录
    raw --> adopted: 派单时采纳（is_adopted = True）
    adopted --> verified: 工单验收通过<br/>Celery 异步向量化同步进 Chroma
    verified --> promoted: 后期晋升知识库
```

## API 认证说明

- 登录接口：`POST /api/auth/login`（body 中传 `username` / `password`，返回 JWT access/refresh token）
- 除白名单路径（登录、登出、routes、selects 等，见 `settings.py` 的 `JWT_WHITELISTED_PATHS` / `RBAC_WHITELISTED_PATHS`）外，请求需携带 `Authorization: Bearer <access_token>`
- 权限校验：非白名单路径由 RBAC 中间件校验 `user.has_perm(url=path)`，超级用户直接放行
- 路由前缀：`/api/auth/`、`/api/rbac/`、`/api/organization/`、`/api/baseinfo/`、`/api/assetManage/`、`/api/machineManage/`、`/api/maintenance/`

## ⚠️ 注意事项（节选子集的功能损失）

本项目是完整项目的**节选子集**，以下模块已被移除，所有相关代码已注释（标记 `# xxx 已移除`）：

- **flow（审批流）**：各类订单的发起/审批/流程查询功能失效，订单模型的 `approval` 外键已注释（故障申请单的登记/编辑/删除已在 `maintenance/views/repairApplicationOrder.py` 中重新实现，绕过审批直接生效；派单接口可用）
- **warehouse（仓库）**：资产/备件的仓库、库位、存放位置外键已注释；手动增删备件库存、库存编辑接口返回 406（功能暂不可用）
- **myutils/about_asset_tools.py**：资产/设备的登记、编辑辅助函数被注释。其中**设备**的登记/编辑已在 `machineManage/views/machine.py` 中重新实现（支持基础字段、编码唯一校验、资产日志），**资产**的登记/编辑接口仍返回 406（功能暂不可用）
- **库存动作信号**：assetManage / machineManage 的 signals.py 已整体删除（原为 flow 审批信号驱动的库存增减动作）；maintenance/signals.py 中 flow 审批部分已删除，巡检/保养任务信号保留

如找回上述模块源码，可恢复注释代码重新启用。

## 定时任务

- `maintenance/scheduler.py`：APScheduler 每日 06:00 自动生成巡检/保养任务，随 Django 进程启动（runserver 自动重载模式下会启动两次，属已知无害行为；生产建议用 `--noreload` 或 gunicorn 单进程）
