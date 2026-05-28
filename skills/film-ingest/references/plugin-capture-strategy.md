# film-ruohe 插件捕获策略

## 当前链路

```
用户消息
  │
  ▼
_is_system_message()          ← 只拦截明显的 system noise
  │
  ├─ 命中                      → plugin 不注入任何影视提示
  └─ 未命中                    → 注入固定 routing prompt
                                  │
                                  ▼
                              主模型自行判断
                                  │
                                  ├─ 剧情 / 更新 / 讨论 → 先回忆 / 查本地影视记忆
                                  ├─ 标题不稳定         → 短澄清
                                  └─ 需要捕捉           → 调用 film-ingest，且只传稳定具体片名
```

## 设计原则

### 插件只做 prompt-only 路由，不做执行
`film-ruohe` 当前 runtime 不再负责分类、提取、写库，也不直接调用 `film-ingest` / `film-memory`。
它只在正常用户回合注入一段轻量提示，把“先回忆，后决定是否捕捉”的顺序交给主模型。

### 不把整句用户原话当成候选标题
用户原话可能包含情绪、评价、追问或系统噪声。当前 contract 明确要求：

- 不把整句原话直接写入 `title_candidates`
- 若需要捕捉，只传稳定、具体、单一的作品名
- 若标题不稳定，则短澄清，不硬写候选

### system noise 在插件入口就拦截
`_is_system_message()` 只负责拦截 cron/system/internal 噪声（如 `[IMPORTANT:`、`Background process`、`Review the conversation above` 等）。
命中后 plugin 直接跳过，不注入影视路由提示。

## 与 film-ingest 的边界

- `film-ruohe` 不直接写 `title_candidates`
- `film-ruohe` 不直接调用 ingest helper
- `film-ingest` 仍负责后续 candidate staging、去噪、promotion、tracking 等确定性执行链路
- film-ingest 的去噪能力仍然重要，但它处理的是已进入 ingest 流程的候选，不应再把当前 runtime plugin 描述成“整句 raw 直传写库”

## 相关文件
- `~/.hermes/plugins/film-ruohe/detector.py` — `_is_system_message()` system-noise 过滤
- `~/.hermes/plugins/film-ruohe/guard.py` — `pre_llm_call` 注入固定 routing prompt
- `~/.hermes/plugins/film-ruohe/README.md` — 当前 prompt-only runtime contract
