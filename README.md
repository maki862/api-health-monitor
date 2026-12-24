# API Health Monitor (v1.0)

基于 **FastAPI + SQLite** 实现的轻量级 HTTP 接口健康监测与告警状态管理服务。支持监控目标管理、HTTP 可用性拨测、连续失败阈值告警状态机、拨测日志留存及统计查询。

## 核心特性

* **监控目标管理**：支持自定义目标 URL、请求方法、超时时间、期望状态码、响应关键字及连续失败告警阈值（`failure_threshold`）。
* **HTTP 拨测与结果记录**：执行接口探测并记录状态码、响应耗时（ms）及错误信息，持久化至 SQLite。
* **告警状态机与自愈**：
  * 未拨测目标默认展示为 `unknown`。
  * 连续失败次数未达阈值时保持原有状态；达到阈值自动切换为 `alerting` 并记录 `last_alerted_at`。
  * 后续拨测成功后自动自愈为 `healthy`，清零连续失败计数与当前错误，同时保留历史 `last_alerted_at` 用于故障回溯。
* **统计聚合接口**：计算总拨测次数、成功/失败次数、成功率百分比及平均耗时（自动跳过空耗时记录并处理 0 记录除零保护）。
* **数据一致性保障**：启用 SQLite 外键约束，删除监控目标时通过 `ON DELETE CASCADE` 自动清理关联的拨测日志与告警状态。

## 技术栈

* **Web 框架与校验**：FastAPI、Pydantic
* **存储**：SQLite3（原生 SQL + 上下文事务管理）
* **HTTP 客户端**：requests
* **测试与工程管理**：pytest、uv

## 架构分层与目录结构

项目采用单向依赖的分层设计，接口层、业务编排层、外部探测工具与数据访问层彼此解耦，便于单元测试与 Mock 隔离：

```text
api-health-monitor/
├── app/
│   ├── config.py          # 数据库路径等基础配置
│   ├── database.py        # SQLite 建表、外键开启与会话管理
│   ├── schemas.py         # Pydantic 请求/响应模型与出口校验
│   ├── repository.py      # 数据访问层（唯一 SQL 入口：CRUD、Upsert、统计计算）
│   ├── prober.py          # 外部 HTTP 拨测工具（无数据库与 Web 框架依赖）
│   ├── services.py        # 业务编排层（串联拨测、日志写入与告警状态机）
│   └── main.py            # FastAPI 路由注册与 HTTP 异常映射
├── tests/
│   ├── conftest.py        # 临时测试库与 TestClient 夹具
│   ├── test_database.py   # 建表与外键级联删除测试
│   ├── test_schemas.py    # Pydantic 校验规则测试
│   ├── test_prober.py     # HTTP 拨测与异常场景测试
│   ├── test_repository.py # 数据层 CRUD、Upsert 与统计边界测试
│   ├── test_services.py   # 告警状态机流转与自愈测试
│   ├── test_health.py     # 服务探活接口测试
│   └── test_api.py        # 接口端到端全链路与 404/422 边界测试
├── pyproject.toml
├── uv.lock
└── README.md
```

### 数据库表设计

* **`targets`**：监控目标配置表（主表）。
* **`check_logs`**：单次拨测历史记录表，外键关联 `targets.id`（`ON DELETE CASCADE`）。
* **`alert_states`**：目标当前告警状态表（每个目标一条记录，通过 `UPSERT` 更新），外键关联 `targets.id`（`ON DELETE CASCADE`）。

## 快速开始

确保本地已安装 [uv](https://docs.astral.sh/uv/)。

```bash
# 1. 克隆仓库并进入目录
git clone https://github.com/maki862/api-health-monitor.git
cd api-health-monitor

# 2. 同步虚拟环境与依赖
uv sync

# 3. 启动开发服务
uv run uvicorn app.main:app --reload
```

启动后访问交互式接口文档：`http://127.0.0.1:8000/docs`

## API 接口一览

| 方法 | 路径 | 说明 |
| :--- | :--- | :--- |
| `GET` | `/health` | 服务健康检查 |
| `POST` | `/targets` | 新增监控目标 |
| `GET` | `/targets` | 获取监控目标列表 |
| `GET` | `/targets/{target_id}` | 获取单个目标详情 |
| `DELETE` | `/targets/{target_id}` | 删除目标（级联清理日志与告警状态） |
| `POST` | `/targets/{target_id}/check` | 手动触发一次 HTTP 拨测并更新告警状态 |
| `GET` | `/targets/{target_id}/logs` | 查询拨测历史日志（支持 `limit` 参数） |
| `GET` | `/targets/{target_id}/status` | 查询目标当前告警状态 |
| `GET` | `/targets/{target_id}/stats` | 查询目标拨测统计数据 |

### 典型返回示例：`GET /targets/{target_id}/stats`

```json
{
  "target_id": 1,
  "total_checks": 3,
  "success_checks": 2,
  "failed_checks": 1,
  "success_rate": 66.67,
  "avg_latency_ms": 15.0
}
```

> 当目标存在但尚无拨测记录时，返回 `200`，计数均为 `0`，`success_rate` 为 `0.0`，`avg_latency_ms` 为 `null`；当目标不存在时返回 `404`。

## 运行测试

项目包含 47 条自动化单元测试与接口测试，覆盖外键约束、拨测 Mock、状态机告警/自愈流转及各类空值与错误边界：

```bash
uv run pytest -v
```