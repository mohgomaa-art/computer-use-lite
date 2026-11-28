# CUL 0.2 Default Rematch Benchmark Report (`2026-11-28-cul02-rematch`)

- **Protocol Freeze:** `PROTOCOL.md` (`sha256: d070a2ac3b8b5318223ef1c3c8fde5757900caf64f98df36617f3e5c3bd44c19`), frozen prior to any live model execution. `[VERIFIED]`
- **Target Build (`armC`):** Branch `feat/cul-0.2-phase3` @ `333c25785669bddf9624e9bb45a84b9783784be4` (`333c257`), **DEFAULT build only** (`CUL_ENABLE_REPLAY`, `CUL_ENABLE_CRAWLER`, `CUL_ENABLE_JS_QUERY`, `CUL_ENABLE_RUN_JS`, `CUL_ENABLE_VERBS`, and `CUL_EXPOSE_LEGACY_DISCOVER` all unset / OFF; `17` default tools registered, `list_desktop_windows` and `open_desktop` blocked on browser fixtures by runner guard leaving `15` allowed browser tools). `[VERIFIED]`
- **Same-Session Historical Build Control (`armB`):** Commit `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6` (`fdc92d9`), `CUL_MCP_BROWSER_ONLY=1` (`11` tools). `[VERIFIED]`
- **Opponent (`armA`):** `@playwright/mcp@0.0.86` over `--cdp-endpoint` (`1280x720`, `25` MCP tools). `[VERIFIED]`
- **Driver, Model & Seed:** `codex-cli 0.166.0`, `gpt-6.1-sol` (`model_reasoning_effort = "high"`, OpenAI-compatible Responses API), seed `2040777688`, `MAX_STEPS = 30`, `TIMEOUT_S = 180`. Zero model confound vs `2026-11-28-hardened` (`gpt-6.1-sol`). `[VERIFIED]`
- **Evidence Corpus:** `108` scored runs (`12` tasks × `3` arms × `3` repetitions = `36` runs/arm; `0` infrastructure crashes, `0` retries) in `raw/runs/<run_id>.json` and `raw/results.jsonl`, `6` pilot runs in `pilot/runs/<run_id>.json`, author safety/regression self-checks in `raw/empirical_validation.json`, and machine-verified aggregates in `analysis_summary.json`. Every number from this run is tagged `[VERIFIED]`; historical `180`-run reference metrics are tagged `[FROM OLD BENCHMARK]`.
- **Wall-Time Latency Confound Disclosure:** The upstream third-party Responses API provider exhibited slow and variable response latency (including two `180s` pre-step-1 timeouts on `armC`). **Median tokens per task is the primary efficiency metric; success rate and measured USD cost are secondary.** All wall-time figures below are explicitly marked as **confounded by provider latency**. `[VERIFIED]`

---

## 1. Explicit Verdict

**Does CUL `0.2` default close the `+47.80%` token gap vs `@playwright/mcp@0.0.86`? — NO.** `[VERIFIED]`

- CUL `0.2` default (`armC`) **narrowed** the median token overhead substantially against `@playwright/mcp@0.0.86` (`armA`) — from `+47.80%` (`192,133.5` vs `130,000.0`) `[FROM OLD BENCHMARK]` down to **`+21.54%` overall arm medians** (`158,371.0` vs `130,303.0`, `n=32` `turn.completed` runs) and **`+17.68%` on matched pairs** (paired median diff **`+21,375.0`**, 95% bootstrap CI **`[+3,973.0, +35,033.0]`**, `10W / 22L / 0T`) `[VERIFIED]` — **but it did NOT close the gap**, as the 95% CI still separates cleanly above zero (`armC` uses significantly more tokens than `armA`).
- In addition, `armC` finished at **`33/36` (`91.67%`, 95% Wilson CI `[78.17%, 97.13%]`)** vs `36/36` (`100.00%`) for both `armA` and `armB`: `2` runs timed out at step `0` waiting `180s` on the slow API provider, and `1` run (`b12_opaque_canvas_click_armC_2`) failed due to a real first-observation image-suppression bug (`IMAGES_UNCHANGED:true`) that triggered an allowlist `guard_violation` on `list_mcp_resources`. `[VERIFIED]`
- Against same-session historical `fdc92d9` (`armB`, `201,114.0` median tokens), CUL `0.2` default (`armC`, `158,371.0`) achieved a **`-21.25%` overall (`-20.92%` matched-pair) token reduction** that **statistically separates below zero** (`-40,000.5`, 95% CI `[-61,128.0, -28,393.0]`, `27W / 5L / 0T`), whereas `1f3976f` did not separate from `armB` in the old benchmark. `[VERIFIED]` / `[FROM OLD BENCHMARK]`

