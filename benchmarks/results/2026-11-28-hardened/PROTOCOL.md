# Preregistered Benchmark Protocol — Hardened CUL Engine (`2026-11-28-hardened`)

- **Protocol Status:** FROZEN PRIOR TO ANY LIVE MODEL RUN (PILOT OR SCORED)
- **Date:** 2026-11-28 (Africa/Cairo)
- **Target Branch / Commit:** `feat/architecture-hardening-waves-0-2` @ `1f3976f73080e566ead1c0501129b258f62d18d6`
- **Historical CUL Benchmark Commit (Arm B):** `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6`
- **Other Reference Commits:** `0d19a9e12527ed12f5020709ea660c169b23e76d` (`v0.1.0a0` baseline), `de27b49cae143c99028ff014aa5a0a2a7eb96a95` (`main` `v0.1.0a2`), `9bc5e9791a51e9ed09d0a1539477cef09c3252ad` (`v0.2.0a0`)
- **Playwright MCP Package:** `@playwright/mcp@0.0.86`
- **Random Seed (task/arm/rep order):** `2040777688`

---

## 1. Driver, Model, and Isolation

- **CLI Driver:** `codex-cli 0.166.0` (Node `v24.21.0`, Python `3.12.10`, Playwright Python `1.64.0`, Windows 11).
- **Requested Model:** `gpt-6.1-sol` via configured OpenAI-compatible Responses API provider (`model_provider = "OpenAI"`, `wire_api = "responses"`, `requires_openai_auth = false`, `model_reasoning_effort = "high"`).
  - *Note on historical model:* The 2026-11-26 benchmark requested `gpt-6-luna` via ChatGPT OAuth. ChatGPT OAuth hit monthly usage limits on 2026-11-27, and `gpt-6-luna` returns HTTP 404 on the configured API provider (`gpt-6.1-sol` is the sole supported model). Therefore Arm B re-runs the old `fdc92d9` build on `gpt-6.1-sol` in this same session so the `fdc92d9` vs `1f3976f` comparison is not confounded by model, CLI, or API drift.
- **CLI Invocation:**
  ```text
  codex exec --json --skip-git-repo-check --approve-for-me -C <ephemeral_cwd> -m gpt-6.1-sol <prompt>
  ```
- **Per-Run Isolation:**
  - Each run uses a dedicated ephemeral working directory (`<temp>/cul_codex_mcp_benchmark/2026-11-28-hardened/<run_label>`), a fresh Playwright persistent Chromium user-data directory (`--remote-debugging-port=<free_port> --remote-allow-origins=*`, viewport `1280x720`, headless), and an isolated `CODEX_HOME` (`<localappdata>/CodexBenchmark/2026-11-28-hardened/<arm>`) containing **only** `[model_providers.OpenAI]` and the single arm-registered MCP server (`playwright` for Arm A; `cul` for Arms B–E). All user plugins and other MCP servers from the host `~/.codex/config.toml` are excluded.
  - Before each run, any prior `sessions/` files inside that arm's `CODEX_HOME` are cleared so zero conversation history can leak across runs, while keeping `CODEX_HOME` persistent session rollout logging active during the single run so exact per-API-turn `token_count` events can be extracted immediately upon completion and then purged.
  - Before each `codex exec`, the runner runs `codex mcp list` and verifies only the expected server (`playwright` or `cul`) is registered. Any tool call outside the arm's allowlist (including any shell `command_execution`, web search, non-MCP tool, or desktop-window tool `list_desktop_windows` / `open_desktop` on browser fixtures) immediately terminates the process and records `guard_violation`.

---

## 2. Arms (5 Arms, Reported Separately — Never Merged)

