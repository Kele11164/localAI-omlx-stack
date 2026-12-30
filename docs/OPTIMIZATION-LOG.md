# Optimization log · 可回溯优化台账

每次优化一个独立提交 + 一个独立 Git tag，改完即推送；失败或体验退化时按 tag 一键回滚：

```bash
git revert <tag>        # 撤销某次优化（保留历史）
git checkout <tag> -- . # 或临时回到该版本文件
```

| # | Tag | 主题 | 核心文件 | 验证 |
|---:|---|---|---|---|
| 01 | `opt-01-priority-queue` | 网关优先级队列：交互 foreground / 脚本 normal / 评测 background；background 只占一半并发配额；等待超过 60s 逐步老化（最高 +2.5）防饿死 | `gateway/omlx_gateway.py`, `tools/test_gateway_priority.py`, `start-omlx.sh`, `env.sh` | 5 个调度单测通过；重启网关后 `/__gateway/status` 暴露 `background_caps` 与 `waiting_detail` |
