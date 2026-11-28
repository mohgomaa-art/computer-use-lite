# Computer Use Lite — Benchmark Comparison (`v0.2.0a0` & `0.2` Default Rematch)

> [!IMPORTANT]
> **Comparison Boundary:** Section 0 adds the **`108`-run CUL `0.2` Default Rematch (`2026-11-28-cul02-rematch`)** ([`analysis_summary.json`](../benchmarks/results/2026-11-28-cul02-rematch/analysis_summary.json), [`REPORT.md`](../benchmarks/results/2026-11-28-cul02-rematch/REPORT.md)) testing `feat/cul-0.2-phase3` @ `333c257` (all opt-in flags OFF) against `@playwright/mcp@0.0.86` and `fdc92d9` on `gpt-6.1-sol`. Sections 1–2 preserve the prior **`180`-run hardened benchmark (`2026-11-28-hardened`)** intact, and Sections 3–6 preserve `post-fix-v1` & historical desktop status rendered from [../research_archive/benchmark_publication/benchmark_data.json](../research_archive/benchmark_publication/benchmark_data.json).

---

## 0. CUL `0.2` Default Rematch (`108` Runs — `2026-11-28-cul02-rematch`)

- **Protocol Adaptation, Spend & Confounds:** Same driver (`codex-cli 0.166.0`), model (`gpt-6.1-sol`, high reasoning — zero model swap vs Section 1), fixtures (`b01`–`b12`), and seed (`2040777688`) as `2026-11-28-hardened`, reduced from 5 arms (`180` runs) to **3 arms (`armA`, `armB`, `armC` × 12 tasks × 3 reps = `108` runs)** because CUL `0.2` removed `discover()` (`armD` obsolete) and made `act_batch` default (`armE` merged into `armC`). **Actual measured spend:** **`$13.979856` scored** + **`$0.654101` pilot** = **`$14.633955` total**. All `armC` opt-in/legacy flags (`CUL_ENABLE_REPLAY`, `CUL_ENABLE_CRAWLER`, `CUL_ENABLE_JS_QUERY`, `CUL_ENABLE_RUN_JS`, `CUL_ENABLE_VERBS`, `CUL_EXPOSE_LEGACY_DISCOVER`) were OFF. **Median tokens per task is the primary efficiency metric; wall time is confounded by slow upstream API latency.** `[VERIFIED]`
- **Verdict — Does CUL `0.2` default close the `+47.80%` token gap? NO (`[VERIFIED]`):** CUL `0.2` default (`armC`) narrowed the overall median token overhead from `+47.80%` `[FROM OLD BENCHMARK]` down to **`+21.54%` overall arm medians** (`158,371.0` vs `130,303.0`, `n=32` `turn.completed` runs; **`+17.68%` matched-pair median diff**, paired diff `+21,375.0`, 95% bootstrap CI `[+3,973.0, +35,033.0]`, `10W/22L/0T` — still statistically significant), while dropping to **`33/36` (`91.67%`)** success (`2` step-0 180s provider timeouts + `1` `b12` bug where pre-open `IMAGES_UNCHANGED:true` hid `blind_0.png` and triggered `list_mcp_resources` `guard_violation`). Against same-session `fdc92d9` (`armB`, `201,114.0`), `armC` achieved **`-21.25%` overall (`-20.92%` paired)** (`CI [-61,128.0, -28,393.0]`, separated below zero). `[VERIFIED]`

### Summary Table (`N = 36` Scheduled Runs per Arm, `gpt-6.1-sol`) `[VERIFIED]`

