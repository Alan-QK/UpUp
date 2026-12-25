# Day 81｜FastAPI 入门

> 日期：2026-12-25（周五）  
> Phase 5 / Week 17 · 学习日序号：**D81 / 120**  
> 建议时长：**75 分钟**（概念 25 + Coding 45 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清为什么要把 Agent **服务化**（HTTP API），而不是只停在 CLI
2. 用 FastAPI 搭起最小应用：`GET /`（Hello）+ `GET /health`（健康检查）
3. 用 `TestClient` 离线测接口（不必先起长驻进程）
4. 把前端熟悉的「路由 / 响应 JSON / OpenAPI 文档」映射到 Python 后端

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-05-engineering.md`](../../curriculum/phases/phase-05-engineering.md)（Week 17 · D81）
2. 今日笔记：[`notes.md`](./notes.md)
3. 可选：FastAPI 官方「First Steps」（扫一眼即可）

重点抓住三件事：

- **服务化 = 产品边界**：CLI 给自己用；API 给前端 / 其他服务调用
- **健康检查先于业务**：部署、探活、排障都从 `/health` 开始
- **前端迁移**：FastAPI 路由 ≈ 后端 Express/Koa；`/docs` ≈ 自带 Swagger

---

## Coding 练习（45 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
```

> `httpx` 是 FastAPI `TestClient` 的依赖；练习本身**不**调用外网与真实 LLM。

### 任务

1. 完成 `exercise/health.py` 中的 `build_health_payload`
2. 完成 `exercise/app.py` 中的 `create_app`（注册 `/` 与 `/health`）
3. `main.py` **已给齐**，阅读即可
4. 跑通测试：

```bash
cd daily/2026-12-25/exercise
python3 -m pytest -q
```

5. 手工试跑：

```bash
python3 main.py demo
python3 main.py routes
# 可选：真正起服务（另开终端）
python3 main.py serve
# 然后浏览器打开 http://127.0.0.1:8000/docs
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无外网）
- [ ] `GET /` 返回含 `message` / `service` / `docs` 的 JSON
- [ ] `GET /health` 返回 `status=ok`，并含 `service` / `version` / `utc_now`
- [ ] `create_app()` 的 `title` / `version` 与常量一致
- [ ] OpenAPI paths 包含 `/` 与 `/health`

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能解释：Agent CLI 与 Agent API 各自适合什么场景
- [ ] 我知道 `/health` 给谁用（编排 / K8s / 负载均衡探活）
- [ ] 我能用一句话说明：`TestClient` 为什么测接口不需要真起端口
- [ ] 我已知明天 Day 82：设计 `POST /chat`

---

## 本周预告（Week 17 · API 服务化）

| Day | 主题 |
|-----|------|
| 81 | FastAPI 入门（今天） |
| 82 | Chat 接口设计 |
| 83 | SSE 流式响应 |
| 84 | 会话 ID 与存储 |
| 85 | 周挑战：完善 OpenAPI |
