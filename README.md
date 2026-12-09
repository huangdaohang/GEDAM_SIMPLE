# GEDAM — 工业物联网资产管理系统

从完整工业物联网项目中节选出的子集，包含资产管理、设备管理、维保计划、组织架构、RBAC 权限、自定义 JWT 认证等核心模块。后续将在此基础上添加 AI 推理功能与前端代码。

## 目录结构

```
.
├── GEDAMAPI/    # Django 后端（下文所有命令均以该目录为工作目录）
├── frontend/    # Vue 3 前端（账号登录 + 菜单导航 + 设备资产增删改查）
├── README.md
└── .gitignore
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
| Redis | 配置已就绪但当前代码未使用（预留） |
| Vue | 3.5（前端） |
| Vite | 7（前端构建，Node 20.19+） |
| Element Plus | 2.9（前端 UI 组件库） |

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
| REDIS_HOST / REDIS_PORT / REDIS_DB | 127.0.0.1 / 6379 / 10 | Redis（预留，当前未使用） |
| MINIO_ENDPOINT / MINIO_ACCESS_KEY / MINIO_SECRET_KEY / MINIO_BUCKET_NAME | localhost:9000 / minioadmin / minioadmin / dydgedam | MinIO 对象存储（仅文件接口使用，未启动时仅打印警告） |

### 3. 初始化数据库

```bash
# MySQL 中创建数据库（如不存在）
mysql -uroot -proot -e "CREATE DATABASE IF NOT EXISTS gedam DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;"

python manage.py makemigrations
python manage.py migrate
```

> 仓库不提交迁移文件（`.gitignore` 已忽略 `migrations/`），克隆后需先执行 `makemigrations` 从模型生成全部应用的初始迁移，再执行 `migrate` 建表。

## 启动

### 后端

```bash
cd GEDAMAPI
python manage.py runserver
```

后台管理：<http://127.0.0.1:8000/admin/>（超级用户 admin / admin123）

### 前端

```bash
cd frontend
npm install        # 首次运行
npm run dev
```

访问 <http://localhost:5173>（账号同上）。开发服务器将 `/api` 请求代理到 `http://127.0.0.1:8000`，需先启动后端。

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
   - "设备管理 → 维修维护 → 故障申请"：故障申请增删改查
   
   其余菜单点击后均为"仅展示故障诊断功能，其他功能暂未开放"占位页。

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
