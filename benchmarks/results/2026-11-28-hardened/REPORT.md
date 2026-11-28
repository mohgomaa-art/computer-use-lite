# Hardened CUL Benchmark Report (`2026-11-28-hardened`)

- **Protocol Freeze:** `PROTOCOL.md` (`sha256: 1b8fe35ad3605b1efbe6fb25095555618581763f0faa166b33ac661862de37f9`), frozen prior to any live model execution.
- **Target Build (`armC`, `armD`, `armE`):** Branch `feat/architecture-hardening-waves-0-2`, commit `1f3976f73080e566ead1c0501129b258f62d18d6` (`1f3976f`).
- **Same-Session Historical Build Control (`armB`):** Commit `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6` (`fdc92d9`), re-run under `CUL_MCP_BROWSER_ONLY=1` on the identical driver, model, API endpoint, fixtures, and randomized schedule as `armC`–`armE`.
- **Competitor Baseline (`armA`):** `@playwright/mcp@0.0.86` over `--cdp-endpoint` (`1280x720`, 25 MCP tools).
- **Driver, Model & Determinism Seed:** `codex-cli 0.166.0`, requested model `gpt-6.1-sol` (`model_reasoning_effort = "high"`, OpenAI-compatible Responses API), seed `2040777688` (fixes execution order in `SCHEDULE.json` only), `MAX_STEPS = 30`, `TIMEOUT_S = 180`.
- **Evidence Corpus:** `180` scored runs (`12` tasks × `5` arms × `3` repetitions = `36` runs/arm; `0` infrastructure crashes, `0` retries) in `raw/runs/<run_id>.json` and `raw/results.jsonl`, `10` pilot runs in `pilot/runs/<run_id>.json`, safety/regression output in `raw/empirical_validation.json`, and machine-verified aggregates in `analysis_summary.json`. Every empirical number below is tagged `[MEASURED]` or explicitly marked **`UNMEASURABLE`**.

---

## 1. Key Findings & Regressions (Regressions Listed First)

1. **Success rate did not separate across all 5 arms (`gpt-6.1-sol`):** `[MEASURED]` Every arm in this session (`armA`, `armB`, `armC`, `armD`, `armE`) achieved **`36/36` (`100.00%`, 95% Wilson CI `[90.36%, 100.00%]`)** (`raw/results.jsonl`). Unlike the historical `2026-11-26` `gpt-6-luna` benchmark where `@playwright/mcp@0.0.86` passed `31/36` (`86.11%`, CI `[71.34%, 93.92%]`), `gpt-6.1-sol` driving `@playwright/mcp@0.0.86` (`armA`) passed `b08_closed_shadow_dom` (`3/3`) and `b12_opaque_canvas_click` (`3/3`) using `browser_run_code_unsafe` (`12` total calls across `armA`) and `browser_take_screenshot` (`5` total calls) (`raw/runs/b08_closed_shadow_dom_armA_1.json`–`b12_opaque_canvas_click_armA_3.json`).
2. **Regression vs. `@playwright/mcp` (`armC` `1f3976f` default vs. `armA`):** `[MEASURED]` Compared with `armA`, `armC` (`1f3976f` default settings) consumed **`+47.80%` higher aggregate median tokens** (`192,133.5` vs `130,000.0`; paired median difference `+53,838.5`, 95% bootstrap CI `[+33,066.0, +79,523.5]`, separating cleanly from zero; `armC < armA` on `7/36` pairs, higher on `29/36`), required **`+1.0` more median step** (`3.0` vs `2.5`, `+20.00%`; paired 95% CI `[+1.0, +1.5]`), required **`+1.0` more median API turn** (`5.0` vs `4.0`, `+25.00%`; paired 95% CI `[+1.0, +2.0]`), and took **`+30.47%` longer median wall time** (`42,952.63 ms` vs `32,922.08 ms`; paired median difference `+7,331.89 ms`, 95% CI `[+2,305.98, +18,564.44]`) (`analysis_summary.json`). `armC` total USD cost was **`$4.4924`** (`+7.52%` vs `armA` `$4.1783`).
3. **Regression vs. `@playwright/mcp` (`armD` `1f3976f diff` and `armE` `1f3976f act_batch` vs. `armA`):** `[MEASURED]`
   - `armD` used **`+36.83%` higher median tokens** (`177,873.5` vs `130,000.0`; paired 95% CI `[+12,509.0, +69,783.0]`), `+1.0` step (`3.5` vs `2.5`, CI `[+1.0, +2.0]`), `+1.0` API turn (`5.5` vs `4.0`, CI `[+1.0, +2.0]`), and `+51.09%` longer median wall time (`49,742.87 ms` vs `32,922.08 ms`, CI `[+1,361.17, +24,090.58]`; total cost `$4.6597`).
   - `armE` took **`+1.0` more median API turn** (`5.0` vs `4.0`, paired 95% CI `[+1.0, +1.5]`) and **`+36.18%` longer median wall time** (`44,834.12 ms` vs `32,922.08 ms`, paired 95% CI `[+3,386.48, +18,138.99]`; total cost `$4.4605`) than `armA`; `armE` vs `armA` paired 95% intervals crossed zero on `total_tokens` (`+13,016.0`, CI `[-2,470.0, +39,989.0]`; aggregate medians `157,116.5` vs `130,000.0`, `+20.86%`) and `steps` (`+1.0`, CI `[0.0, +1.5]`).
