# Computer Use Lite — Benchmark Methodology (`v0.2.0a0`)

This methodology specification documents both the frozen `180`-run hardened browser study [`2026-11-28-hardened`](../benchmarks/results/2026-11-28-hardened/PROTOCOL.md) (`FIG-01`–`FIG-05`), the historical dataset in [`research_archive/benchmark_publication/benchmark_data.json`](../research_archive/benchmark_publication/benchmark_data.json), the comparative post-fix protocol [`research/benchmarks/post-fix-v1/`](../research/benchmarks/post-fix-v1/PROTOCOL.md) (`FIG-06`–`FIG-11`), and the TSX/SVG chart suite in [`research_visuals/benchmark_report/`](../research_visuals/benchmark_report/).

---

## 1. Epistemic & Provenance Architecture

1. **Direct Machine Data Sources:** `FIG-01`–`FIG-05` import [`benchmarks/results/2026-11-28-hardened/analysis_summary.json`](../benchmarks/results/2026-11-28-hardened/analysis_summary.json) directly; `FIG-06`–`FIG-11` import [`benchmark_data.json`](../research_archive/benchmark_publication/benchmark_data.json) directly rather than hardcoding stale figures.
2. **Evidence Provenance Separation:**
   - **Historical Baseline Release (`v0.1.0a0` @ `0d19a9e`):** Preserved unmodified from initial repository baseline.
   - **Hardened Live Browser Agent Benchmark (`FIG-01`–`FIG-05`, `2026-11-28-hardened`):** Frozen protocol (`sha256: 1b8fe35ad3605b1efbe6fb25095555618581763f0faa166b33ac661862de37f9`, `180` scored runs + `10` clean pilot runs) comparing `@playwright/mcp@0.0.86` (`armA`), re-run old `fdc92d9` (`armB`), and `1f3976f` (`armC` default, `armD` `mode="diff"`, `armE` `act_batch`) on `codex-cli 0.166.0` + `gpt-6.1-sol` via third-party Responses API relay (`seed = 2040777688`).
   - **Post-Fix Comparative Suite (`FIG-06`, `FIG-09`–`FIG-11`):** Executed under frozen SHA-256 protocol `post-fix-v1` (`c60498f`) comparing preserved `0d19a9e` against fixed `a33a8f2` across Track A (`32` checks), Track B1 (`NOT_RUN`), Track B2 (`18` stdio MCP tasks), Track C (`N=10` latency/transport/rAF/RSS), and Track D (`95/95` Win11 pytest, `79` CI skip-desktop, real WSL2 `kali-linux` Python `3.14.7` import).
   - **Windows Audit & Regression Suite (`FIG-06`, `FIG-09`):** Independent audit on Windows 11 Pro (`10.0.26200`) against commit `0d19a9e`.
   - **Supervised Desktop Pilot (`FIG-07`):** Separate partial pilot (`2/2` CUL T1 passing manifests; T2 incomplete; Native comparison uncompleted).

---

## 2. Five-Arm Hardened Browser Study (`FIG-01` – `FIG-05`)

- **Isolation & Randomization:** Seed `2040777688` shuffled `180` scored runs (`12` synthetic browser tasks `b01..b12` × `3` reps × `5` arms) saved in `SCHEDULE.json`. Each run launched a fresh Playwright Chromium profile (`1280×720`) and isolated `CODEX_HOME` (`codex-cli 0.166.0`, `gpt-6.1-sol`, `model_reasoning_effort = "high"`, cap `30` steps, `180s` timeout, `0` shell calls, `0` crashes, `0` retries).
- **Mandatory Validity Disclosures:**
  1. **Not Native Computer Use:** `@playwright/mcp@0.0.86` operates on accessibility trees + `browser_run_code_unsafe` (`12` calls) + `browser_take_screenshot` (`5` calls), not pixel-only CUA.
  2. **`b11` Shared Prompt:** `b11_dense_90_grid_filter` preserves `"(use filter_query if needed)"` across all arms for parity (`benchmarks/agent_tasks.py`).
  3. **Bimodal Turn-1 Cache Regime & Relay Latency:** The OpenAI-compatible Responses API relay exhibited two distinct Turn-1 `input_tokens` clusters (`<25k` cached vs `>=25k` cold); stratified medians are preserved alongside overall paired bootstrap CIs (`10,000` resamples, `seed=2040777688`).
  4. **Same-Session `armB` Re-run:** Historical `2026-11-26` (`gpt-6-luna`, `fdc92d9`) is separated from same-session `armB` (`gpt-6.1-sol`, `fdc92d9`); `--ephemeral` `2026-11-26` `api_turns`/`provider_cost_usd` are `UNMEASURABLE`.
  5. **Empirical Self-Checks vs External Audit:** `benchmarks/empirical_validation.py` (`6/6` security checks, `full_vs_diff`, `batch_throughput`, `som_grounding`) are author-written unit/regression self-checks.

---

## 3. Observation Image Counts vs Multi-Turn Billing (`FIG-05`)

- **Direct Per-Call Measurement:** `FIG-05` counts `obs_images`, `obs_image_b64_bytes`, and `median_obs_chars` directly across all `raw/runs/*.json` MCP tool calls (`46` false `1280×720` DOM PNGs in `armB` `fdc92d9` vs `0` DOM PNGs in `1f3976f` `armC`–`armE`, `3`–`5` images on `b12_opaque_canvas_click` only).
- **Why Fewer Images != Fewer Total Tokens Alone:** Eliminating spurious PNGs prevented `+23,181`-token single-turn spikes, yet `armC` (`200` API turns) still used `+47.80%` more tokens than `armA` (`159` turns) because extra turns replay ~`28k–34k`-token prompts (`list_sessions`, `SafetyPolicy` confirmations on `b01`, and `armA`'s `browser_run_code_unsafe` calls).

---

## 4. Test Coverage & Desktop Pilot Separation (`FIG-06` & `FIG-07`)

- **Software Suite (`FIG-06`):** `pytest -v -rs -W error::pytest.PytestReturnNotNoneWarning` (`70 passed`, `197.50s` at `0d19a9e`) verifies deterministic code assertions and local UIA/CDP fixtures. It never implies VLM task completion rates or runtime absence of `FIG-09` security bugs.
- **Desktop Pilot (`FIG-07`):** Only `CUL T1` (`draft.txt` move/rename, `2/2` trials) ran under operator SHA-256 fixture checks (`T1-*.json` prepare manifests archived). `T2` remained prepared in `input.txt` without Calculator verification, and paired Native-vs-CUL runs never completed.
