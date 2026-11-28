# Protocol Deviations & Post-Run Analysis Log (`2026-11-28-cul02-rematch`)

The frozen `PROTOCOL.md` (`sha256: d070a2ac3b8b5318223ef1c3c8fde5757900caf64f98df36617f3e5c3bd44c19`) and `runner.py` executed with **zero deviations** across all `6` pilot runs and all `108` scored runs (`0` retries, `0` crashes).

## Post-Run Analysis Adjustments (`analyze.py` only)

1. **`None`-safe `turn.completed` token aggregation:**
   - **Cause:** Out of `36` scheduled `armC` runs, `4` ended with `turn.completed` absent (`total_tokens = None`): `2` step-0 API timeouts (`b06_custom_div_switch_armC_1`, `b07_open_shadow_dom_armC_3`), `1` allowlist `guard_violation` abort (`b12_opaque_canvas_click_armC_2`), and `1` passing run where `codex.exe` exited `1` after task completion (`b03_scrolled_target_armC_2`).
   - **Adjustment:** Updated `analyze.py` (post-hoc analysis script only; no raw logs or CUL source altered) to skip `None` entries when computing `turn.completed` token medians (`n=32` `armC` runs / `32` matched pairs) while retaining all `36` runs/arm in success, step, turn, wall-time, and USD cost denominators. Both rollout-token sensitivity checks (`n=33` passes and `n=34`) are reported in `REPORT.md`.
2. **Pre-existing `errors_by_type` parsing behavior (`runner.py` kept verbatim):**
   - On `b01_order_form_armC_1..3`, `SafetyPolicy` returned a `PermissionDenied` JSON block plus a second `REV:N` text block, so `runner.py`'s `\n`-joined `json.loads()` parser did not populate `errors_by_type` for those `3` interceptions (whereas transcripts verify all `3/3` occurred and recovered cleanly on the `confirm=True` retry). `runner.py` was left unmodified to match `2026-11-28-hardened`.