| Arm | Engine / Commit | Success (`95%` Wilson CI) | Median Total Tokens (`Min`–`Max`, Sum) | Steps (`Turns`) | Median Wall `ms`† | Cost Total (`Med`) |
|---|---|---|---:|---:|---:|---:|
| `armA` | `@playwright/mcp@0.0.86` (`25` tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `130,303.0` (`96,971`–`217,943`, `4.99M`) | `2.0` (`4.0`) | `29,364.04` | `$4.0380` (`$0.1147`) |
| `armB` | CUL **old** `fdc92d9` (`11` tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `201,114.0` (`126,194`–`330,404`, `7.66M`) | `4.0` (`6.0`) | `51,065.21` | `$5.0269` (`$0.1273`) |
| `armC` | CUL `0.2` default `333c257` (`17` tools) | `33/36` (`91.67%`, `[78.17%, 97.13%]`) | `158,371.0` (`n=32`*; `115,633`–`217,292`, `5.05M`*) | `3.0` (`5.0`) | `46,956.89` | `$4.9150` (`$0.1167`) |

*† Wall time is confounded by upstream Responses API latency. \* Including `b03_armC_2` passing rollout tokens (`157,177`) gives `n=33` median `158,170.0` (`+21.39%` overall vs `armA`); also adding aborted `b12_armC_2` (`217,033`) gives `n=34` median `158,371.0` (`+21.54%` overall).*

### Indicative Cross-Benchmark Delta-of-Deltas (`108`-Run `333c257` vs. Old `180`-Run `1f3976f`)

- **Remaining Drivers (`[VERIFIED]`):** `list_sessions()` was still called on `14/36` `armC` runs, auto-discovered `act`/`act_batch` payloads grew observation text (`76,371` total chars vs `22,221` `armA`), and `armC` enforced `SafetyPolicy` `PermissionDenied` retries (`3/3` on `b01`).
- **Fairness Caveat (`[VERIFIED]`):** `armA` (`@playwright/mcp@0.0.86`) invoked `browser_run_code_unsafe` **`12` times across `12/36` runs** (`b03`, `b05`, `b07`, `b08`, `b09`, `b12`), whereas `armC` kept `CUL_ENABLE_RUN_JS=0` and `CUL_ENABLE_JS_QUERY=0` (default build flags OFF).
- **Indicative Delta-of-Deltas:** Overall median token overhead vs `armA` shifted from **`+47.80%`** `[FROM OLD BENCHMARK]` (`1f3976f`, `192,133.5` vs `130,000.0`) to **`+21.54%` overall / `+17.68%` matched-pair** `[VERIFIED]` (`333c257`, `158,371.0` vs `130,303.0`) — an indicative **`-26.26 pp` (`-32,463.5` paired median tokens)** reduction, alongside `-8.33 pp` success (`33/36` vs `36/36`) and higher total USD (`$4.9150` vs `$4.0380`). Treat cross-session deltas as indicative only (see [REPORT.md](../benchmarks/results/2026-11-28-cul02-rematch/REPORT.md#L52-L65)).
- **Part C Post-Fix Rematch (`NOT RUN` — Budget Approval Pending):** [`2026-11-29-cul02-fix-rematch`](../benchmarks/results/2026-11-29-cul02-fix-rematch/PROTOCOL.md) stages the identical `108`-run protocol targeting `feat/cul02-session-id-efficiency` (where Part A first-obs image delivery and Part B inline `session_id` / `active_session_ids` are verified in unit/MCP tests `tests/test_first_obs_image_delivery.py` and `tests/test_session_id_efficiency.py`); **Part C itself is `NOT RUN`** (`paid_api_calls: 0`), and the `~$14.63` budget line is an estimate based on the completed `2026-11-28-cul02-rematch` `$14.633955` measured spend (proposed `$25.00` cap awaiting approval). Note `FIG-01`–`FIG-05` render the completed `2026-11-28-cul02-rematch` (`333c257`) primary metrics alongside clearly separated `180`-run (`1f3976f`) & `2026-11-26` history.

---

## 1. Hardened Browser Agent Benchmark (`180` Runs — `2026-11-28-hardened`)

> **Figure Scope Note:** Embedded graphics `FIG-01`–`FIG-04` plot both Section 0's `108`-run CUL `0.2` rematch (`2026-11-28-cul02-rematch`) and this section's preserved `180`-run (`1f3976f`) baseline; Part C (`2026-11-29-cul02-fix-rematch`) is **`NOT RUN`**.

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

## 5. `v0.2.0a0 @ a33a8f2` Regression & Scripted MCP Replay (`FIG-10`, Track A & B2, Separate from Unrun Part C)

> **What this is:** Author-written deterministic regression checks (`Track A`) and scripted stdio MCP replay (`Track B2`, non-LLM) from [`research/benchmarks/post-fix-v1/REPORT.md`](../research/benchmarks/post-fix-v1/REPORT.md) (`0d19a9e` vs `a33a8f2`). Live-LLM `Track B1` was `NOT_RUN`, and Part C (`2026-11-29-cul02-fix-rematch`) is **`NOT RUN`**.

![FIG-10 Post-Fix Verification & MCP Replay](assets/benchmarks/fig-10-post-fix-regression-mcp.svg)

- **TSX Source:** [`Fig10PostFixRegressionAndMcp.tsx`](../research_visuals/benchmark_report/src/figures/Fig10PostFixRegressionAndMcp.tsx) · **PNG Preview:** [`fig-10-post-fix-regression-mcp.png`](assets/benchmarks/fig-10-post-fix-regression-mcp.png)
- **Track A Paired Checks (`n = 32`):** Baseline `0d19a9e` passed **`2/32` (`6.25%`, 95% Wilson CI `[1.73%, 20.15%]`)**; fixed `v0.2.0a0` passed **`32/32` (`100.0%`, 95% Wilson CI `[89.28%, 100.0%]`)** (`+30` fixed wins, `0` losses, `2` ties).
- **Track B2 Deterministic Stdio MCP Replay (`n = 18` scripted tasks — NOT LLM reasoning):** Baseline `0d19a9e` passed **`12/18` (`66.67%`, failing `s01`–`s06`)**; fixed `v0.2.0a0` (`Pipe` default) passed **`18/18` (`100.0%`, median wall `2656.17 ms`)**.
- **Track B1 Live LLM Benchmarks (`codex-cli 0.166.0` / Native `@oai/sky`):** Strictly **`NOT_RUN`** — Codex CLI pre-flight hit usage quota (`returncode=1` until Dec 26, 2026); `@oai/sky`, `ollama`, and API keys are absent.

---

## 6. `v0.2.0a0 @ a33a8f2` Deterministic Engine Latency, Transport & Cursor `rAF` (`FIG-11`, Track C `N = 10`)

![FIG-11 Engine Latency & Transport Tradeoff](assets/benchmarks/fig-11-post-fix-engine-perf.svg)

- **TSX Source:** [`Fig11PostFixEnginePerf.tsx`](../research_visuals/benchmark_report/src/figures/Fig11PostFixEnginePerf.tsx) · **PNG Preview:** [`fig-11-post-fix-engine-perf.png`](assets/benchmarks/fig-11-post-fix-engine-perf.png)
- **Transport Tradeoff (`CUL-SEC-002`):** Switching default transport to Pipe eliminates unauthenticated localhost CDP TCP exposure while raising `dense_2500` discovery `p50` (`163.45 ms -> 367.09 ms`). Setting `CUL_MCP_DIRECT_WS=1` recovers **`152.43 ms` `p50`**, while standard forms (`9.46 ms`) and `dense_90` (`25.26 ms`) remain fast over Pipe.
- **Adaptive Hover & Cursor Overlay:** Adaptive settle cuts `hover_adaptive` `p50` **4.3x (`387.39 ms -> 90.83 ms`)**; cursor busy-delay (`350ms`) + `addScriptToEvaluateOnNewDocument` cuts rapid busy DOM rebuilds **`6 -> 1`** and navigation `eval` injection **`48,234 B -> 0 B`** at locked **`16.7 ms`** (60 FPS).
