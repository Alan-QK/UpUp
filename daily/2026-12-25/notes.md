# Day 81 笔记｜FastAPI 入门

## 1. 今天学什么？

Phase 5 开篇：把前四周做的 Agent **从「本机脚本」推进到「可被调用的服务」**。

| 形态 | 谁调用 | 典型入口 |
|------|--------|----------|
| CLI | 你自己 | `python3 main.py` |
| HTTP API | 前端 / 其他服务 / 自动化 | `GET /health`、`POST /chat` |

前端类比：你以前写组件；今天开始写「给组件用的后端接口」。

## 2. FastAPI 最小心智模型

```text
create_app()
  ├─ FastAPI(title, version, description)   # 应用元数据 → 会出现在 /docs
  ├─ @app.get("/")                          # 路由 = 路径 + 方法
  └─ @app.get("/health")                    # 返回 dict → 自动变 JSON
```

关键点：

1. **函数返回 dict / Pydantic 模型** → 框架帮你序列化成 JSON  
2. **类型注解不是装饰**：它驱动校验、文档、编辑器提示  
3. **`/docs` 免费送**：OpenAPI + Swagger UI，联调利器

## 3. 为什么先做 `/health`？

生产里「服务活着吗」往往比「业务聪不聪明」更先被问：

| 调用方 | 关心什么 |
|--------|----------|
| 负载均衡 / K8s | 进程是否就绪 |
| 前端启动页 | 后端是否可达 |
| 值班同学 | 版本号、时间戳，方便对日志 |

最小健康响应建议包含：

- `status`：`ok` / `degraded` / `error`
- `service`：服务名（多服务时不迷路）
- `version`：版本（排查「发了哪个包」）
- `utc_now`：服务端时间（时钟漂移一眼可见）

## 4. 本地怎么测？两种姿势

| 姿势 | 命令 | 适合 |
|------|------|------|
| 离线 Demo / 单测 | `TestClient(app)` / `pytest` | 日常开发（今天主推） |
| 真起服务 | `uvicorn app:app --reload` | 看 `/docs`、给前端联调 |

`TestClient` 走 ASGI 内存通道，**不占端口、不碰外网**——和前端用 MSW / mock server 测组件是同一类思路。

## 5. 和前端概念对照

| 前端 | FastAPI |
|------|---------|
| `app.get('/api/health')`（Express） | `@app.get("/health")` |
| `res.json({...})` | `return {...}` |
| Swagger / Apifox | 自带 `/docs`、`/redoc` |
| `fetch` 超时 | 后续 Week 18：超时 / 取消 / 限流 |

## 6. 今日一句话

> 先让服务「可发现、可探活」，再谈 Chat 与 Agent Loop——工程化从 Hello + Health 开始。

## 7. 明日预告

Day 82：设计 `POST /chat`——请求体、响应体、错误形状，为接 Agent 铺路。

---

## 延伸（可选）

- FastAPI 文档：First Steps / Path Operation Configuration  
- 回忆 Day 9：密钥仍只进环境变量；API 进程同样不要硬编码 Key
