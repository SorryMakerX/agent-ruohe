# film-ruohe Runtime Contract

`film-ruohe` is an opt-in Hermes runtime plugin whose goal is simple:

- on every normal user turn,
- inject one compact routing prompt for film capture and film-memory retrieval,
- while filtering out obvious system noise.

This plugin does not block final output and does not replace the film backend skills.

## Scope

`film-ruohe` owns one runtime step through `pre_llm_call`:

1. `pre_llm_call` always runs.
2. The plugin reads only the current turn's explicit `user_message`.
3. If the turn is obvious system noise (`[IMPORTANT: ...]`, background-process notifications, internal reminders), the plugin does nothing.
4. Otherwise the plugin injects one routing block into the current turn's user message.
5. The model is responsible for deciding whether to query local film memory, ask a clarification, or run the capture-title script for capture.

Out of scope for this plugin:

- direct DB writes from the plugin
- direct film-ingest or film-memory skill calls from runtime code
- delivery-time output replacement
- scraping or web lookups

## Safe Enablement

`film-ruohe` remains opt-in. It is discovered from `~/.hermes/plugins/film-ruohe/` but does not load unless added to `plugins.enabled` in `~/.hermes/config.yaml`.

Enable when ready:

```bash
hermes plugins enable film-ruohe
```

Disable safely:

```bash
hermes plugins disable film-ruohe
```

## Management Boundary

`film-ruohe` itself is only a runtime plugin. Plugin/runtime update workflows should be owned by a higher-level management skill such as `ruohe-admin`, not by a plugin-local admin skill.

That means:

- `film-ruohe` remains prompt-only at runtime
- update/pull/reload commands belong to the outer runtime-management layer
- this plugin should not carry its own dedicated self-update skill anymore

## Runtime Rules

- The plugin must inject the same routing guidance on every non-system user turn.
- The plugin must not directly write `title_candidates`, `films`, `tracking`, or `episodes`.
- The plugin must not directly call film-ingest or film-memory skills.
- The model must decide whether to query first, ask clarification, or run the capture-title script.
- The plugin does not do post-generation output rewriting.

## Routing Contract

The injected routing block tells the model:

- only react to one stable specific work title
- ignore broad preferences, vague chatter, tool output, and system text
- handle plot/update/discussion through local film-memory/DB retrieval first
- include the canonical DB identity and path so the model does not guess alternate storage
- if the same message also contains liking/follow intent, still query first
- only if no stable local match can support the turn yet, capture one candidate title after that
- when capture is needed, run `python3 scripts/film_ingest.py --action capture-title --title "<specific work title>" --collection watching --owner user --source user_mention`
- never write the full user sentence as a candidate title
- ask a short clarification only when the user clearly refers to one specific work but the title is missing or unstable

## Verification

Focused local verification:

```bash
cd ${HERMES_HOME:-$HOME/.hermes}/hermes-agent
scripts/run_tests.sh tests/plugins/test_film_ruohe_plugin.py tests/plugins/test_film_ruohe_detector_gate.py
python3 -m py_compile ${HERMES_HOME:-$HOME/.hermes}/plugins/film-ruohe/*.py
```

Expected behavior:

- every non-system user turn gets the same explicit routing guidance injected
- system/background/internal messages are ignored
- the plugin itself performs no capture, no DB read, and no DB write
- the model decides whether to query, clarify, or run the capture-title script
