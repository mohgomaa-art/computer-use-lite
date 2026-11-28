# Preregistered Benchmark Protocol — CUL 0.2 Default Rematch (`2026-11-28-cul02-rematch`)

- **Protocol Status:** FROZEN PRIOR TO ANY LIVE MODEL RUN (PILOT OR SCORED)
- **Date:** 2026-11-28 (Africa/Cairo)
- **Target Branch / Commit (`armC`):** `feat/cul-0.2-phase3` @ `333c25785669bddf9624e9bb45a84b9783784be4` (`333c257`, DEFAULT build only — `CUL_ENABLE_REPLAY`, `CUL_ENABLE_CRAWLER`, `CUL_ENABLE_JS_QUERY`, `CUL_ENABLE_RUN_JS`, `CUL_ENABLE_VERBS`, and `CUL_EXPOSE_LEGACY_DISCOVER` all OFF)
- **Same-Session Historical Build Control (`armB`):** Commit `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6` (`fdc92d9`)
- **Playwright MCP Package (`armA`):** `@playwright/mcp@0.0.86`
- **Random Seed (task/arm/rep order):** `2040777688`
- **Protocol Adaptation Note (User-Approved vs `2026-11-28-hardened`):** Reduced from 5 arms (`180` runs) to **3 arms (`armA`, `armB`, `armC`, `108` scored runs = `12` tasks × `3` arms × `3` reps)** without inflating repetitions and without enabling `CUL_EXPOSE_LEGACY_DISCOVER`, because CUL 0.2 removed `discover()` by default (`armD` is obsolete and asserts `discover`) and made `act_batch` default in `armC` (`armE` merged into default).

---

## 1. Driver, Model, and Isolation

- **CLI Driver:** `codex-cli 0.166.0` (native `codex.exe` with stdin prompt delivery `"-"`, Windows 11).
- **Requested Model:** `gpt-6.1-sol` via configured OpenAI-compatible Responses API provider (`model_provider = "OpenAI"`, `wire_api = "responses"`, `requires_openai_auth = false`, `model_reasoning_effort = "high"`). Keeping `gpt-6.1-sol` yields zero model confound vs `2026-11-28-hardened`.
- **Per-Run Isolation & Guard:** Identical to `2026-11-28-hardened` (`CODEX_HOME` isolated per arm, single arm MCP server only, `--dangerously-bypass-approvals-and-sandbox`, `codex mcp list` check, immediate process-tree abort on any non-allowlisted or desktop tool call).

---

## 2. Arms (3 Arms, Reported Separately — Never Merged)

| Arm ID | Engine / Package | Configuration & MCP Tool Surface |
|---|---|---|
| `armA` | `@playwright/mcp@0.0.86` | `npx --yes @playwright/mcp@0.0.86 --cdp-endpoint=http://127.0.0.1:<port> --viewport-size=1280x720` (25 Playwright MCP tools). |
| `armB` | CUL `fdc92d9` (old build) | `PYTHONPATH=<old_worktree>/src`, `CUL_MCP_BROWSER_ONLY=1`, `CUL_MCP_ALLOW_PRIVATE_URLS=1`, pre-attached CDP page, 11 browser-only CUL tools. |
| `armC` | CUL `333c257` (`0.2` DEFAULT) | `PYTHONPATH=<repo>/src`, unmodified `build_server(mgr)` with all opt-in/legacy env vars unset (`17` default tools; `list_desktop_windows` and `open_desktop` blocked by runner guard leaving `15` allowed browser tools), `CUL_MCP_ALLOW_PRIVATE_URLS=1`, pre-attached CDP page. |

---

## 3. Tasks, Prompt Wording, Limits, and Randomized Schedule

- **Fixtures:** All 12 browser tasks (`b01_order_form` through `b12_opaque_canvas_click`) from `benchmarks/agent_tasks.py` (SHA-256 `86f860b6f781980b9e3cd5e320041dc36256c6691683b412dfc8f621ac15fe89`), unchanged.
- **Deterministic Verifiers:** `_evaluate_task(spec, http_srv, page=page)` in `benchmarks/bench_agent_20tasks.py`, unchanged.
- **Prompt Wording:** Byte-for-byte identical to `2026-11-28-hardened`.
- **Limits:** `MAX_STEPS = 30`, `TIMEOUT_S = 180`, `SPEND_CAP_USD = 35.0`.
- **Schedule Generation (`seed = 2040777688`):** `12` tasks × `3` arms (`armA`, `armB`, `armC`) × `3` reps = **`108` scheduled runs**, shuffled once with `random.Random(2040777688).shuffle(schedule)` and frozen in `SCHEDULE.json`.
- **Crash / Retry Policy:** Identical to `2026-11-28-hardened` (at most 1 retry for a verified infrastructure crash; every retry logged in `raw/benchmark_log.jsonl`).

---

## 4. Pilot Gate, Primary Metrics, and Reporting Rules

- **Pilot Phase (6 runs, excluded from scored dataset):** `b01_order_form` and `b04_dynamic_drawer` × `3` arms (`armA`, `armB`, `armC`) × `1` rep; verifies clean execution, `17`-tool default `armC` manifest, zero privacy leaks, and projected total cost `<= $35.00 USD`.
- **Primary / Secondary Metrics:** Median tokens per task is the primary efficiency metric (`total_tokens` from `turn.completed` and per-turn rollout logs); success rate (`36/36` Wilson CI) and measured `/v1/usage` USD cost are secondary. Wall time is reported alongside explicit disclosure that third-party API provider latency confounds wall time.
- **Cross-Benchmark Comparison Rule:** Compare `armC` directly against within-session `armA` and `armB` first; any delta-of-deltas vs the earlier 180-run `2026-11-28-hardened` benchmark (`1f3976f` vs `333c257`) is separated and labeled indicative only.
- **Evidence Tagging:** Tag every claim `[VERIFIED]` (measured in this run), `[FROM OLD BENCHMARK]`, or `[NOT VERIFIED]`.
