---
name: computer-use-lite
description: Drive Chromium CDP browsers and Windows UIA desktop apps via computer-use-lite's 17 core MCP tools (open_browser, list_desktop_windows, open_desktop, close_session, list_sessions, find, wait_for, inspect, act, act_batch, hover, navigate, drag_at, type_text, scroll, press_key, click_at; plus cul_reload when supervised, optional 5 verbs via CUL_ENABLE_VERBS=1, optional replay_memory via CUL_ENABLE_REPLAY=1, optional gated JS tiers js_query/run_js via CUL_ENABLE_JS_QUERY=1 / CUL_ENABLE_RUN_JS=1 [opt-in, audited, not policy-proof], optional passive crawler hints via CUL_ENABLE_CRAWLER=1, and optional legacy discover via CUL_EXPOSE_LEGACY_DISCOVER=1) or Python API (Api, BrowserSession, DesktopSession, SessionManager). Use for REV:N element maps, batched navigation-safe actions, multi-tab or drag flows, mid-session MCP supervisor reloads, blind-region crops, and recovering from StaleElementError, AmbiguousSession, ForegroundMismatch, PermissionDenied, or user_interrupted.
license: Apache-2.0
compatibility: Python 3.10+, Playwright Chromium. Desktop UIA needs Windows 10/11; Browser MCP runs cross-platform (verified Linux/WSL2).
---

# Computer Use Lite

Read the compact `REV:N` element map, batch independent UI actions, verify outcomes from dual `[JSON, REV:N]` tool responses.

Load details on demand:
- **17 core MCP tools (`18` supervised with `cul_reload`), opt-in verbs (`CUL_ENABLE_VERBS=1`), opt-in replay (`CUL_ENABLE_REPLAY=1`), opt-in passive crawler hints (`CUL_ENABLE_CRAWLER=1`), opt-in JS tiers (`CUL_ENABLE_JS_QUERY=1`, `CUL_ENABLE_RUN_JS=1` — opt-in, audited, not policy-proof), schemas, env gates, error JSON, LKG rollback**: `references/mcp_tools.md`
- **Python API (`Api`, `BrowserSession`, `DesktopSession`, `SessionManager`, `observation`, `safe_replay`, `passive_crawler`, `js_runner`), boundaries, pytest/benchmarks**: `references/python_api_and_safety.md`

## Loop

1. **Open**
   - Browser: `open_browser(url, width=1280, height=720)`. `headless=None` reads `CUL_MCP_HEADFUL=1`; pass `headless=False` if watched. Returns `SESSION:<id>` + initial `REV:N` line_map directly.
   - Desktop: `list_desktop_windows(process_name=...)` (skip minimized/offscreen placeholders; handles dynamic titles like `Blender Render -> Image Editor`), then `open_desktop(hwnd=...)` (check `FG_MATCH` / `foreground_matched` before clicking).
   - Match process, class, and title together. Never attach a browser window via UIA; use `open_browser`.
   - **Pre-attached sessions**: call read-only `navigate(action="observe")` once on Turn 1 to obtain live `REV:N` without reloading or clearing inputs (do NOT call `list_sessions()` first; single sessions auto-bind).

2. **Read the map, `session_id`, & session auto-bind.**
   - Every session-scoped response (`open_*`, `act`, `act_batch`, `find`, `wait_for`, `inspect`, `hover`, `navigate`, `scroll`, `press_key`, `click_at`, `drag_at`, `type_text`) and error payload already includes `session_id` and/or `active_session_ids`. Do NOT call `list_sessions()` on Turn 1 or after tool responses/errors when `session_id` or `active_session_ids` is present.
   - When **exactly one** session is open, `session_id` may be omitted on single-session tools (`session_auto_bind` is hash-chain audited). With 0 or 2+ sessions, omitting `session_id` fails loudly (`SessionNotFound` / `AmbiguousSession`); `close_session(session_id)` always requires explicit `session_id`.
   - Lines use `eN|role|name|x,y,w,h|actions` under `REV:N`. Use `find(query, role=...)` to search cached elements without extra captures; if controls remain missing on dense UIs, stop and report the omission instead of guessing IDs.

3. **Batch, act & navigate (`auto_discover=True` default).**
   - Prefer `act_batch(steps, stop_on_navigation=True)` for multi-step form/filter fills (up to `25` steps in one worker round trip). `act_batch` halts cleanly on URL/tab/dialog/foreground shifts (`stopped_on_navigation=True`) and bundles refreshed `REV:N`.
   - Mutating tools (`act`, `act_batch`, `hover`, `navigate`, `scroll`, `press_key`, `click_at`, `drag_at`, `type_text`) default `auto_discover=True` and return **dual `TextContent`**: `content[0]` is compact JSON (`ok`, `verified`, `revision`, `results`, etc.) and `content[1]` is the refreshed `SESSION:... \n REV:N` map (+ any blind-region PNG crops).
   - `hover(element_id, wait_ms=350)` preserves surviving sibling `eN` IDs at the new revision and appends `added` + refreshed `REV:N`.
   - `navigate(action="goto"|"back"|"list_tabs"|"switch_tab"|"close_tab"|"observe")`: `"list_tabs"` returns JSON tab metadata without bumping revision; `"observe"` reads live `REV:N` without reloading.
   - `DesktopSession.perform()` has **no `clear` parameter** (`clear=False` append is `BrowserSession`-only; Win32 uses `ValuePattern.SetValue` / `#32770` `_commit_dialog_text`).
   - `type_text(text, input_mode="unicode"|"vk_scan"|"clipboard")`: focused typing without an `element_id` (`secret_ref="secret://..."` supported cleanly).
   - `press_key(key=..., keys=[...], delay_ms=15)`: single shortcut or atomic batch (`NumpadSubtract`..`NumpadDivide` included); validates every key upfront.
   - `scroll(dy, dx, x, y)`: targeted scroll at bounded coords (or center) + refreshed `REV:N`. Unknown kwargs fail strictly (`ValueError`).
   - `cul_reload`: supervisor-only (`computer_use_lite.supervisor`, not `mcp_server`); resets ALL open `SESSION:*`/browser handles; edits to `supervisor.py` require client restart.

