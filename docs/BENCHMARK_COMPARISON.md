# Computer Use Lite — Benchmark Comparison (`v0.2.0a0`)

> [!IMPORTANT]
> **Comparison Boundary:** Sections 1–2 now present the frozen **`180`-run hardened semantic-vs-semantic browser MCP benchmark (`2026-11-28-hardened`)** ([`analysis_summary.json`](../benchmarks/results/2026-11-28-hardened/analysis_summary.json), [`REPORT.md`](../benchmarks/results/2026-11-28-hardened/REPORT.md)), comparing `@playwright/mcp@0.0.86`, same-session historical `fdc92d9`, and `1f3976f` (`default`, `mode="diff"`, `act_batch`) — NOT Native OpenAI Computer Use (`@oai/sky`). Sections 3–6 preserve `post-fix-v1` & historical desktop status rendered from [../research_archive/benchmark_publication/benchmark_data.json](../research_archive/benchmark_publication/benchmark_data.json).

---

## 1. Hardened Browser Agent Benchmark (`180` Runs — `2026-11-28-hardened`)

### FIG-01 — Browser Task Success Rate
![FIG-01 Browser Task Success Rate](assets/benchmarks/fig-01-browser-success.svg)

- **TSX Source:** [`Fig01BrowserSuccess.tsx`](../research_visuals/benchmark_report/src/figures/Fig01BrowserSuccess.tsx) · **PNG Preview:** [`fig-01-browser-success.png`](assets/benchmarks/fig-01-browser-success.png) · **Methodology:** [BENCHMARK_METHODOLOGY.md](BENCHMARK_METHODOLOGY.md)
- All 5 arms achieved **`36/36` (`100.00%`, 95% Wilson CI `[90.36%, 100.00%]`)** on `gpt-6.1-sol` (`0` crashes, `0` retries). `armA` used `browser_run_code_unsafe` (`12` calls) and `browser_take_screenshot` (`5` calls); `9/9` `armC`–`armE` runs on `b01_order_form` hit `SafetyPolicy` unconfirmed `"Place Order"` interception and recovered cleanly in `+1` turn. Historical `2026-11-26` `gpt-6-luna` scored `31/36` (`armA`) vs `36/36` (`fdc92d9`).

### FIG-02 — Median End-to-End Task Wall Time
![FIG-02 Median End-to-End Task Wall Time](assets/benchmarks/fig-02-wall-time.svg)

- **TSX Source:** [`Fig02WallTime.tsx`](../research_visuals/benchmark_report/src/figures/Fig02WallTime.tsx) · **PNG Preview:** [`fig-02-wall-time.png`](assets/benchmarks/fig-02-wall-time.png)
- Lower wall time is faster. **Regressions vs `armA`:** `armC` (`42,952.63 ms`, `+30.47%`), `armD` (`49,742.87 ms`, `+51.09%`), and `armE` (`44,834.12 ms`, `+36.18%`) all separated slower than `@playwright/mcp@0.0.86` (`32,922.08 ms`). Differences vs same-session old `fdc92d9` (`armB`, `46,032.97 ms`) did not separate on 95% paired CI.

### FIG-03 — Median Total Conversation Tokens
![FIG-03 Median Total Conversation Tokens](assets/benchmarks/fig-03-token-estimates.svg)

- **TSX Source:** [`Fig03TokenEstimates.tsx`](../research_visuals/benchmark_report/src/figures/Fig03TokenEstimates.tsx) · **PNG Preview:** [`fig-03-token-estimates.png`](assets/benchmarks/fig-03-token-estimates.png)
- **Regressions first:** Default `armC` consumed **`+47.80%`** more aggregate median total tokens than `armA` (`192,133.5` vs `130,000.0`; paired CI `[+33,066.0, +79,523.5]` separates, `7W/29L`), driven by `list_sessions()` (`36/36`), `b01` safety retries (`9/9`), `armA`'s `browser_run_code_unsafe` shortcuts (`12`x), and a bimodal Turn-1 relay cache regime (`low <25k` vs `high >=25k`).
- **Hardening savings vs same-session `armB` (`233,517.5` med):** **`armE`** (`157,116.5`, **`-32.72%`**, CI `[-90,632.0, -33,605.0]`) and **`armD`** (`177,873.5`, **`-23.83%`**, CI `[-69,431.0, -28,022.0]`) separated cleanly below `armB`, while `armC` (`-17.72%`, CI `[-71,332.0, +2,567.0]`) did not separate.