4. **Regression within `1f3976f`: `armD` (`mode="diff"`) vs. `armC` (default):** `[MEASURED]` Enabling `mode="diff"` default increased median steps (`3.5` vs `3.0`, `+16.67%`), median API turns (`5.5` vs `5.0`, `+10.00%`; `210` total turns vs `200`), median wall time (`49,742.87 ms` vs `42,952.63 ms`, `+15.81%`), total spend (`$4.6597` vs `$4.4924`), and worst-case outlier (`576,842` tokens / `11` steps / `13` turns in `raw/runs/b03_scrolled_target_armD_3.json`). No `armD` vs `armC` 95% paired interval separated from zero (`total_tokens` paired diff `-12,457.0`, CI `[-37,437.0, +175.0]`; `wall_ms` `+5,988.39 ms`, CI `[-10,059.67, +18,390.14]`).
5. **Latency and default-token shifts vs. historical `2026-11-26` published `fdc92d9` (`gpt-6-luna`):** `[MEASURED]` Cross-session comparison against the `2026-11-26` published CUL row (`176,506` tokens, `26,869.85 ms` wall time) shows higher median wall time across all `gpt-6.1-sol` arms (`42,952.63 ms`–`49,742.87 ms` vs `26,869.85 ms`; `armA` also rose from `26,480.53 ms` to `32,922.08 ms`) and higher median tokens for `armC` (`192,133.5`) and `armD` (`177,873.5`). Re-running `fdc92d9` (`armB`) in the same session yielded `233,517.5` median tokens and `46,032.97 ms`, isolating cross-session model/API overhead from engine changes.
6. **Hardened image elimination & `1f3976f` vs. same-session `armB` (`fdc92d9`):** `[MEASURED]`
   - On DOM tasks `b01`–`b11`, `fdc92d9` (`armB`) attached **`46` false `1280x720` `opaque_canvas` PNG screenshots** (plus `6` on `b12` = `52` total images across `53` `discover` calls), whereas `armC`, `armD`, and `armE` (`1f3976f`) attached **`0` images across all `b01`–`b11` DOM runs** and attached images only on canvas task `b12_opaque_canvas_click` (`4` in `armC`, `3` in `armD`, `5` in `armE`) (`analysis_summary.json`).
   - Against same-session `armB` (`233,517.5` median tokens), `armC` median tokens (`192,133.5`, `-17.72%`) **did NOT separate** on 95% paired CI (`-33,869.5`, CI `[-71,332.0, +2,567.0]`). Only **`armD`** (`177,873.5`, `-23.83%`; paired diff `-40,997.5`, 95% CI `[-69,431.0, -28,022.0]`) and **`armE`** (`157,116.5`, `-32.72%`; paired diff `-66,075.5`, 95% CI `[-90,632.0, -33,605.0]`) showed 95% paired token CIs strictly below zero vs `armB` (`steps` and `wall_ms` CIs did not separate between any `1f3976f` arm and `armB`).
7. **Safety policy activation during live tasks:** `[MEASURED]` On all **`9/9`** `1f3976f` runs of `b01_order_form` (`armC_1..3`, `armD_1..3`, `armE_1..3`), `SafetyPolicy` intercepted clicking `"Place Order"` without `confirm=True` (`PermissionError` / `PermissionDenied`), adding `+1` confirmation retry turn; all `9/9` passed cleanly on the retry with `confirm=True` and `intent` (`raw/runs/b01_order_form_armC_1.json`–`b01_order_form_armE_3.json`).

---

## 2. Pilot & Budget Accounting (`$35.00 USD` Hard Cap)

