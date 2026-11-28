# Computer Use Lite — Engine Efficiency Proposals (`post-0.2` Evidence-Driven Roadmap)

> [!NOTE]
> **Proposal Status:** Design proposals only (`unimplemented` in `src/`). None of Proposals 1–3 below are shipped yet; they complement the immediate Part A image-delivery fix (`fix/cul02-first-obs-image`) and Part B `session_id` / `list_sessions()` elimination (`feat/cul02-session-id-efficiency`).

---

## 1. Observed Baseline & Why the Token Gap Remained Open

Across the **frozen 108-run rematch** (`benchmarks/results/2026-11-28-cul02-rematch`, `gpt-6.1-sol`, `12` browser tasks × `3` reps × `3` arms, protocol `sha256: d070a2ac3b8b5318223ef1c3c8fde5757900caf64f98df36617f3e5c3bd44c19`):

| Arm | Success Rate | Median Total Tokens (`n`) | Paired Delta vs `armA` (`n=32`) | Median Wall Time *(confounded)* | Total Spend (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`armA` (`@playwright/mcp@0.0.86`)** | `36/36` (`100.0%`) | `130,303.0` (`n=36`) | — | `29,364.0 ms` (`2.0` steps med / `4.0` API turns med) | `\$4.0380` |
| **`armB` (`CUL 0.1` @ `fdc92d9`)** | `36/36` (`100.0%`) | `201,114.0` (`n=36`) | — | `51,065.2 ms` (`4.0` steps med / `6.0` API turns med) | `\$5.0269` |
| **`armC` (`CUL 0.2` @ `333c257` default)** | `33/36` (`91.7%`) | `158,371.0` (`n=36`, `n=32` tok) | **`+21,375.0` tokens** (`CI95 [+3,973.0, +35,033.0]`, **`+17.68%` agg**, **`+21.54%` arm med**) | `46,956.9 ms` (`3.0` steps med / `5.0` API turns med) | `\$4.9150` |

* **Gap Status:** `CUL 0.2` cut median tokens by **`-21.25%`** vs `CUL 0.1` (`201,114 -> 158,371`), yet **the gap vs `@playwright/mcp@0.0.86` is NOT closed** (`+21.54%` overall median, `+17.68%` matched-pair median diff `+21,375` tokens, `22/32` pairs higher on `armC`).
* **Fairness Caveat:** In `2026-11-28-cul02-rematch`, `armA` (`@playwright/mcp@0.0.86`) called `browser_run_code_unsafe` **`12` times across `12/36` runs**, whereas `armC` ran with default flags (`CUL_ENABLE_RUN_JS=0`, `CUL_ENABLE_JS_QUERY=0`).
* **Dominant Cost Multiplier (`per_turn_usage`):** Each LLM turn in both `armA` and `armC` pays a median **`~30,090`–`30,097` base input tokens** on Step 0 (`min 14,580`, `max 33,220`) before growing with conversation history. Therefore, **every extra MCP round trip costs `~30k+` tokens**.
* **Tool-Call Breakdown (`armC`, `108` tool calls / `109` steps vs `armA` `84` tool calls):**
  * `navigate`: `36` | `act`: `34` | `list_sessions`: **`14` (`14/36` runs)** | `act_batch`: `11` (`39` total `batch_sub_actions`, mean `1.08`/run) | `scroll`: `3` | `hover`: `3` | `find`: `3` | `click_at`: `3` | `inspect`: `1`.
  * Removing the unnecessary `list_sessions()` round trips (`14/36` runs) via inline `session_id` / `active_session_ids` + prompt/skill guidance (`Part B`) addresses the lowest-risk turn overhead first. Closing the remaining **`+1` step / `+1` turn gap** and per-observation payload weight requires the three engine proposals below.

---

## 2. Proposal 1 — Deferred Catalog / Default `mode="diff"` Observation Delta

### Evidence
* On `2026-11-28-hardened` (`n=180`), `armD` (which set `discover(mode="diff")` after the initial full snapshot without `navigate(action="observe")` unification) reduced median token overhead vs `armA` from `+47.80%` (`armC` @ `1f3976f`) down to **`+20.9%`** (though confidence intervals still overlapped `armC` under `1f3976f`).
* In `2026-11-28-cul02-rematch`, `armC` (`333c257`) emits **full `REV:N` element catalogs on every post-action `auto_discover=True`**, including unchanged headers, static navigation links, and unchanged form fields across multi-step workflows (`b01_order_form`, `b02_password_redaction`, `b05_modal_occlusion`, `b11_dense_90_grid_filter`). Notice `b01_order_form` (`4` vs `3` steps: `+23.21%` tokens) and `b11_dense_90_grid_filter` (`3` vs `2` steps: `160,518` vs `114,933` tokens, `+39.66%`) pay repeated full catalogs on every discovery step.

### Design
* Keep **first observation (`open_*` / first `navigate(action="observe")` / full page reload / URL change)** as **`mode="full"`**.
* Default **post-mutation `auto_discover=True` on same-URL interactions (`act`, `act_batch`, `hover`, `scroll`, `press_key`)** to **`obs_mode="diff"`** (or emit `[ADDED] / [CHANGED] / [REMOVED]` `eN` deltas + total surviving element count, plus an explicit `mode="full"` opt-out on `navigate(action="observe")` and `find()`).
* Preserve the complete element catalog inside `Api.resolver` in memory so `act(eN)` and `inspect(eN)` can still target surviving unchanged IDs without extra round trips.

### Expected Effect
* Shrinks post-action `[text 1]` observation payloads on dense DOMs (e.g. `90+` element grids like `b11` and multi-field forms like `b01`) by **~40–70% observation characters per follow-up turn** (`expected`, subject to benchmark verification), lowering cumulative conversation growth across `3–5`-step tasks without removing safety metadata.

### Risks & Mitigations
* **Stale mental model if the agent forgets an unchanged earlier `eN`:** Mitigate by retaining high-signal focus/target context, emitting `[UNCHANGED_COUNT:N]`, and automatically falling back to `full` if `>=50%` of elements mutated, if URL/origin changed, or on any `StaleElementError` / `ElementNotFound` recovery payload (`_attach_recovery_to_exc` MUST always emit `mode="full"`).
* **Safety invariant:** Never elide newly revealed security boundaries (`DIALOG_ALERT`, `FG_MATCH:false`, `[UNTRUSTED_UI_TEXT]` title shifts, confirmation targets, or blind regions).

---

## 3. Proposal 2 — Compact Observation & Action-Result Wire Contract

### Evidence
* Live inspection of `cul` MCP responses (`build_server()` on local HTML fixtures) shows every `act(..., auto_discover=True)` call returns two `TextContent` blocks containing repeated verbose keys:
  * `[text 0]` JSON repeats `"verification_scope":"same_frame_verified"` at both top-level and inside `mechanism`, full `"after_state":{"focus":...,"target_value":"ro=0:chk=:exp=:prs=:sel=:open=:len=0:h=","target_readonly":false}`, plus `"mechanism":{"x":...,"y":...}` unrounded floats.
  * `[text 1]` repeats `LATENCY_MS`, `TOKENS_EST`, verbose `blind0|...|crop -> <temp_path>` disk paths (useless to an LLM that already receives inline `ImageContent` and cannot safely read host temp paths), and verbose pipe-separated action lists (`click,type`) on every element line.
  * In `b06_custom_div_switch` (`armA` `217,929` vs `armC` `165,588.5`, `-24.0%`) and `b04_dynamic_drawer` (`-3.91%`), `armC` won when turns matched or beat `armA`; where `armC` lost (`b03_scrolled_target` `+29.92%`, `b05_modal_occlusion` `+27.80%`, `b07_open_shadow_dom` `+54.56%`), extra observation + step JSON accumulated in multi-turn history.

### Design
* **Compact `after_state` & omission of empty/default flags:** Only include `ro`, `chk`, `exp`, `sel`, `open`, `val` keys in `after_state` when non-empty/truthy (`chk=true`, `ro=true`, `val=...`), and emit `"verification_scope"` once (avoid duplicating it in both top-level summary and `mechanism`).
* **Round coordinates & omit host temp crop paths from MCP text lines:** Round floats (`254.9`, not `254.89999999999998`); replace `crop -> C:\...\blind_0.png` with `[image #1 attached]` or compact `box` only (keep disk crop paths in Python `Api` return values only, not in LLM prompt text!).
* **Tighten telemetry tags:** Move diagnostic-only fields (`LATENCY_MS`, `TOKENS_EST`) behind `CUL_VERBOSE_META=1` or shorten header tokens so `[text 1]` contains only actionable safety/perception state (`SESSION`, `REV`, `URL` when changed, `FG_MATCH`, `BLIND`, `OBS`).

### Expected Effect
* Removes ~150–350 bytes of non-actionable boilerplate per mutating step and eliminates unnecessary Windows temp-path strings from `[text 1]` (`expected` ~5–12% reduction in post-step transcript bloat, zero impact on determinism).

### Risks & Mitigations
* **Downstream parser compatibility:** Existing unit tests (`test_cul02_phase1.py`, `test_mcp_server.py`, `test_defect_remediation.py`) parse `REV:N`, `SESSION:<id>`, `ok`, `verified`, `revision`, and `eN|role|name|x,y,w,h|...`. Gate header/field trimming behind an explicit schema-version check and verify all `170` unit/integration tests pass without relaxing assertions.
* **Safety invariant:** Never strip `[UNTRUSTED_UI_TEXT]`, `[REDACTED]` secret masking, `FG_MATCH:false`, `confirmation_required`, `user_interrupted`, or `visual_fallback_notice`.

---

## 4. Proposal 3 — Higher `act_batch` Adoption & Bounded Multi-Action Ergonomics

### Evidence
* Despite `act_batch` being the default design in `CUL 0.2`, `armC` in `2026-11-28-cul02-rematch` executed only **`11` `act_batch` calls (`39` sub-actions, mean `1.08`/run) across `36` runs**, compared to **`34` standalone `act` calls**.
* Tasks with sequential independent inputs still fell back to serial `act` turns:
  * In `b05_modal_occlusion`, all `3/3` `armC` runs (`b05_1/2/3`) issued `2` separate `act` calls (`4` steps vs `2` on `armA`, `+27.80%` tokens).
  * In `b01_order_form`, `armC` still took `4` median steps / `6` API turns (`165,880` tokens) vs `3` steps / `5` turns on `armA` (`134,632` tokens, `+23.21%`).
  * `b03_scrolled_target` required `4` median steps (`6` API turns) on `armC` vs `1` median step (`3` API turns) on `armA` (`+29.92%` tokens), partly because models executed separate `scroll` -> `act` turns even when target scrolling or offscreen activation could be combined cleanly (`b03` also had `browser_run_code_unsafe` on `armA`).

### Design
* **Bounded composite step types in `act_batch`:** Allow `"scroll"` and `"hover"` or `"wait_ms"` cleanly (already has `"wait_ms"` / `"press_key"` / `"focus"` / `"click"` / `"type"` — document and expose optional `"scroll"` step `{action: "scroll", dy, dx}` inside `act_batch`, capped at the existing `25`-step limit and `SafetyPolicy` per-step evaluation).
* **Compact inline batchability hint in observation:** When `REV:N` contains multiple form inputs (`>=2` `textbox`/`searchbox`/`checkbox`/`combobox` controls) plus a submit control in one static form, surface a tiny 1-token hint or sharper `_SERVER_INSTRUCTIONS` example showing multi-field `act_batch` (fill + click) in one turn, while keeping `stop_on_navigation=True` and `SafetyPolicy` confirm-gating strictly enforced per step inside the batch!
* **Automatic scroll-into-view within `act()` bounds where safe:** For same-document offscreen known elements returned by `find()`/`discover()` (when unobstructed after scroll verification), test whether bounded scroll-then-verify inside `act()` eliminates the extra `scroll` -> `act` turn on long pages without weakening `verify_fresh()` occlusion/visibility guarantees.

### Expected Effect
* Eliminating `1` extra round trip per multi-field form / scroll+click flow cuts `~30k+` tokens per avoided turn (`expected` reduction of `0.5–1.0` median steps on multi-step browser tasks when combined with Part B `list_sessions()` removal).

### Risks & Mitigations
* **SafetyPolicy bypass risk inside batches:** Preserve `SafetyPolicy` Tier-2 confirm gate **per sub-step** (`act_batch` MUST continue halting before any unconfirmed `confirm=True` target or URL/tab/dialog transition, with full HMAC/hash-chained audit logging per sub-step).
* **Blind clicking after auto-scroll:** Any scroll inside an action MUST re-run visibility/compositor occlusion and bounding-box drift checks (`verify_fresh()`) *after* scroll and *before* dispatching the pointer event, failing loudly with refreshed `REV:N` if occluded (`c01`) or moved (`>2 px`).

---

## 5. Measurement Sequence Before Building Proposals 1–3

1. **First (Already Built on `fix/cul02-first-obs-image` + `feat/cul02-session-id-efficiency`):** Re-run the frozen `108`-run rematch protocol (`2026-11-28-cul02-fix-rematch`, once budget is approved) to measure the isolated effect of:
   * Part A: fixing the `IMAGES_UNCHANGED:true` pre-open suppression bug (`b12` failure root cause), and
   * Part B: exposing inline `session_id` / `active_session_ids` + removing the `14/36` `list_sessions()` calls.
2. **Then ablations for Proposals 1–3:** Gate each proposal behind an explicit flag/branch and compare paired median tokens, API turns, `36/36` parity, and `SafetyPolicy` invariants against the post-Part-A/B baseline under frozen `gpt-6.1-sol` rematch runs (strictly disabling `CUL_ENABLE_RUN_JS` in default mode, while separately reporting `armA` `browser_run_code_unsafe` usage).