---

## 2. Per-Arm Summary Table (`N = 36` Scheduled Runs per Arm)

Source: `raw/runs/<run_id>.json`, `raw/results.jsonl`, `analysis_summary.json`. Tokens follow Codex `turn.completed` sums (`total_tokens = input_tokens + output_tokens`). `[VERIFIED]`

| Arm | Build / Engine & Config | Success (`k/n`, %, 95% Wilson CI) | Median Total Tokens (Min – Max) | Total Tokens Sum | Median Steps / API Turns (Min – Max) | Median Wall Time ms† (Min – Max) | Total USD Cost (Median / Run) |
|---|---|---|---|---:|---|---|---|
| `armA` | `@playwright/mcp@0.0.86` (`25` tools, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `130,303.0` (`n=36`; `96,971` `b09_1` – `217,943` `b06_3`) | `4,993,013` | `2.0` (`1`–`4`) / `4.0` (`3`–`6`) | `29,364.04` (`21,263.86`–`61,362.25`) | `$4.0380` (`$0.1147`) |
| `armB` | CUL old `fdc92d9` (`11` tools, `CUL_MCP_BROWSER_ONLY=1`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `201,114.0` (`n=36`; `126,194` `b09_1` – `330,404` `b02_3`) | `7,655,115` | `4.0` (`3`–`9`) / `6.0` (`5`–`9`) | `51,065.21` (`26,445.70`–`180,931.98`) | `$5.0269` (`$0.1273`) |
| `armC` | CUL `0.2` default `333c257` (`17` tools / `15` allowed) | `33/36`, `91.67%` `[78.17%, 97.13%]` | `158,371.0` (`n=32`*; `115,633` `b10_3` – `217,292` `b11_1`) | `5,054,882`* | `3.0` (`0`–`5`) / `5.0` (`0`–`7`) | `46,956.89` (`26,438.80`–`181,301.43`) | `$4.9150` (`$0.1167`) |

*† Wall time is confounded by upstream Responses API provider latency (average/tail variance independent of local browser runtime).*  
*\* Missing `turn.completed` `total_tokens` in `4` `armC` runs (`n=32` strict): `2` step-0 API timeouts (`b06_custom_div_switch_armC_1`: `0` turns, `$0.00`; `b07_open_shadow_dom_armC_3`: `1` turn, `30,195` rollout tokens, `$0.0371`), `1` `guard_violation` abort (`b12_opaque_canvas_click_armC_2`: `5` turns, `217,033` rollout tokens, `$0.1380`), and `1` passing run (`b03_scrolled_target_armC_2`: `success=true`, `5` steps, `6` turns, `157,177` rollout tokens, `$0.0881`, `exit_code=1` before `turn.completed`). Sensitivity analysis shows the verdict does not change if rollout-summed tokens are included:* `[VERIFIED]`
- *All `33` passing `armC` runs (`n=33`, adding `b03_armC_2` = `157,177`):* median **`158,170.0`** (`+21.39%` overall vs `armA`; paired diff `+26,457`, 95% CI `[+6,152, +35,346]`).
- *Including `b03_armC_2` + aborted `b12_armC_2` (`n=34`, `217,033`):* median **`158,371.0`** (`+21.54%` overall vs `armA`; paired diff `+26,590`, 95% CI `[+6,152, +38,818]`).

---

## 3. Paired Comparisons & Delta vs `@playwright/mcp@0.0.86`

All paired CIs use `10,000` bootstrap resamples (`seed=2040777688`) over matched `(task, rep)` pairs (`[VERIFIED]`):

| Comparison (`Target` vs `Base`) | `total_tokens` (`n`) | Paired Med Diff [95% Boot CI] | Overall Med % / Matched Med % | `W(tgt<base) / L / T` | `steps` Med Diff [95% CI] | `api_turns` Med Diff [95% CI] | `wall_ms`† Med Diff [95% CI] | Total USD Delta |
|---|---:|---|---|---|---|---|---|---|
| `armC` (`333c257`) vs `armA` (`@playwright/mcp`) | `32` (`4` miss) | **`+21,375.0`** `[+3,973.0, +35,033.0]` (**sep**) | **`+21.54%`** / `+17.68%` | `10 / 22 / 0` | `+1.00` `[+1.0, +1.0]` (**sep**) | `+1.00` `[+1.0, +1.0]` (**sep**) | `+12,812.85` `[+9,185.62, +26,920.90]` (**sep**†) | `+$0.8770` (`+21.72%`; med `+$0.0020`) |
| `armC` (`333c257`) vs `armB` (`fdc92d9`) | `32` (`4` miss) | **`-40,000.5`** `[-61,128.0, -28,393.0]` (**sep**) | **`-21.25%`** / `-20.92%` | `27 / 5 / 0` | `-1.00` `[-1.5, 0.0]` (`sep=False`) | `-1.00` `[-1.0, 0.0]` (`sep=False`) | `+3,077.71` `[-14,477.15, +13,806.95]` (`sep=False`†) | `-$0.1119` (`-2.23%`; med `-$0.0106`) |
| `armB` (`fdc92d9`) vs `armA` (`@playwright/mcp`) | `36` (`0` miss) | **`+64,339.0`** `[+42,729.5, +83,062.0]` (**sep**) | **`+54.34%`** / `+54.34%` | `5 / 31 / 0` | `+2.00` `[+1.0, +2.0]` (**sep**) | `+2.00` `[+1.0, +2.0]` (**sep**) | `+17,525.58` `[+7,825.77, +26,992.79]` (**sep**†) | `+$0.9889` (`+24.49%`; med `+$0.0126`) |

---

## 4. Cross-Benchmark Delta-of-Deltas (`2026-11-28-cul02-rematch` vs. Old `180`-Run `2026-11-28-hardened`)

> [!NOTE]
> **Cross-Benchmark Disclosure (Indicative Only):** Although both sessions ran `codex-cli 0.166.0` on `gpt-6.1-sol` with identical tasks/fixtures, they ran at different times against a stateful third-party Responses API relay (`108` 3-arm runs vs `180` 5-arm runs), where upstream provider caching and latency drift independently (`armB` `fdc92d9` shifted from `233,517.5` `[FROM OLD BENCHMARK]` to `201,114.0` `[VERIFIED]`). Treat the delta-of-deltas below as **indicative only**.

| Metric | Old `180`-Run `1f3976f` (`armC` vs `armA`) `[FROM OLD BENCHMARK]` | Rematch `333c257` (`armC` vs `armA`) `[VERIFIED]` | Indicative Delta-of-Deltas (Rematch − Old) |
|---|---|---|---|
| **Success rate (`armC` vs `armA`)** | `36/36` (`100.00%`) vs `36/36` (`100.00%`) | `33/36` (`91.67%`) vs `36/36` (`100.00%`) | **`-8.33 pp`** (`2` step-0 timeouts + `1` `b12` bug) |
| **Overall median tokens (`armC` vs `armA`)** | `192,133.5` vs `130,000.0` (**`+47.80%`**) | `158,371.0` (`n=32`) vs `130,303.0` (**`+21.54%`**) | **`-26.26 pp`** (~`55%` of relative gap closed) |
| **Matched-pair median token diff (`95% CI`)** | `+53,838.5` `[+33,066.0, +79,523.5]` (`+47.80%` pair med) | `+21,375.0` `[+3,973.0, +35,033.0]` (`+17.68%` pair med) | **`-32,463.5` tokens** (`-30.12 pp`; CI still > 0) |
| **Median steps / API turns (`armC` vs `armA`)** | `3.0` / `5.0` vs `2.5` / `4.0` | `3.0` / `5.0` vs `2.0` / `4.0` | Steps diff unchanged (`+1.0`); `armA` median steps `-0.5` |
| **Total USD spend (`armC` vs `armA`)** | `$4.4924` vs `$4.1783` (`+7.52%`) | `$4.9150` vs `$4.0380` (`+21.72%`) | `+14.20 pp` (rematch `armC` hit 2 high-cost outliers: `$0.465` `b11_1`, `$0.425` `b05_2`) |
| **Turn-1 stratified (`armC` vs `armA`, low / high)** | `+18.83%` (`n=15/20`) / `+29.09%` (`n=21/16`) | `+21.27%` (`n=12/17`: `140,960` vs `116,238`) / `+3.38%` (`n=20/19`: `160,317.5` vs `155,070`) | High-T1 gap dropped `-25.71 pp`; Low-T1 essentially flat |
| **`armC` vs `armB` (`fdc92d9` control) token gap** | `-17.72%` (`CI [-71,332.0, +2,567.0]`, non-sep) | `-21.25%` overall (`CI [-61,128.0, -28,393.0]`, **sep**) | Now statistically separated below `fdc92d9` |

---

## 5. Failure Root Causes, Turn Mechanics, and Observations (`[VERIFIED]`)

1. **Bug Found (Recorded, Not Fixed): Pre-open `IMAGES_UNCHANGED:true` Suppressed First Agent Image on `b12_opaque_canvas_click_armC_2`:**
   - In `cul_stdio_wrapper.py`, pre-opening `task_url` with `auto_discover=True` populated `worker.last_image_hashes` before the agent ever saw a turn. When `b12_opaque_canvas_click_armC_2` ran `navigate(action='observe')` on Turn 1, `skip_unchanged_images=True` emitted `IMAGES_UNCHANGED:true` and withheld the inline `blind_0.png` crop image (while still printing `crop -> ...\blind_0.png`). Unable to inspect the canvas visually, `gpt-6.1-sol` called `inspect("e1")` and then `list_mcp_resources(server="cul")`, triggering a `guard_violation` abort (`tool outside cul allowlist: list_mcp_resources`, `217,033` rollout tokens, `$0.1380`). On `b12_armC_1` and `b12_armC_3`, initial pixel hashes differed slightly between pre-open and `navigate(action='observe')`, so inline PNGs were returned and both passed.
2. **Two Provider Timeouts (`b06_custom_div_switch_armC_1`, `b07_open_shadow_dom_armC_3`):**
   - Both hit `TIMEOUT_S = 180s` (`181,223.64 ms` and `181,301.43 ms`) waiting at step `0` before executing a single MCP tool call (`0` turns / `$0.00` on `b06_armC_1`; `1` turn / `30,195` tokens / `$0.0371` on `b07_armC_3`). Zero crashes occurred (`0` retries needed).
3. **Why `+21.54%` Overhead Remains in CUL `0.2` Default:**
   - **`list_sessions` is still exposed and still called (`14/36` `armC` runs):** Even though `_SERVER_INSTRUCTIONS` notes single-session omission, keeping `list_sessions` in the default 17-tool schema cost `14` extra bootstrap tool calls and turns across `armC`.
   - **Verbose per-call `auto_discover` JSON payloads (`76,371` total obs chars vs `22,221` `armA` and `39,873` `armB`):** `act` (`med=831` chars) and `act_batch` (`med=2,007` chars, max `3,184`) emit detailed `mechanism`, `after_state`, `state_delta`, and `safety` fields plus `REV:N` on every call; `output_tokens` per turn also averaged higher (`med=61` vs `armA` `39`).
   - **`browser_run_code_unsafe` shortcuts in `armA` (`12` calls):** Just as in the old benchmark, `armA` used `browser_run_code_unsafe` `12` times (`med=2.0` steps / `4.0` turns overall vs `armC` `3.0` / `5.0`, though `armC` saved turns via `act_batch` on `9/36` runs = `39` sub-actions).
   - **SafetyPolicy on `b01_order_form` (`3/3` in `armC`):** All three `armC` runs hit `PermissionDenied` on unconfirmed `"Place Order"` inside `act_batch` and completed cleanly on the `confirm=True` retry turn. (A `runner.py` parsing quirk recorded `errors_by_type` only for single-block JSON `ValueError` errors and missed multi-block JSON+`REV:N` `PermissionDenied` responses; transcripts verify `3/3` `PermissionDenied` interceptions.)

---

## 6. Per-Task Medians (`armA` vs `armC`, `[VERIFIED]`)

| Task (`raw/runs/<task>_arm{A,C}_{1..3}.json`) | A Pass | C Pass | A Med Tokens | C Med Tokens (`n`) | C vs A Token % | A / C Med Steps | A / C Med Turns | A Med Wall ms† | C Med Wall ms† |
|---|---|---|---|---:|---:|---|---|---|---|
| `b01_order_form` | `3/3` | `3/3` | `134,632` | `165,880.0` (`3`) | `+23.21%` | `3` / `4` | `5` / `6` | `41,415.70` | `71,744.25` |
| `b02_password_redaction` | `3/3` | `3/3` | `134,516` | `147,998.0` (`3`) | `+10.02%` | `3` / `3` | `5` / `5` | `53,588.24` | `67,117.07` |
| `b03_scrolled_target` | `3/3` | `3/3` | `119,648` | `155,447.5` (`2`*) | `+29.92%` | `1` / `4` | `3` / `6` | `24,614.58` | `168,141.02` |
| `b04_dynamic_drawer` | `3/3` | `3/3` | `162,878` | `156,510.0` (`3`) | `-3.91%` | `2` / `3` | `4` / `5` | `25,349.11` | `33,545.88` |
| `b05_modal_occlusion` | `3/3` | `3/3` | `134,344` | `171,685.0` (`3`) | `+27.80%` | `2` / `4` | `4` / `6` | `28,835.12` | `41,631.91` |
| `b06_custom_div_switch` | `3/3` | `2/3` | `217,929` | `165,588.5` (`2`) | `-24.02%` | `3` / `2` | `5` / `4` | `33,199.94` | `67,779.16` |
| `b07_open_shadow_dom` | `3/3` | `2/3` | `105,808` | `163,539.0` (`2`) | `+54.56%` | `3` / `2` | `4` / `4` | `36,103.34` | `46,039.14` |
| `b08_closed_shadow_dom` | `3/3` | `3/3` | `163,732` | `135,812.0` (`3`) | `-17.05%` | `2` / `2` | `4` / `4` | `29,712.53` | `66,657.74` |
| `b09_cross_origin_oopif` | `3/3` | `3/3` | `101,451` | `127,947.0` (`3`) | `+26.12%` | `1` / `3` | `3` / `5` | `37,070.29` | `48,370.83` |
| `b10_hover_reveal_menu` | `3/3` | `3/3` | `171,559` | `171,845.0` (`3`) | `+0.17%` | `2` / `3` | `4` / `5` | `23,955.18` | `37,117.29` |
| `b11_dense_90_grid_filter` | `3/3` | `3/3` | `114,933` | `160,518.0` (`3`) | `+39.66%` | `2` / `3` | `4` / `5` | `36,267.34` | `38,439.70` |
| `b12_opaque_canvas_click` | `3/3` | `2/3` | `117,069` | `140,422.5` (`2`) | `+19.95%` | `2` / `3` | `4` / `5` | `26,237.34` | `43,678.26` |

*`b03_scrolled_target_armC_2` passed (`157,177` rollout tokens) but lacked `turn.completed`; adding it shifts `b03` `armC` median to `155,901` (`+30.30%`).*

---

## 7. Author Self-Checks (`benchmarks/empirical_validation.py`, `[VERIFIED]`)

Executed verbatim on `333c257` (`raw/empirical_validation.json`; author self-checks, NOT an independent security audit):
- **Safety suite:** `6/6` passed (`safety_policy_and_two_route_clickjack_gate` `8.85 ms`, `prompt_injection_and_bidi_sanitization` `0.02 ms`, `unc_file_and_domain_allowlist_ssrf` `0.83 ms`, `hash_chained_audit_tamper_detection` `289.16 ms`, `secrets_store_zero_plaintext_leakage` `20.14 ms`, `tool_schema_sha256_pinning` `63.11 ms`, pinned SHA-256 `8e4994bbdf3e...`).
- **Performance & grounding checks:** `full_vs_diff` (`4.37 ms` / `1757` chars vs `2.42 ms` / `115` chars), `batch_throughput` (`sequential_4_turns_ms = 22.15` vs `batch_1_turn_ms = 12.4`, `4` completed), `som_grounding` (`2` marks, `22.8 ms`, `max_badge_occupancy = 0.0009`, `all_below_threshold = true`).