### FIG-04 — Median Agent Tool Steps & API Turns
![FIG-04 Median Agent Tool Steps and API Turns](assets/benchmarks/fig-04-interaction-steps.svg)

- **TSX Source:** [`Fig04InteractionSteps.tsx`](../research_visuals/benchmark_report/src/figures/Fig04InteractionSteps.tsx) · **PNG Preview:** [`fig-04-interaction-steps.png`](assets/benchmarks/fig-04-interaction-steps.png)
- `armC` executed **`3.0` median steps / `5.0` API turns** (`128` steps / `200` turns) vs `armA` **`2.5` steps / `4.0` turns** (`90` / `159`), `armB` **`4.0` / `6.0`** (`159` / `226`), `armD` **`3.5` / `5.5`** (`138` / `210`, max `11`/`13` on `b03_3`), and `armE` **`3.0` / `5.0`** (`123` / `195` with `36` batched sub-actions across `12/36` runs).

### Summary Table (`N = 36` Scored Runs per Arm)

| Arm | Engine / Mode | Success (`95%` Wilson CI) | Median Total Tokens | Steps (`Turns`) | Median Wall (`ms`) | Cost Total (`Med`) |
|---|---|---|---:|---:|---:|---:|
| `armA` | `@playwright/mcp@0.0.86` (25 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `130,000.0` | `2.5` (`4.0`) | `32,922.08` | `$4.1783` (`$0.1148`) |
| `armB` | CUL **old** `fdc92d9` (11 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `233,517.5` | `4.0` (`6.0`) | `46,032.97` | `$5.1552` (`$0.1288`) |
| `armC` | CUL **`1f3976f`** default `full` (18 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `192,133.5` | `3.0` (`5.0`) | `42,952.63` | `$4.4924` (`$0.1241`) |
| `armD` | CUL **`1f3976f`** `mode="diff"` default | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `177,873.5` | `3.5` (`5.5`) | `49,742.87` | `$4.6597` (`$0.1257`) |
| `armE` | CUL **`1f3976f`** `act_batch` guidance | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `157,116.5` | `3.0` (`5.0`) | `44,834.12` | `$4.4605` (`$0.1263`) |

---

## 2. Observation Images Sent & False DOM PNG Elimination (`FIG-05`)

![FIG-05 Observation Images Sent and False DOM PNG Elimination](assets/benchmarks/fig-05-observation-size.svg)

- **TSX Source:** [`Fig05ObservationSize.tsx`](../research_visuals/benchmark_report/src/figures/Fig05ObservationSize.tsx) · **PNG Preview:** [`fig-05-observation-size.png`](assets/benchmarks/fig-05-observation-size.png)
- Same-session old `fdc92d9` (`armB`) attached **`52` total images** (**`46` spurious `1280×720` DOM PNGs** on `b01`–`b11` + `6` on `b12`, `753,056` base64 bytes, `+23,181` max token jump). Hardened `1f3976f` (`armC`–`armE`) sent **`0` images across all `b01`–`b11` DOM runs** and imaged only canvas task `b12_opaque_canvas_click` (`4` in `armC`, `3` in `armD`, `5` in `armE`). Per-call observation medians remain separate from multi-turn provider BPE billing (where `armC` consumed `+47.80%` more tokens than `armA` due to API turn count).

---

## 3. Cross-Platform & Automated Test Coverage (`FIG-06`)

![FIG-06 Cross-Platform & Automated Test Suite](assets/benchmarks/fig-06-windows-tests.svg)

- **TSX Source:** [`Fig06WindowsTests.tsx`](../research_visuals/benchmark_report/src/figures/Fig06WindowsTests.tsx) · **PNG Preview:** [`fig-06-windows-tests.png`](assets/benchmarks/fig-06-windows-tests.png)
- Recorded on Windows 11 Pro (`10.0.26200`) at commit `a33a8f2`: **`95 passed, 0 failed, 0 skipped` in `106.93s`** (`79 passed, 16 deselected` in `87.20s` under `CUL_SKIP_DESKTOP=1 -m "not windows_desktop"`), plus verified non-Windows import on real **WSL2 `kali-linux` (`Python 3.14.7`)**. Historical baseline at `0d19a9e` passed `70/70` (`197.50s`).

---

## 4. Historical Desktop Pilot Status (`FIG-07`)

![FIG-07 Desktop Pilot Status](assets/benchmarks/fig-07-desktop-pilot-status.svg)

- **TSX Source:** [`Fig07DesktopPilotStatus.tsx`](../research_visuals/benchmark_report/src/figures/Fig07DesktopPilotStatus.tsx) · **PNG Preview:** [`fig-07-desktop-pilot-status.png`](assets/benchmarks/fig-07-desktop-pilot-status.png)
- **Status:** `CUL T1` passed `2/2` supervised runs with fixture SHA-256 checks; `CUL T2` remained **incomplete**; and the **Native vs CUL desktop comparison was never completed**. A standalone pre-pilot Native Calculator smoke check is not a comparative benchmark.

---

## 5. Post-Fix Comparative Regression & MCP Replay (`FIG-10`, `0d19a9e` vs `v0.2.0a0`)

![FIG-10 Post-Fix Verification & MCP Replay](assets/benchmarks/fig-10-post-fix-regression-mcp.svg)

- **TSX Source:** [`Fig10PostFixRegressionAndMcp.tsx`](../research_visuals/benchmark_report/src/figures/Fig10PostFixRegressionAndMcp.tsx) · **PNG Preview:** [`fig-10-post-fix-regression-mcp.png`](assets/benchmarks/fig-10-post-fix-regression-mcp.png)
- **Track A Paired Checks (`n = 32`):** Baseline `0d19a9e` passed **`2/32` (`6.25%`, 95% Wilson CI `[1.73%, 20.15%]`)**; fixed `v0.2.0a0` passed **`32/32` (`100.0%`, 95% Wilson CI `[89.28%, 100.0%]`)** (`+30` fixed wins, `0` losses, `2` ties).
- **Track B2 Deterministic Stdio MCP Replay (`n = 18` scripted tasks — NOT LLM reasoning):** Baseline `0d19a9e` passed **`12/18` (`66.67%`, failing `s01`–`s06`)**; fixed `v0.2.0a0` (`Pipe` default) passed **`18/18` (`100.0%`, median wall `2656.17 ms`)**.
- **Track B1 Live LLM Benchmarks (`codex-cli 0.166.0` / Native `@oai/sky`):** Strictly **`NOT_RUN`** — Codex CLI pre-flight hit usage quota (`returncode=1` until Dec 26, 2026); `@oai/sky`, `ollama`, and API keys are absent.

---

## 6. Engine Latency, Transport Tradeoff & Cursor `rAF` (`FIG-11`, Track C `N = 10`)

![FIG-11 Engine Latency & Transport Tradeoff](assets/benchmarks/fig-11-post-fix-engine-perf.svg)

- **TSX Source:** [`Fig11PostFixEnginePerf.tsx`](../research_visuals/benchmark_report/src/figures/Fig11PostFixEnginePerf.tsx) · **PNG Preview:** [`fig-11-post-fix-engine-perf.png`](assets/benchmarks/fig-11-post-fix-engine-perf.png)
- **Transport Tradeoff (`CUL-SEC-002`):** Switching default transport to Pipe eliminates unauthenticated localhost CDP TCP exposure while raising `dense_2500` discovery `p50` (`163.45 ms -> 367.09 ms`). Setting `CUL_MCP_DIRECT_WS=1` recovers **`152.43 ms` `p50`**, while standard forms (`9.46 ms`) and `dense_90` (`25.26 ms`) remain fast over Pipe.
- **Adaptive Hover & Cursor Overlay:** Adaptive settle cuts `hover_adaptive` `p50` **4.3x (`387.39 ms -> 90.83 ms`)**; cursor busy-delay (`350ms`) + `addScriptToEvaluateOnNewDocument` cuts rapid busy DOM rebuilds **`6 -> 1`** and navigation `eval` injection **`48,234 B -> 0 B`** at locked **`16.7 ms`** (60 FPS).