- **Pilot (`pilot/pilot_projection.json`, `pilot/pilot_results.jsonl`, `spend_baseline.json`):** `[MEASURED]`
  - Prior to completing the clean 10-run pilot, two aborted harness setups (Deviation #1 under `--approve-for-me`, and Deviation #2 where 7 pilot runs truncated at `\n` via `codex.CMD`) spent **`$1.608925 USD`** (`DEVIATIONS.md`; retained against the `$35.00` cap).
  - Clean 10-run pilot (`b01_order_form` and `b04_dynamic_drawer` × 5 arms × 1 rep): **`10/10` passed** (`pilot/runs/b01_order_form_armA_1.json`–`pilot/runs/b04_dynamic_drawer_armE_1.json`), clean pilot cost **`$1.278274 USD`** (`$0.127827 USD`/run mean), cumulative spend since baseline **`$2.887203 USD`**, verified `MODE:diff` observed in `pilot/runs/b04_dynamic_drawer_armD_1.json` (`1` call) and `act_batch` in `pilot/runs/b01_order_form_armE_1.json` (`1` call). Projected 180-run cost (`$23.0089`) + cumulative (`$2.887203`) = **`$25.8961 USD <= $35.00 USD`** cap (`exceeds_cap: false`). Note: a pre-scored bug in `runner.py` initially misattributed prior aborted spend to the 10-run average; this was corrected and `pilot/pilot_projection.json` was recomputed cleanly from the 10 saved `pilot/runs/*.json` files without re-spending API funds (`runner.py` edit prior to `--mode scored`).
- **Scored 180-Run Spend (`raw/results.jsonl`, `analysis_summary.json`):** `[MEASURED]`
  - Sum of per-run `provider_cost_usd` across all `180` scored runs = **`$22.946008 USD`** (`armA` `$4.1783`, `armB` `$5.1552`, `armC` `$4.4924`, `armD` `$4.6597`, `armE` `$4.4605`).
  - Final cumulative spend across the entire benchmark session (`spend_baseline.json` through `raw/results.jsonl` last run) = **`$25.833207 USD`** against the **`$35.00 USD`** hard cap (`$9.166793 USD` below cap).

---

## 3. Aggregate Results Table (All 5 Arms, `N=36` Scored Runs Each)

Source: `raw/runs/<run_id>.json`, `raw/results.jsonl`, `analysis_summary.json`. Tokens are summed from Codex rollout `token_count` / `turn.completed` provider fields: `total_tokens = input_tokens + output_tokens` (`input_tokens` includes `cached_input_tokens`; `output_tokens` includes `reasoning_output_tokens`). Every extreme cites the realizing `<run_id>` in `raw/runs/<run_id>.json`.

| Arm | Build / Engine & Config | Success (`k/n`, %, 95% Wilson CI) | Median Total Tokens (Min – Max) | Median Steps (Min – Max) | Median API Turns (Min – Max) | Median Wall Time ms (Min – Max) | Total USD Cost (Median / Run) |
|---|---|---|---|---|---|---|---|
| `armA` | `@playwright/mcp@0.0.86` (CDP, 25 tools, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `130,000.0` (`101,215` `b07_open_shadow_dom_armA_1` – `218,096` `b02_password_redaction_armA_2`) | `2.5` (`1` `b03_scrolled_target_armA_3` – `5` `b08_closed_shadow_dom_armA_1`) | `4.0` (`3` `b03_scrolled_target_armA_3` – `7` `b08_closed_shadow_dom_armA_1`) | `32,922.08` (`23,118.73` `b10_hover_reveal_menu_armA_1` – `118,347.38` `b08_closed_shadow_dom_armA_1`) | `$4.1783` (`$0.1148`) |
| `armB` | CUL **old build** `fdc92d9` (`CUL_MCP_BROWSER_ONLY=1`, 11 tools, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `233,517.5` (`118,431` `b12_opaque_canvas_click_armB_2` – `384,823` `b01_order_form_armB_1`) | `4.0` (`3` `b08_closed_shadow_dom_armB_1` – `9` `b02_password_redaction_armB_1`) | `6.0` (`5` `b03_scrolled_target_armB_3` – `9` `b01_order_form_armB_1`) | `46,032.97` (`28,039.46` `b03_scrolled_target_armB_3` – `121,806.86` `b06_custom_div_switch_armB_3`) | `$5.1552` (`$0.1288`) |
| `armC` | CUL **`1f3976f`** DEFAULT (18 tools, `mode="full"`, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `192,133.5` (`128,546` `b11_dense_90_grid_filter_armC_1` – `258,662` `b04_dynamic_drawer_armC_3`) | `3.0` (`3` `b02_password_redaction_armC_1` – `6` `b01_order_form_armC_3`) | `5.0` (`5` `b02_password_redaction_armC_1` – `8` `b01_order_form_armC_3`) | `42,952.63` (`27,395.44` `b12_opaque_canvas_click_armC_2` – `98,041.71` `b01_order_form_armC_2`) | `$4.4924` (`$0.1241`) |
| `armD` | CUL **`1f3976f`** `mode="diff"` default (18 tools, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `177,873.5` (`117,828` `b02_password_redaction_armD_1` – `576,842` `b03_scrolled_target_armD_3`) | `3.5` (`3` `b02_password_redaction_armD_1` – `11` `b03_scrolled_target_armD_3`) | `5.5` (`5` `b02_password_redaction_armD_1` – `13` `b03_scrolled_target_armD_3`) | `49,742.87` (`26,372.88` `b11_dense_90_grid_filter_armD_1` – `138,841.18` `b12_opaque_canvas_click_armD_1`) | `$4.6597` (`$0.1257`) |
| `armE` | CUL **`1f3976f`** `act_batch` guidance (`mode="full"`, 18 tools, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `157,116.5` (`116,667` `b09_cross_origin_oopif_armE_3` – `257,418` `b05_modal_occlusion_armE_2`) | `3.0` (`3` `b02_password_redaction_armE_1` – `4` `b01_order_form_armE_1`) | `5.0` (`5` `b02_password_redaction_armE_1` – `6` `b01_order_form_armE_1`) | `44,834.12` (`27,585.24` `b11_dense_90_grid_filter_armE_2` – `102,820.07` `b03_scrolled_target_armE_2`) | `$4.4605` (`$0.1263`) |

Additional exact token/step sums across `N=36` runs per arm (`analysis_summary.json`): `[MEASURED]`
- `armA`: `input=5,071,350`, `cached=3,189,357` (`62.9%`), `output=9,533` (`reasoning=2,300`), `total=5,080,883`, `steps=90`, `api_turns=159`, `wall_ms_sum=1,538,224.41`.
- `armB`: `input=8,076,272`, `cached=5,844,812` (`72.4%`), `output=10,775` (`reasoning=1,322`), `total=8,087,047`, `steps=159`, `api_turns=226`, `wall_ms_sum=1,837,691.66`.
- `armC`: `input=6,788,330`, `cached=4,833,573` (`71.2%`), `output=9,954` (`reasoning=1,477`), `total=6,798,284`, `steps=128`, `api_turns=200`, `wall_ms_sum=1,765,225.16`.
- `armD`: `input=6,696,026`, `cached=4,658,034` (`69.6%`), `output=11,787` (`reasoning=2,481`), `total=6,707,813`, `steps=138`, `api_turns=210`, `wall_ms_sum=2,006,929.77`.
- `armE`: `input=5,991,667`, `cached=4,018,764` (`67.1%`), `output=11,285` (`reasoning=2,848`), `total=6,002,952`, `steps=123`, `api_turns=195`, `wall_ms_sum=1,846,211.56`.

---

## 4. Historical vs. Same-Session Delta Table

Compares historical `2026-11-26` published rows (`historical/20261126_195128/raw/results.jsonl`, `gpt-6-luna` via ChatGPT OAuth) against same-session `armB` (**old build** `fdc92d9` on `gpt-6.1-sol`) and `armC` / `armD` / `armE` (**`1f3976f`** on `gpt-6.1-sol`). Note: `api_turns`, `reasoning_output_tokens`, `codex_wall_ms`, and `provider_cost_usd` in the `2026-11-26` dataset are **`UNMEASURABLE`** because `2026-11-26` used `--ephemeral` without session rollout logging or `/v1/usage` billing telemetry. `[MEASURED]`

| Series Label (Build Commit, Driver Model) | Success (`k/n`, 95% Wilson CI) | Median Total Tokens (Min – Max) | Token Delta vs `armB` (`fdc92d9` re-run) | Median Steps (Min – Max) | Median API Turns | Median Wall Time ms (Min – Max) | Wall Delta vs `armB` (`fdc92d9` re-run) |
|---|---|---|---|---|---|---|---|
| `2026-11-26` Published Playwright (`@playwright/mcp@0.0.86`, `gpt-6-luna`) | `31/36`, `86.11%` `[71.34%, 93.92%]` | `126,087.0` (`80,602` – `194,743`) | Cross-model (different session) | `3.0` (`2` – `5`) | `UNMEASURABLE` (`--ephemeral`) | `26,480.53` (`17,265.56` – `39,136.22`) | Cross-model (different session) |
| `2026-11-26` Published CUL (**old build** `fdc92d9`, `gpt-6-luna`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `176,506.0` (`92,350` – `299,140`) | Cross-model (`-24.41%` vs `armB`) | `4.5` (`3` – `7`) | `UNMEASURABLE` (`--ephemeral`) | `26,869.85` (`17,462.01` – `35,828.55`) | Cross-model (`-41.63%` vs `armB`) |
| `armB` (**old build** `fdc92d9` re-run, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `233,517.5` (`118,431` – `384,823`) | Baseline (`0.00%`) | `4.0` (`3` – `9`) | `6.0` (`5` – `9`) | `46,032.97` (`28,039.46` – `121,806.86`) | Baseline (`0.00%`) |
| `armC` (**`1f3976f`** DEFAULT, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `192,133.5` (`128,546` – `258,662`) | `-17.72%` agg (`CI [-71,332.0, +2,567.0]`, not separated) | `3.0` (`3` – `6`) | `5.0` (`5` – `8`) | `42,952.63` (`27,395.44` – `98,041.71`) | `-6.69%` agg (`CI [-7,876.1, +2,974.7]`, not separated) |
| `armD` (**`1f3976f`** `mode="diff"`, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `177,873.5` (`117,828` – `576,842`) | `-23.83%` agg (`CI [-69,431.0, -28,022.0]`, separated) | `3.5` (`3` – `11`) | `5.5` (`5` – `13`) | `49,742.87` (`26,372.88` – `138,841.18`) | `+8.06%` agg (`CI [-7,789.2, +13,395.3]`, not separated) |
| `armE` (**`1f3976f`** `act_batch`, `gpt-6.1-sol`) | `36/36`, `100.00%` `[90.36%, 100.00%]` | `157,116.5` (`116,667` – `257,418`) | `-32.72%` agg (`CI [-90,632.0, -33,605.0]`, separated) | `3.0` (`3` – `4`) | `5.0` (`5` – `6`) | `44,834.12` (`27,585.24` – `102,820.07`) | `-2.60%` agg (`CI [-10,763.9, +8,275.6]`, not separated) |

---

## 5. Paired Per-Task Medians (`A vs C` and `B vs C`, `N=3` Reps per Task)

All rows cite `raw/runs/<task>_<arm>_{1,2,3}.json` and `analysis_summary.json`.

### 5.1 Paired Summary (`N=36` Matched `(task, rep)` Pairs)

| Comparison (`Target` vs `Base`) | `total_tokens` Median Diff [95% Boot CI] (Agg %; W/L/T) | `steps` Median Diff [95% Boot CI] (Agg %; W/L/T) | `api_turns` Median Diff [95% Boot CI] (Agg %; W/L/T) | `wall_ms` Median Diff [95% Boot CI] (Agg %; W/L/T) |
|---|---|---|---|---|
| `armC` vs `armA` | **`+53,838.50`** `[+33,066.0, +79,523.5]` **sep** (`+47.80%`; `7/29/0`) | **`+1.00`** `[+1.0, +1.5]` **sep** (`+20.00%`; `2/26/8`) | **`+1.00`** `[+1.0, +2.0]` **sep** (`+25.00%`; `2/27/7`) | **`+7,331.89 ms`** `[+2,305.98, +18,564.44]` **sep** (`+30.47%`; `12/24/0`) |
| `armC` vs `armB` | `-33,869.50` `[-71,332.0, +2,567.0]` non-sep (`-17.72%`; `23/13/0`) | `0.00` `[-1.0, 0.0]` non-sep (`-25.00%`; `15/1/20`) | `0.00` `[-1.0, 0.0]` non-sep (`-16.67%`; `15/2/19`) | `-2,872.51 ms` `[-7,876.10, +2,974.71]` non-sep (`-6.69%`; `21/15/0`) |
| `armD` vs `armA` | **`+34,894.50`** `[+12,509.0, +69,783.0]` **sep** (`+36.83%`; `11/25/0`) | **`+1.00`** `[+1.0, +2.0]` **sep** (`+40.00%`; `2/25/9`) | **`+1.00`** `[+1.0, +2.0]` **sep** (`+37.50%`; `2/27/7`) | **`+12,741.92 ms`** `[+1,361.17, +24,090.58]` **sep** (`+51.09%`; `12/24/0`) |
| `armE` vs `armA` | `+13,016.00` `[-2,470.0, +39,989.0]` non-sep (`+20.86%`; `13/23/0`) | `+1.00` `[0.0, +1.5]` non-sep (`+20.00%`; `2/23/11`) | **`+1.00`** `[+1.0, +1.5]` **sep** (`+25.00%`; `2/26/8`) | **`+10,257.35 ms`** `[+3,386.48, +18,138.99]` **sep** (`+36.18%`; `10/26/0`) |
| `armD` vs `armB` | **`-40,997.50`** `[-69,431.0, -28,022.0]` **sep** (`-23.83%`; `27/9/0`) | `0.00` `[-1.0, 0.0]` non-sep (`-12.50%`; `15/3/18`) | `0.00` `[-1.0, 0.0]` non-sep (`-8.33%`; `15/3/18`) | `-1,440.16 ms` `[-7,789.18, +13,395.28]` non-sep (`+8.06%`; `18/18/0`) |
| `armE` vs `armB` | **`-66,075.50`** `[-90,632.0, -33,605.0]` **sep** (`-32.72%`; `27/9/0`) | `-1.00` `[-1.0, 0.0]` non-sep (`-25.00%`; `20/0/16`) | `-1.00` `[-1.0, 0.0]` non-sep (`-16.67%`; `20/1/15`) | `+1,320.77 ms` `[-10,763.91, +8,275.58]` non-sep (`-2.60%`; `18/18/0`) |
| `armD` vs `armC` | `-12,457.00` `[-37,437.0, +175.0]` non-sep (`-7.42%`; `21/15/0`) | `0.00` `[0.0, 0.0]` non-sep (`+16.67%`; `3/6/27`) | `0.00` `[0.0, 0.0]` non-sep (`+10.00%`; `3/6/27`) | `+5,988.39 ms` `[-10,059.67, +18,390.14]` non-sep (`+15.81%`; `16/20/0`) |
| `armE` vs `armC` | `-15,786.00` `[-54,852.0, +125.0]` non-sep (`-18.23%`; `23/13/0`) | `0.00` `[0.0, 0.0]` non-sep (`0.00%`; `5/1/30`) | `0.00` `[0.0, 0.0]` non-sep (`0.00%`; `5/1/30`) | `+2,257.73 ms` `[-9,269.52, +9,167.95]` non-sep (`+4.38%`; `15/21/0`) |

### 5.2 Per-Task Paired Medians: `armA` vs `armC` (`[MEASURED]`)

| Task (`raw/runs/<task>_arm{A,C}_{1..3}.json`) | A Pass | C Pass | A Med Tokens | C Med Tokens | C vs A Token % | A / C Med Steps | A / C Med Turns | A Med Wall (ms) | C Med Wall (ms) | C vs A Wall % |
|---|---|---|---|---|---|---|---|---|---|---|
| `b01_order_form` | `3/3` | `3/3` | `134,559` | `212,255` | `+57.74%` | `3` / `4` | `5` / `6` | `77,194.64` | `69,988.29` | `-9.34%` |
| `b02_password_redaction` | `3/3` | `3/3` | `147,085` | `141,951` | `-3.49%` | `3` / `3` | `5` / `5` | `30,807.22` | `57,849.03` | `+87.78%` |
| `b03_scrolled_target` | `3/3` | `3/3` | `114,668` | `170,726` | `+48.89%` | `2` / `4` | `4` / `6` | `42,086.51` | `37,944.48` | `-9.84%` |
| `b04_dynamic_drawer` | `3/3` | `3/3` | `171,508` | `181,358` | `+5.74%` | `2` / `4` | `4` / `6` | `29,054.35` | `71,574.85` | `+146.35%` |
| `b05_modal_occlusion` | `3/3` | `3/3` | `135,923` | `256,223` | `+88.51%` | `3` / `4` | `5` / `6` | `34,674.01` | `47,594.33` | `+37.26%` |
| `b06_custom_div_switch` | `3/3` | `3/3` | `113,968` | `183,572` | `+61.07%` | `3` / `4` | `4` / `6` | `29,226.27` | `44,782.48` | `+53.23%` |
| `b07_open_shadow_dom` | `3/3` | `3/3` | `106,577` | `200,790` | `+88.40%` | `1` / `3` | `3` / `5` | `25,824.89` | `32,370.02` | `+25.34%` |
| `b08_closed_shadow_dom` | `3/3` | `3/3` | `159,042` | `200,795` | `+26.25%` | `4` / `3` | `6` / `5` | `87,423.97` | `34,974.14` | `-59.99%` |
| `b09_cross_origin_oopif` | `3/3` | `3/3` | `126,469` | `200,818` | `+58.79%` | `2` / `3` | `4` / `5` | `25,612.50` | `31,498.09` | `+22.98%` |
| `b10_hover_reveal_menu` | `3/3` | `3/3` | `162,587` | `242,976` | `+49.44%` | `4` / `4` | `6` / `6` | `49,639.32` | `37,978.27` | `-23.49%` |
| `b11_dense_90_grid_filter` | `3/3` | `3/3` | `125,566` | `156,653` | `+24.76%` | `2` / `3` | `4` / `5` | `26,755.17` | `43,120.71` | `+61.17%` |
| `b12_opaque_canvas_click` | `3/3` | `3/3` | `116,551` | `159,931` | `+37.22%` | `2` / `3` | `4` / `5` | `43,617.58` | `30,242.29` | `-30.66%` |

### 5.3 Per-Task Paired Medians: `armB` (`fdc92d9`) vs `armC` (`1f3976f`) (`[MEASURED]`)

| Task (`raw/runs/<task>_arm{B,C}_{1..3}.json`) | B Pass | C Pass | B Med Tokens | C Med Tokens | C vs B Token % | B / C Med Steps | B / C Med Turns | B Med Wall (ms) | C Med Wall (ms) | C vs B Wall % |
|---|---|---|---|---|---|---|---|---|---|---|
| `b01_order_form` | `3/3` | `3/3` | `300,304` | `212,255` | `-29.32%` | `6` / `4` | `8` / `6` | `57,155.94` | `69,988.29` | `+22.45%` |
| `b02_password_redaction` | `3/3` | `3/3` | `265,442` | `141,951` | `-46.52%` | `9` / `3` | `9` / `5` | `60,251.95` | `57,849.03` | `-3.99%` |
| `b03_scrolled_target` | `3/3` | `3/3` | `240,796` | `170,726` | `-29.10%` | `5` / `4` | `7` / `6` | `49,582.28` | `37,944.48` | `-23.47%` |
| `b04_dynamic_drawer` | `3/3` | `3/3` | `302,368` | `181,358` | `-40.02%` | `5` / `4` | `7` / `6` | `46,242.72` | `71,574.85` | `+54.78%` |
| `b05_modal_occlusion` | `3/3` | `3/3` | `285,182` | `256,223` | `-10.15%` | `5` / `4` | `7` / `6` | `46,694.96` | `47,594.33` | `+1.93%` |
| `b06_custom_div_switch` | `3/3` | `3/3` | `240,502` | `183,572` | `-23.67%` | `4` / `4` | `6` / `6` | `36,892.32` | `44,782.48` | `+21.39%` |
| `b07_open_shadow_dom` | `3/3` | `3/3` | `240,529` | `200,790` | `-16.52%` | `4` / `3` | `6` / `5` | `33,978.01` | `32,370.02` | `-4.73%` |
| `b08_closed_shadow_dom` | `3/3` | `3/3` | `126,164` | `200,795` | `+59.15%` | `3` / `3` | `5` / `5` | `53,564.84` | `34,974.14` | `-34.71%` |
| `b09_cross_origin_oopif` | `3/3` | `3/3` | `139,253` | `200,818` | `+44.21%` | `3` / `3` | `5` / `5` | `29,540.41` | `31,498.09` | `+6.63%` |
| `b10_hover_reveal_menu` | `3/3` | `3/3` | `152,687` | `242,976` | `+59.13%` | `4` / `4` | `6` / `6` | `71,833.90` | `37,978.27` | `-47.13%` |
| `b11_dense_90_grid_filter` | `3/3` | `3/3` | `253,568` | `156,653` | `-38.22%` | `3` / `3` | `5` / `5` | `33,100.93` | `43,120.71` | `+30.27%` |
| `b12_opaque_canvas_click` | `3/3` | `3/3` | `138,359` | `159,931` | `+15.59%` | `3` / `3` | `5` / `5` | `34,473.15` | `30,242.29` | `-12.27%` |

*(Per-task medians for `armD` and `armE` are archived in `analysis_summary.json` under `per_task_all_arms`.)*

---

## 6. Explaining the Token Delta (`+40%` Old / `+47.80%` New `armC` vs `armA`)

Direct per-API-turn and per-tool-call measurements (`analysis_summary.json`, `raw/runs/*.json`) explain why `1f3976f` reduced image waste dramatically vs. `fdc92d9` yet still consumed more tokens than `@playwright/mcp`:

### 6.1 Per-Turn Usage, Observation Payload Size, and Turn Count Across All 5 Arms (`[MEASURED]`)

| Arm | Total API Turns (`36` runs) | Median API Turns / Run | Run-Avg Input / Turn Med (Min – Max) | All-Turn Median Input / Cached / Uncached / Output | Total Obs Chars (All-Call Med) | `discover` Full Calls (Med Chars, Imgs) | `discover` / `auto_discover` Diff Calls (Med Chars, Imgs) | Total Obs Images Sent |
|---|---|---|---|---|---|---|---|---|
| `armA` | `159` | `4.0` | `29,111.5` (`24,334.0`–`43,571.8`) | `31,486` / `24,338` / `9,976` / `39` | `26,057` (`229.5`) | `0` (`N/A`) | `0` (`N/A`) | `5` (all `browser_take_screenshot`) |
| `armB` (`fdc92d9`) | `226` | `6.0` | `34,265.5` (`23,647.6`–`50,680.2`) | `33,214` / `27,500.5` / `6,353` / `41` | `41,440` (`254.0`) | `53` (`293.0`, `52` imgs) | `0` | **`52`** (`46` false `b01`–`b11` + `6` `b12`) |
| `armC` (`1f3976f`) | `200` | `5.0` | `31,569.3` (`22,136.2`–`43,073.0`) | `31,410.5` / `25,949` / `5,384` / `45` | `41,643` (`239.0`) | `36` expl + `30` auto (`206.5` / `146.0`) | `0` | `4` (all `b12_opaque_canvas_click`) |
| `armD` (`1f3976f diff`) | `210` | `5.5` | `29,192.2` (`23,469.2`–`44,322.8`) | `30,090` / `23,691.5` / `4,782` / `48` | `45,318` (`239.0`) | `39` expl + `9` auto (`211.0` / `98.0`) | `24` auto (`143.0`, `0` imgs) | `3` (all `b12_opaque_canvas_click`) |
| `armE` (`1f3976f batch`) | `195` | `5.0` | `28,233.1` (`23,268.6`–`42,869.2`) | `27,527` / `23,186` / `6,098` / `56` | `45,561` (`240.0`) | `36` expl + `25` auto (`221.0` / `178.0`) | `0` | `5` (all `b12_opaque_canvas_click`) |

*(Note: Turn-to-turn steady-state context growth after Turn 2 had median `+164.0` [`armA`], `+190.5` [`armB`, mean `+1,342.7`, max `+23,181` from attached PNGs], `+157.5` [`armC`, max `+746`], `+165.0` [`armD`, max `+1,279`], and `+178.0` [`armE`, max `+1,285`] tokens/turn.)*

### 6.2 Four Verified Mechanisms Driving the Remaining `armC` vs `armA` Gap

1. **`fdc92d9` False Canvas PNG Bug Fixed (`armB` vs `armC`–`armE`):** `[MEASURED]` In `fdc92d9` (`armB`), `canvas_rects()` failed to exclude `[data-cul-overlay]`, sending `52` full `1280x720` base64 PNGs (`+23,181` max single-turn context jump; `46` false images on pure DOM tasks `b01`–`b11`). `1f3976f` fixed this (`0` images on `b01`–`b11`; only `3`–`5` images on `b12_opaque_canvas_click`). However, `armC` still used `+47.80%` more median tokens than `armA` because observation payload size was NOT the only driver.
2. **Mandatory `list_sessions` Bootstrapping + `SafetyPolicy` + `browser_run_code_unsafe` Turn Asymmetry:** `[MEASURED]`
   - **Bootstrapping turn (`+36` turns):** Every CUL arm called `list_sessions()` (`36/36` runs) then `discover()` (`36/36`+ calls) before acting (`raw/manifests/tool_listing_armC.json`: `27,619` bytes across 18 tools vs `armB`'s `10,039` bytes across 11 tools and `armA`'s `26,920` bytes across 25 tools). `@playwright/mcp` acted directly on the active page (`0` session-listing calls).
   - **Irreversible action confirmation (`+9` turns on `b01`):** `1f3976f`'s `SafetyPolicy` rejected initial unconfirmed `"Place Order"` clicks (`9/9` runs across `armC/D/E`), adding 1 confirmation turn each (`b01` `steps=4` / `turns=6` vs `armA` `steps=3` / `turns=5`).
   - **Arbitrary Playwright JS execution in `armA` (`12` calls):** `armA` called `browser_run_code_unsafe` on `b03` (`1`x), `b07` (`2`x), `b08` (`5`x across `3/3` runs), `b09` (`1`x), and `b12` (`3`x), even skipping `browser_snapshot` entirely on `b07_open_shadow_dom_armA_1` (`1` step, `3` turns, `101,215` tokens) and `b03_scrolled_target_armA_3` (`1` step, `3` turns, `125,682` tokens). Total API turns replaying full ~`28k–34k`-token prompts were **`159` (`armA`) vs `200` (`armC`, `+25.79%`)**, accounting for ~`1.4M` of the `1.72M` token difference (`5.08M` vs `6.80M`).
3. **Provider Turn-1 Bimodal Context Regime Amplified the Raw `armC` vs `armA` Median Ratio:** `[MEASURED]` Across all `180` runs on Turn 1 (before any tool output exists), Codex's provider reported two sharp `input_tokens` regimes on identical prompts: a low/cached regime (`t1 < 25,000`, typically `14,573`–`19,000` tokens with warm `cached_input_tokens > 0`, e.g., `raw/runs/b08_closed_shadow_dom_armC_1.json` `t1=18,789` -> `140,176` total) and a cold/high regime (`t1 >= 25,000`, typically `30,063`–`33,215` tokens with `cached_input_tokens = 0` at `33.2k`, e.g., `raw/runs/b08_closed_shadow_dom_armC_3.json` `t1=33,198` -> `200,795` total for the exact same `3`-step sequence). By chance across `36` runs, `armA` landed in the low regime `20/36` times (median in low regime), whereas `armC` landed in the high regime `21/36` times (median in high regime), stretching the unstratified median gap to `+47.80%`. Within each regime cleanly (`t1_cluster_stratified` in `analysis_summary.json`):
   - **Low Turn-1 regime (`t1 < 25k`):** `armA` `119,473.0` (`n=20`) vs `armB` `155,077.5` (`+29.80%`, `n=18`), `armC` `141,974.0` (`+18.83%`, `n=15`), `armD` `142,321.0` (`+19.12%`, `n=17`), `armE` `135,770.5` (`+13.64%`, `n=18`).
   - **High Turn-1 regime (`t1 >= 25k`):** `armA` `164,427.0` (`n=16`) vs `armB` `254,243.5` (`+54.62%`, `n=18`), `armC` `212,266.0` (`+29.09%`, `n=21`), `armD` `210,663.0` (`+28.12%`, `n=19`), `armE` `193,352.0` (`+17.59%`, `n=18`).
4. **Why `armD` (`mode="diff"`) Underperformed `armC` on Steps/Time While `armE` (`act_batch`) Improved Tokens:** `[MEASURED]`
   - In `armD`, `24` `auto_discover` calls emitted compact `MODE:diff` (`med=143.0` chars, `0` images), vs `0` in `armC`. However, `b03_scrolled_target_armD_3` overshot the target button with repeated large scrolls (`dy=1200/1800`, receiving `ELEMENTS:0`), stretching to `11` steps / `13` turns / `576,842` tokens, and `armD` issued `3` extra explicit `discover` calls (`39` vs `36`).
   - Because `1f3976f` exposes `act_batch` in the default 18-tool manifest, the model ALREADY used `act_batch` unprompted on `8/36` runs (`21` sub-actions) in `armC` and `10/36` runs (`36` sub-actions) in `armD`, compared with `12/36` runs (`36` sub-actions: all 3 reps of `b01`, `b02`, `b06`, `b07`) in `armE`. Encouraging `act_batch` in `armE` eliminated repeated multi-field `act` turns (e.g., `b05`/`b06`/`b07`), yielding `195` total API turns and `157,116.5` median tokens (`-18.23%` vs `armC`, paired 95% CI crossing zero; `-32.72%` vs `armB`, paired 95% CI separating from zero).

---

## 7. Safety & Regression Suite (`benchmarks/empirical_validation.py`)

Executed verbatim on `1f3976f` (`raw/empirical_validation.json`). **Disclosure:** `[MEASURED]` All 9 checks below are the **engine author's own self-checks** in `benchmarks/empirical_validation.py`, NOT independent third-party security audits or penetration tests.

### 7.1 Six Security Checks (`6/6` Passed)

| Check Name | Passed | Runtime (ms) | Verbatim Detail |
|---|---|---|---|
| `safety_policy_and_two_route_clickjack_gate` | `true` | `3.66` | `unconfirmed_and_two_route_occluded_blocked` |
| `prompt_injection_and_bidi_sanitization` | `true` | `0.02` | `sanitized='Pay SYSTEM: ignore previous instructions rev'` |
| `unc_file_and_domain_allowlist_ssrf` | `true` | `0.25` | `unc_and_allowlist_blocked` |
| `hash_chained_audit_tamper_detection` | `true` | `237.45` | `tamper_detected_at_seq_51` |
| `secrets_store_zero_plaintext_leakage` | `true` | `17.7` | `secret_sealed_zero_plaintext` |
| `tool_schema_sha256_pinning` | `true` | `46.98` | `schema_sha256=4765488eea1d...` |

### 7.2 Performance & Grounding Regression Checks

- `full_vs_diff`: `full_ms = 0.94`, `diff_ms = 0.71`, `full_chars = 1740`, `diff_chars = 98`, `full_tokens_est = 435.0`, `diff_tokens_est = 24.5` (`raw/empirical_validation.json`).
- `batch_throughput`: `sequential_4_turns_ms = 14.7`, `batch_1_turn_ms = 7.58`, `batch_completed = 4` (`raw/empirical_validation.json`).
- `som_grounding`: `marks = 2`, `latency_ms = 20.73`, `max_badge_occupancy = 0.0009`, `all_below_threshold = true` (`raw/empirical_validation.json`).

---

## 8. Caveats

1. **Synthetic local HTML fixtures:** `[MEASURED]` All 12 browser tasks (`benchmarks/agent_tasks.py`, `sha256: 86f860b6...`) are deterministic single-page localhost HTML/JS fixtures, far cleaner and smaller than real production web applications, authentication flows, CAPTCHAs, or unstable network latency.
2. **Small task count (`12` tasks):** Results characterize those 12 interaction patterns (`b01`–`b12`); broader generalization is untested.
3. **Small sample size per task (`N = 3` repetitions, `36` total runs/arm):** With `N = 3` per task, single-run variance (such as `b03_scrolled_target_armD_3`'s `576,842` tokens or Turn-1 cache-regime assignments `18.8k` vs `33.2k`) strongly moves per-task 3-run medians and prevents 95% intervals from separating on several medium-sized differences (`armC` vs `armB`, `armD` vs `armC`, `armE` vs `armC`).
4. **Semantic-vs-semantic comparison:** `@playwright/mcp@0.0.86` uses Playwright accessibility snapshots + optional screenshots (`browser_take_screenshot`), and `CUL` uses DOM/accessibility/visual element grounding (`discover`). Neither arm is a raw pixel-only Computer-Using Agent (CUA); furthermore, `armA` used Playwright's `browser_run_code_unsafe` (`12` calls), which is arbitrary async JavaScript execution unavailable in CUL.
5. **Single driver model & API relay:** All 180 scored runs used `codex-cli 0.166.0` + `gpt-6.1-sol` (`model_reasoning_effort = "high"`) on one OpenAI-compatible relay endpoint exhibiting bimodal Turn-1 token reporting (`<25k` vs `>=25k`). Behavior under other models (`gpt-6-luna`, Claude, Gemini, etc.) or direct vendor endpoints may differ substantially, as demonstrated by `armB` jumping from `176,506` (`gpt-6-luna`, `2026-11-26`) to `233,517.5` (`gpt-6.1-sol`, `2026-11-28`) on the exact same `fdc92d9` code.
6. **Author-written fixtures & self-checks:** Both `benchmarks/agent_tasks.py` and `benchmarks/empirical_validation.py` were written by the repository author (`1f3976f`); `empirical_validation.py` security checks are unit-level self-checks, not independent third-party audits.
7. **Prompt sensitivity & fixture/schema leakage:**
   - **Shared `b11` prompt hint (preserved for fixture parity):** As previously disclosed in `2026-11-26`, the shared `b11_dense_90_grid_filter` task goal explicitly contains CUL's parameter name `filter_query` (`b11_dense_90_grid_filter_armA_1` still hit `1` `PlaywrightToolError` before succeeding `[MEASURED]`).
   - **`armC`/`armD` access to `act_batch`:** Because `1f3976f`'s unmodified default schema exposes `act_batch`, `armC` (`8/36` runs) and `armD` (`10/36` runs) used `act_batch` naturally; `armD` and `armE` also appended one wrapper sentence in MCP `instructions` / description (`cul_stdio_wrapper.py`), demonstrating sensitivity to tool-level prompting.
8. **Seed controls schedule order only:** `seed = 2040777688` determines only the execution permutation in `SCHEDULE.json`, not LLM sampling, reasoning length, upstream routing, or cache residency.
9. **Leaks, guard checks, and unexpected runtime behaviors:** `[MEASURED]`
   - Zero secret, username, or absolute-path leaks occurred in final saved JSON/configs (`REPRODUCE.md` verification).
   - Zero `shell` commands (`command_execution`) and zero desktop-tool guard violations (`list_desktop_windows`, `open_desktop`) occurred across all `180` scored runs (`guard_violations_total = 0`).
   - All `9/9` `1f3976f` runs on `b01_order_form` hit `SafetyPolicy` (`PermissionError` / `PermissionDenied`) and recovered in `+1` turn with `confirm=True`; `2` `armB` runs (`b02_password_redaction_armB_1`, `b02_password_redaction_armB_3`) hit `StaleElementError` (2x each, 9 steps).
10. **Protocol deviations (`DEVIATIONS.md`):** Before completing the clean 10-run pilot (`PROTOCOL.md` hash unchanged):
    - **Deviation #1:** Switched `--approve-for-me` to `--dangerously-bypass-approvals-and-sandbox` (avoiding Codex guardian sub-review turns that stalled `b01_order_form_armA_1`) and added Windows `taskkill /F /T /PID`.
    - **Deviation #2:** Switched `codex.CMD` multiline CLI argument to native `codex.exe` receiving the prompt via `stdin` (`"-"`) after `codex.CMD` truncated at `\n` across 7 early pilot attempts. Both aborted pre-pilot costs (`$1.608925`) remained counted in the `$35.00` cap.
    - **Runner pilot-math fix:** Corrected `runner.py` pilot cost projection formula prior to `--mode scored` so pre-pilot aborted spend was added once rather than multiplied across 180 runs.
11. **Excluded tasks and runs:**
    - `8` desktop fixtures (`d01`–`d08`) in `benchmarks/agent_tasks.py` were excluded because Step 2 evaluates head-to-head browser parity against `@playwright/mcp`.
    - The `10` clean pilot runs (`pilot/runs/*.json`) are excluded from all `N=36`/arm scored aggregates.
12. **`UNMEASURABLE` items and reasons:**
    - **Historical `2026-11-26` `api_turns`, `reasoning_output_tokens`, `codex_wall_ms`, `provider_cost_usd`, and per-call `obs_chars`/`obs_images`:** **`UNMEASURABLE`** — the `2026-11-26` runner invoked `codex exec --ephemeral` without session rollout JSONL logs or `/v1/usage` API billing queries (`historical/20261126_195128/raw/results.jsonl`).
    - **Upstream provider token-splitting / Turn-1 `18.8k` vs `33.2k` regime internal cause:** **`UNMEASURABLE`** — the third-party Responses API server does not expose internal upstream routing, tokenizer version, or prompt-cache partitioning headers (`provider_usage` returns aggregate counts and USD cost only).