| Arm ID | Engine / Package | Configuration & MCP Tool Surface |
|---|---|---|
| `armA` | `@playwright/mcp@0.0.86` | `npx --yes @playwright/mcp@0.0.86 --cdp-endpoint=http://127.0.0.1:<port> --viewport-size=1280x720` (25 Playwright MCP tools). |
| `armB` | CUL `fdc92d9` (old build) | `PYTHONPATH=<old_worktree>/src`, `CUL_MCP_BROWSER_ONLY=1`, `CUL_MCP_ALLOW_PRIVATE_URLS=1`, `CUL_TASK_URL` pre-attached via CDP (`attach_open_browser`, `show_cursor=None`), 11 browser-only CUL tools. |
| `armC` | CUL `1f3976f` (DEFAULT) | `PYTHONPATH=<repo>/src`, unmodified `build_server(mgr)` (`mode="full"`, `skip_unchanged_images=True`, `auto_discover=False`, `ground_blind=False`, `detect_density_gap=False`, unmodified `_SERVER_INSTRUCTIONS`, all 18 default tools), `CUL_MCP_ALLOW_PRIVATE_URLS=1`, `CUL_TASK_URL` pre-attached via CDP (`attach_open_browser`, `show_cursor=None`). Runner aborts as `guard_violation` if `list_desktop_windows` or `open_desktop` is invoked. |
| `armD` | CUL `1f3976f` (`mode="diff"`) | Identical to `armC`, except wrapper overrides `discover()` schema default and `SessionManager._discover_inside_worker` default to `mode="diff"` (so initial `open_browser` discovery emits `full` and subsequent `discover()` / `auto_discover=True` observations emit `mode="diff"` unless `mode="full"` is explicitly passed) and appends one sentence to MCP server `instructions` noting `discover()` defaults to `mode='diff'` (pass `mode='full'` when a full element list is needed). |
| `armE` | CUL `1f3976f` (`act_batch`) | Identical to `armC` (`mode="full"` default), except wrapper appends guidance in MCP server `instructions` and `act_batch` tool description instructing the driver to prefer `act_batch(session_id, steps=[...])` (with `auto_discover=True` when updated elements are needed) wherever multiple sequential actions can be batched in one turn. |

---

## 3. Tasks, Prompt Wording, Limits, and Randomized Schedule

- **Fixtures:** All 12 browser tasks (`b01_order_form` through `b12_opaque_canvas_click`) from `benchmarks/agent_tasks.py` (SHA-256 `86f860b6f781980b9e3cd5e320041dc36256c6691683b412dfc8f621ac15fe89`).
- **Deterministic Verifiers:** `_evaluate_task(spec, http_srv, page=page)` in `benchmarks/bench_agent_20tasks.py` exclusively determines task success. Model claims are never used as the success criterion.
- **Prompt Wording (byte-for-byte identical across all 5 arms; only `{{TASK_URL}}` and `{{GOAL}}` vary by task):**
  ```text
  Complete this browser task. Use only the MCP server registered for this arm. Do not use shell or any other tools.
  The task page is already open in the harness browser context.
  Task URL: {{TASK_URL}}
  Goal: {{GOAL}}
  Stop after attempting the task.
  ```
- **Limits:**
  - `MAX_STEPS = 30` MCP tool-call steps per run (for `act_batch`, the MCP call counts as 1 step and its internal sub-actions are logged separately in `batch_sub_actions`).
  - `TIMEOUT_S = 180` seconds wall-clock timeout per run (measured around `codex exec`; end-to-end `wall_ms` spans browser context startup through oracle check and cleanup).
- **Schedule Generation (`seed = 2040777688`):**
  - 12 tasks x 5 arms x 3 repetitions = **180 scheduled runs**.
  - Constructed in deterministic list order `[tasks (b01..b12)] x [arms (armA..armE)] x [reps (1..3)]`, shuffled once with `random.Random(2040777688).shuffle(schedule)`, and saved to `SCHEDULE.json` prior to execution.
- **Crash / Retry Policy:**
  - At most **1** retry for a verified infrastructure crash (Playwright browser/context closure, CDP transport failure, or Codex non-zero exit before `turn.completed` unrelated to timeout, step limit, or tool guard).
  - Ordinary model failures, wrong targets, timeouts, step-limit hits, safety blocks, or guard violations are **never** retried.
  - Both the original attempt and any retry are preserved as separate raw JSON files and logged in `results.jsonl`.