4. **Verify independently.** `ok` and `verified` are hints, not proof:

   | Effect | Independent Check |
   |---|---|
   | Typed text / `<select>` | `inspect(element_id)` (`readonly`, `checked`, up to `40` `options`; secrets show `"[REDACTED]"`). Choose native `<select>` via `press_key` (`Down`/`Enter`) + inspect |
   | Save, export, download | Read path & bytes from disk outside MCP |
   | Navigation / submit | Inspect dual `content[1]` `REV:N` or `navigate(action="list_tabs")` |
   | Canvas / visual state | `PrintWindow`/crop check (`WS_EX_LAYOUTRTL` bitmaps mirror horizontally; dark WinUI Mica caveat) |
   | Dialog / window switch | `list_desktop_windows(process_name=...)` |

5. **Blind regions** (`opaque_canvas`, `low_uia`): `click_at(x, y)` (or `mark_id="m1"`) strictly inside the crop and session bounds.

6. **Clean up.** Call `close_session(session_id)` explicitly on each active session (last close resets `CursorCoordinator`).

## Errors

On `isError`, read `error_type`, `recoverable`, and `next_step`:
- `StaleElementError`, `ElementNotFound`: moved `>2 px`, occluded (compositor or Win32 Z-order/cloaking in `verify_fresh`), or stale revision -> act directly on the **refreshed `REV:N` payload bundled in `content[1]`** (or call `navigate(action="observe")`).
- `PermissionDenied` with `confirmation_required: true`: `SafetyPolicy` blocked an unconfirmed irreversible target; verify target intent from the bundled `REV:N` and retry with `confirm=True` only if user-approved.
- `PermissionDenied` without `confirmation_required`: env/policy block (`CUL_MCP_ALLOW_FILE_URLS`, `CUL_MCP_ALLOW_PRIVATE_URLS`, `CUL_DESKTOP_ALLOW_SENSITIVE`, `CUL_DESKTOP_ALLOW_PROCESSES`, `CUL_ALLOWED_DOMAINS`); report and never bypass.
- `AmbiguousSession`: 2+ sessions open while `session_id` omitted -> pick the target from `active_session_ids` returned in the error and pass `session_id` directly (no `list_sessions()` needed).
- `ForegroundMismatch`: flyout/modal took focus -> `list_desktop_windows(process_name=...)`, attach dialog `hwnd` or dismiss, then `navigate(action="observe")`.
- `HumanTakeover` / `user_interrupted`: physical cursor drift or `Esc` aborted takeover -> stop cursor actions / hard stop for user handoff.
- `SessionNotFound`, `SessionLimitReached` (`MAX_SESSIONS=16`): use `active_session_ids` returned in the error (pass a valid ID, call `close_session` on idle IDs, or `open_*` when empty); reserve `list_sessions()` for inspecting full per-session targets.

## Report, don't improvise

- **New tab / popup (`opened_tab`, `tab_count`)**: call `navigate(action="list_tabs"|"switch_tab"|"close_tab", tab_index=...)`.
- **Drag and drop**: use `act(element_id, action="drag", target_element_id=...|to_x/to_y)` or `drag_at(x1, y1, x2, y2, button=...)`.
- Zero controls from a cross-origin embed, closed Shadow DOM, or a browser attached via UIA: stop and report the **discovery omission** (never guess coordinates).
- Win32 `#32770` Save As where `inspect` shows the name but the file is missing: **PARTIAL (UIA desync)**, with disk evidence.
- App launched in a non-interactive shell (invisible on interactive desktop): ask the user to start it on their desktop.

## Safety

- Preserve physical-cursor `KillSwitch` (`HUMAN TAKEOVER`), `Esc` `TakeoverGuard`, and foreground checks.
- Respect `validate_desktop_target` sensitive-app refusals (terminals, password managers, credential UIs, admin tools); never enumerate the desktop root.
- Blocked keys (`ValueError` unless `CUL_ALLOW_SYSTEM_SHORTCUTS=1`): `Win`, `LWin`, `RWin`, `Meta`, `Super`, `Command`, `Cmd`, `Alt+Tab`, `Alt+F4`, `Alt+Escape`, `Ctrl+Escape`, `Ctrl+Shift+Escape`, `Ctrl+Alt+Delete`.
- Say "observed once" for single runs and "unverified live" for fixture-only results.
