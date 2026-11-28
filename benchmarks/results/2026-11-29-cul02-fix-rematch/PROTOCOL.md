# Frozen Rematch Protocol (`2026-11-29-cul02-fix-rematch`)

## 1. Objective & Scope
Paired controlled benchmark comparing Computer Use Lite `feat/cul02-session-id-efficiency` (Part A first-observation image delivery fix + Part B inline `session_id`/`active_session_ids` efficiency changes, default flags only) against `@playwright/mcp@0.0.86` and historical baseline `fdc92d9`.

## 2. Arms (`3` Arms × `12` Browser Tasks × `3` Reps = `108` Scored + `6` Pilot)
- **`armA`**: `@playwright/mcp@0.0.86` (`--viewport-size=1280x720`, attached to harness Chromium CDP endpoint).
- **`armB`**: Computer Use Lite baseline `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6` (`CUL_MCP_BROWSER_ONLY=1`, pre-attached CDP session).
- **`armC`**: Computer Use Lite post-fix+efficiency `6cbc837d1f98b2e6cfade14f1ded5acefc3d533a` (default build: `CUL_ENABLE_REPLAY=0`, `CUL_ENABLE_CRAWLER=0`, `CUL_ENABLE_JS_QUERY=0`, `CUL_ENABLE_RUN_JS=0`, `CUL_ENABLE_VERBS=0`, `CUL_EXPOSE_LEGACY_DISCOVER=0`).

## 3. Fixed Task Set, Harness & Model Controls
- **Model & CLI**: `gpt-6.1-sol` via `codex-cli 0.166.0` (`model_reasoning_effort="high"`, `sandbox_mode="danger-full-access"`, `approval_policy="never"`, zero shell/other tools permitted; identical prompt template).
- **Tasks (`12` local deterministic HTML fixtures from `benchmarks/agent_tasks.py`)**:
  `b01_order_form`, `b02_password_redaction`, `b03_scrolled_target`, `b04_dynamic_drawer`, `b05_modal_occlusion`, `b06_custom_div_switch`, `b07_open_shadow_dom`, `b08_closed_shadow_dom`, `b09_cross_origin_oopif`, `b10_hover_reveal_menu`, `b11_dense_90_grid_filter`, `b12_opaque_canvas_click`.
- **Schedule & Limits**: Randomized schedule in `SCHEDULE.json` (`seed=2040777688`, `max_steps=30`, `timeout_s=180`, `viewport=1280x720`, `headless=true`).
- **Pilot Gate (`6` runs)**: `b01_order_form` + `b04_dynamic_drawer` × `1` rep × `3` arms.
- **Spend Cap (`USD`)**: `$25.00` proposed hard cap (projected `~$14.63` from `2026-11-28-cul02-rematch` actual spend `$14.6340`: `$0.6541` pilot + `$13.9799` scored). Paid execution requires explicit user budget approval before `--mode pilot` or `--mode scored`.

## 4. Reporting & Fairness Invariants
- Never modify source code, task fixtures, or oracle logic during execution.
- Tag every claim with evidence provenance (`VERIFIED`, `FROM OLD BENCHMARK`, `NOT VERIFIED`).
- Record any `armA` `browser_run_code_unsafe` usage vs `armC` `CUL_ENABLE_RUN_JS=0` as an explicit fairness caveat.
- Report wall time as confounded by provider API latency; keep median total tokens per task, paired bootstrap CI, and task success rate as primary endpoints.