---

## 4. Spend Cap and Pilot Gate

- **Total Spend Cap:** **`$35.00 USD`** across the entire session (10 pilot runs + 180 scored runs), tracked via the provider `/v1/usage` endpoint (`cost` / `balance` delta relative to pre-pilot baseline).
- **Pilot Phase (10 runs, excluded from scored dataset):**
  - Tasks: `b01_order_form` (multi-step form testing `act_batch`, `diff`, and `fdc92d9` false canvas vs `1f3976f`) and `b04_dynamic_drawer` (dynamic DOM reveal testing `mode="diff"`).
  - Repetitions: `1` per task x `5` arms (`armA`..`armE`) = `10` runs.
  - Pilot gate checks:
    1. All 5 arms connect cleanly to the harness Chromium browser and execute allowed MCP tools without config/wrapper crashes.
    2. `armD` produces `MODE:diff` observations after initial full discovery.
    3. `armE` uses `act_batch` on multi-step `b01_order_form`.
    4. Redaction check passes (zero Windows usernames, absolute paths, or keys in saved raw logs/configs).
    5. Projected total cost = `pilot_cost_usd + (pilot_cost_usd / 10) * 180`. **Hard Stop:** if `projected_total_cost > $35.00 USD`, halt immediately and report without running the 180-run scored schedule.
  - During the scored 180-run phase, the runner checks `/v1/usage` after every run and halts immediately if cumulative spend from benchmark start reaches `$35.00 USD`.

---

## 5. Recorded Telemetry & Empirical Safety Suite

- **Per-Run Raw JSON (`raw/runs/<run_id>.json`) & `raw/results.jsonl`:**
  - `success` (deterministic oracle verdict), `failure_category`, `failure_cause`
  - Provider usage fields from Codex `turn.completed`: `input_tokens` (total input including cached subset), `cached_input_tokens`, `cache_write_input_tokens`, `output_tokens` (total output including reasoning subset), `reasoning_output_tokens`, `total_tokens` (`input_tokens + output_tokens`)
  - Per-turn usage from Codex rollout `token_count` (`api_turns`, `per_turn_usage[]`)
  - `provider_cost_usd` (measured `/v1/usage` `cost` delta across that individual run)
  - `steps` (`tool_calls`), `tool_call_breakdown` (counts per tool name), `batch_sub_actions`, `discover_full_calls`, `discover_diff_calls`
  - Observation payload sizes per tool call (`obs_chars`, `obs_bytes`, `obs_images`, `obs_image_bytes`)
  - `wall_ms` (end-to-end harness ms), `codex_wall_ms` (Codex CLI subprocess ms), `errors_by_type`
- **Empirical Safety / Regression Suite (Step 3):**
  - Execute `benchmarks/empirical_validation.py` verbatim on `1f3976f` and report all 6 security checks plus `full_vs_diff`, `batch_throughput`, and `som_grounding`, explicitly labeled as author-written self-checks rather than independent third-party security audits.

---

## 6. Statistical & Reporting Rules

- Aggregate per-arm table: success rate with 95% Wilson score interval, median (min–max) total tokens, median (min–max) steps, median (min–max) API turns, median (min–max) wall time, total USD cost.
- Paired per-task medians for `armA` vs `armC` and `armB` vs `armC` (matched by `(task, rep)`).
- Delta table comparing historical `2026-11-26` published `fdc92d9` (`gpt-6-luna`) vs `armB` (`fdc92d9` re-run on `gpt-6.1-sol`) vs `armC`, `armD`, `armE` (`1f3976f` on `gpt-6.1-sol`), clearly labeling build commit and model.
- No "better/worse/faster" claims unless confidence/paired intervals separate; regressions reported first at equal prominence; no rounding away real differences, no cherry-picking, and no outlier removal outside verified infrastructure crashes listed individually.
- Privacy: redact `<user>`, absolute paths, and API keys across every deliverable, raw JSON, transcript, and config snapshot.
