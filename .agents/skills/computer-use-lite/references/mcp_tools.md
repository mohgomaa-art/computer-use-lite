# Computer Use Lite MCP Tool Reference

Reference schema and runtime guardrails for `computer_use_lite.supervisor` (`computer-use-lite-mcp-supervised`, `19` tools, default Windows MCP installer mode) and `computer_use_lite.mcp_server` (`computer-use-lite-mcp`, `18` core tools). All defaults, clamps, and behaviors trace directly to inspected server code (`v0.2.0a0+`).

---

## Tool Inventory (`18` Core Tools + Supervisor `cul_reload`)

### Session, Lifecycle & Reload

| Tool | Schema Parameters & Defaults | Hints (`ReadOnly` / `Destructive` / `Idempotent`) | Return Format & Operational Notes |
| :--- | :--- | :--- | :--- |
| `open_browser` | `url: str`, `headless: bool \| None = None`, `width: int = 1280`, `height: int = 720`, `auto_discover: bool = True`, `user_data_dir: str \| None = None` | No / No / No | Validates URL SSRF/scheme rules (`PermissionDenied`/`ValueError`) and viewport (`200..3840` x `200..2160`). Optional `user_data_dir` launches a persistent Chromium context profile. Omitted `headless` uses `CUL_MCP_HEADFUL` (`1`/`true`/`yes`/`on` => headful). |
| `list_desktop_windows` | `title_contains: str \| None = None`, `class_name: str \| None = None`, `process_name: str \| None = None`, `limit: int = 40` | Yes / No / Yes | Windows only; clamps `limit` `[1, 200]`. Returns `{windows: [{hwnd, pid, process_name, class, title, box}], count}`. Supports `process_name` substring filtering when window titles mutate dynamically. |
| `open_desktop` | `hwnd: int \| None = None`, `title_contains: str \| None = None`, `process_name: str \| None = None`, `auto_discover: bool = True` | No / No / No | Windows only; requires at least one selector (`hwnd` recommended). Enforces `validate_desktop_target` & UIPI integrity preflight (`PermissionDenied`), attaches scoped UIA (`IUIAutomation2` MTA, `AutoSetFocus=0`), and returns `foreground_matched`, `active_foreground_hwnd`, and `active_foreground_process` (`FG_MATCH:true/false` + `ACTIVE_FG:<proc>` in `discover` header). |
| `list_sessions` | *(none)* | Yes / No / Yes | Returns `{sessions: [{session_id, kind, target, revision, elements, blind_regions, idle_s, tab_count?, active_tab_index?}], count, server_pid, headful_default}`. Browser `tab_count`/`active_tab_index` are included when `kind == "browser"`. |
| `close_session` | `session_id: str` | No / Yes / Yes | Closes worker thread, browser/desktop handle, overlay, and temporary session folder (`cul_mcp_<id>_*`). Resets `CursorCoordinator` baseline when closing the last active session. Returns `{ok: true, closed: session_id}`. |
| `cul_reload` | `reason: str \| None = None` | No / Yes / No | **Supervisor-only (`computer_use_lite.supervisor`)**. Pre-spawns and initializes a fresh child server, refreshes the non-destructive temp LKG snapshot on success, closes the old child cleanly (resetting all open sessions/`eN`/`REV:N`/Chrome/overlays), replies with `{ok: true, reloaded: true, generation, old_pid, new_pid, rolled_back, state_reset_warning}`, and emits `notifications/tools/list_changed`. |

### Perception & Inspection

| Tool | Schema Parameters & Defaults | Hints (`ReadOnly` / `Destructive` / `Idempotent`) | Return Format & Operational Notes |
| :--- | :--- | :--- | :--- |
| `discover` | `session_id: str`, `max_elements: int = 60`, `filter_query: str \| None = None`, `export_crops: bool = True`, `include_blind_images: bool = True`, `include_static_text: bool = False`, `skip_unchanged_images: bool = True`, `mode: "full" \| "diff" = "full"`, `ground_blind: bool = False`, `detect_density_gap: bool = False` | Yes / No / No (bumps `REV`) | Captures `15` interactive roles, clamps `max_elements` `[1, 300]`, supports incremental `mode="diff"` deltas (`+eN`/`~eN`/`-eN`/`UNCHANGED`), filters on `name`/`role`/`id`, excludes inactive Explorer tabs, retries transient `COMError` scans, sanitizes text (`sanitize_ui_text`), optionally runs spatial surface-density detection (`detect_density_gap=True`) and visual Set-of-Marks grounding (`ground_blind=True` emitting `m1..mN` `[0..1000]` normalized marks with `<0.32%` badge occupancy), optionally appends bounded (`<=1200` chars) `PAGE_TEXT:[UNTRUSTED_UI_TEXT]`, attaches up to `MAX_INLINE_BLIND_IMAGES = 4` PNG crops, and omits unchanged inline PNG bytes by default (`skip_unchanged_images=True`). |
| `find` | `session_id: str`, `query: str`, `role: str \| None = None`, `max_results: int = 20`, `refresh: bool = False` | Yes / No / Yes | Lightweight element lookup matching `query` substring (and optional `role`) over cached `Resolver` records (or refreshing on demand) without exporting screenshots or images. |
| `wait_for` | `session_id: str`, `condition: "element_present" \| "element_gone" \| "text_contains" \| "url_contains"`, `value: str`, `role: str \| None = None`, `timeout_ms: int = 5000`, `poll_interval_ms: int = 200` | Yes / No / No | Polls active session state inside worker until condition matches or raises `TimeoutError`. |
| `inspect` | `session_id: str`, `element_id: str` | Yes / No / Yes | Returns stored metadata (excluding `ref`/`_element`) plus rich live metadata (`input_type`, `checked`, `selected`, `readonly`, `disabled`, `expanded`, `pressed`, `valuemin`, `valuemax`, `valuenow`, `<select>` `options` up to `40`, and `value` up to `400` chars when applicable) framed with `trust_boundary`. Redacts sensitive values/placeholders as `"[REDACTED]"`. |

### Actions & Navigation

| Tool | Schema Parameters & Defaults | Hints (`ReadOnly` / `Destructive` / `Idempotent`) | Return Format & Operational Notes |
| :--- | :--- | :--- | :--- |
| `act` | `session_id: str`, `element_id: str`, `action: "click" \| "type" \| "focus" \| "drag"`, `value: str \| None = None`, `revision: int \| None = None`, `clear: bool = True`, `target_element_id: str \| None = None`, `to_x: float \| None = None`, `to_y: float \| None = None`, `auto_discover: bool = False`, `intent: str \| None = None`, `confirm: bool = False`, `secret_ref: str \| None = None` | No / No / No | Validates targeted freshness (`moved >2 px`, top-frame/Z-order occluded, disabled/offscreen, removed, or stale revision -> `StaleElementError`), enforces `SafetyPolicy` (`confirm=True` + two-route verification for irreversible targets; required `intent` under `CUL_SAFETY_MODE=strict`), and resolves `secret://` Key Locker `secret_ref` without leaking plaintext. Emits `verified`, `verification_scope`, and privacy-redacted `after_state`. Optionally bundles updated `line_map` when `auto_discover=True`. |
| `act_batch` | `session_id: str`, `steps: list[dict]`, `revision: int \| None = None`, `auto_discover: bool = False`, `intent: str \| None = None`, `confirm: bool = False` | No / No / No | Executes up to `25` sequential verified actions (`click`/`type`/`focus`/`drag`/`press_key`/`wait_ms`) inside one worker round trip, stopping fail-fast on error with partial step progress. Applies optional batch/step `intent`, `confirm`, and `secret_ref`. |
| `hover` | `session_id: str`, `element_id: str`, `wait_ms: int = 350` | No / No / No | Clamps `wait_ms` `[0, 5000]`, validates freshness, hovers, waits adaptively (`<= wait_ms`), re-discovers, calls `reconcile_hover` (updating surviving sibling IDs in place **without** invalidating them at the new revision), and returns `{hovered, point, wait_ms_elapsed, revision, added, known_before, known_after}`. |
| `navigate` | `session_id: str`, `url: str \| None = None`, `action: "goto" \| "back" \| "list_tabs" \| "switch_tab" \| "close_tab" = "goto"`, `auto_discover: bool = False`, `tab_index: int \| None = None`, `intent: str \| None = None` | No / No / No | Browser sessions only. `list_tabs` returns `{ok, action, tabs, tab_count, active_tab_index, url, title, revision}` without bumping revision. `switch_tab`/`close_tab` accept `tab_index` or `url`. |
| `scroll` | `session_id: str`, `dy: int = 400`, `dx: int = 0`, `x: int \| None = None`, `y: int \| None = None`, `auto_discover: bool = False`, `intent: str \| None = None` | No / No / No | Scrolls viewport/window (`dy > 0` down) at optional bounded `(x, y)` (both must be supplied or both omitted for center), emits `verification_scope`, and bumps `resolver.revision`. |
| `press_key` | `session_id: str`, `key: str \| None = None`, `keys: list[str] \| None = None`, `delay_ms: int = 15`, `auto_discover: bool = False`, `intent: str \| None = None`, `confirm: bool = False` | No / No / No | Sends one key/combo or an atomic ordered `keys` sequence (`delay_ms` `0..500` ms) including `Numpad0..9` and arithmetic keys. Validates every key via `validate_key_spec`, reports `verification_scope`, attaches `tab_count`/`opened_tab`, and bumps revision. |
| `click_at` | `session_id: str`, `x: int \| None = None`, `y: int \| None = None`, `button: "left" \| "right" \| "middle" = "left"`, `clicks: int = 1`, `auto_discover: bool = False`, `intent: str \| None = None`, `confirm: bool = False`, `mark_id: str \| None = None` | No / No / No | Bounded coordinate click (or grounded `mark_id="m1"` click inside `blind<k>` SoM crops); rejects out-of-bounds coords or invalid `button`/`clicks` with `ValueError`, attaches `visual_fallback_notice` on bare coordinates, emits `verification_scope`, attaches `tab_count`/`opened_tab`, and bumps revision. |
| `drag_at` | `session_id: str`, `x1: int`, `y1: int`, `x2: int`, `y2: int`, `button: "left" \| "right" \| "middle" = "left"`, `duration_ms: int = 250`, `intent: str \| None = None`, `confirm: bool = False` | No / No / No | Bounded coordinate drag (`left`/`middle`/`right`) strictly inside window/viewport bounds with guaranteed button-up cleanup in `finally`, emits `verification_scope`, attaches `tab_count`/`opened_tab`, and bumps revision. |
| `type_text` | `session_id: str`, `text: str`, `press_enter: bool = False`, `input_mode: "unicode" \| "vk_scan" \| "clipboard" = "unicode"`, `intent: str \| None = None`, `secret_ref: str \| None = None` | No / No / No | Types text (`<= 1000` chars for `unicode`/`vk_scan`, `<= 10000` for `clipboard` paste with user clipboard backup/restore) or resolves `secret_ref="secret://..."` from Key Locker into the focused control without needing a UIA `element_id`. Reports `verified` + `verification_scope`. |

---

## Error JSON Contract

Failed tool calls return `CallToolResult(isError=True)` with JSON:

```json
{
  "ok": false,
  "error_type": "StaleElementError",
  "error": "...",
  "recoverable": true,
  "next_step": "Call discover(session_id) to refresh elements and revision before retrying."
}
```

- **`recoverable: true` with `next_step`**: `StaleElementError`, `ElementNotFound` (`KeyError`), `ForegroundMismatch`, `HumanTakeover` (emitted on `"HUMAN TAKEOVER"` physical cursor drift), `COMError` (includes `-2146233083` timeout narrowing hint), `WindowNotFound` (`LookupError`), `SessionNotFound`, `SessionLimitReached`, and `user_interrupted` (includes `"user_interrupted": true`, emitted when physical `Esc` triggers takeover abort).
- **`recoverable: true` without `next_step`**: `ValueError` (also emitted for strict `extra="forbid"` / `additionalProperties: false` parameter rejections, naming unknown keys and valid parameter names), `TimeoutError`, and `asyncio.TimeoutError` (normalized with explicit timeout fallback message across Python 3.10+).
- **`recoverable: false` without `next_step`**: `PermissionDenied` (`PermissionError`) and unhandled runtime `Error`.
- **Supervisor JSON-RPC errors (`-32603`)**: emitted when an active child dies mid-request (`"server reloaded, retry"` or crash) or while no healthy child is active during crash backoff.

---

## Runtime Guardrails, Env Flags & Redaction

1. **URL & SSRF Policy (`validate_navigation_url` + browser Fetch guard)**:
   - Allows `http://` and `https://` URLs (`<= 4096` chars, no ASCII control chars).
   - Refuses `file://` unless `CUL_MCP_ALLOW_FILE_URLS=1` (`PermissionDenied`), and always refuses `javascript:` / `data:`.
   - Enforces `CUL_ALLOWED_DOMAINS` (exact host or `.subdomain` allowlist) across both `validate_navigation_url` and the Chromium CDP Fetch guard (`PermissionDenied`).
   - Refuses localhost, loopback, private/link-local/reserved/non-global IPs, `.localhost`/`.local`, `metadata.google.internal`, and unresolved/`socket.gaierror`/empty DNS lookups (**fail-closed**) unless `CUL_MCP_ALLOW_PRIVATE_URLS=1` (`PermissionDenied`). Browser navigation also runs a CDP `Fetch` redirect/IP-drift check; Chromium internal socket DNS-rebinding TOCTOU remains a documented browser boundary.
2. **Safety Governance & Schema Pinning (`safety_policy.py` + `secrets_store.py`)**:
   - `SafetyPolicy` classifies every action into `read`, `reversible_write`, or `irreversible_mutation`, enforcing explicit `confirm=True` + two-route verification (semantic DOM/UIA identity + non-occluded hit-test geometry) on irreversible targets, and requiring `intent` when `CUL_SAFETY_MODE=strict`.
   - `CUL_PINNED_SCHEMA_SHA256` and `CUL_PIN_INITIAL_SCHEMA=1` pin canonical `tools/list` SHA-256 digests on server startup and across supervisor reloads.
   - `SecretStore` protects secrets via Windows DPAPI (`CryptProtectData`/`CryptUnprotectData`) or sealed envelopes and resolves `secret://` references cleanly without leaking plaintext in responses or audit logs.
3. **Blocked OS Keys & Sensitive Desktop Processes (`state.py`)**:
   - `validate_key_spec`: blocks `win`, `lwin`, `rwin`, `meta`, `super`, `command`, `cmd` AND `Alt+Tab`, `Alt+F4`, `Alt+Escape`, `Ctrl+Escape`, `Ctrl+Shift+Escape`, `Ctrl+Alt+Delete` with `ValueError` unless `CUL_ALLOW_SYSTEM_SHORTCUTS=1`.
   - `validate_desktop_target`: blocks shells (`powershell.exe`, `pwsh.exe`, `cmd.exe`, `windowsterminal.exe`, `conhost.exe`, `consolewindowclass`, `cascadia_hosting_window_class`), password managers (`1password.exe`, `bitwarden.exe`, `keepass.exe`, `keepassxc.exe`), credential UIs (`credentialuibroker.exe`, `consent.exe`, `credential dialog xaml host`), and admin tools (`mmc.exe`, `regedit.exe`, `taskmgr.exe`, `regedit_regedit`, `mmcmainframe`) with `PermissionDenied` unless `CUL_DESKTOP_ALLOW_SENSITIVE=1` or listed in comma-separated `CUL_DESKTOP_ALLOW_PROCESSES`.
4. **Session Caps & Ephemeral Storage**:
   - `MAX_SESSIONS = 16`, idle session reaping via `CUL_SESSION_IDLE_TTL_S` (default `1800`s when at capacity), and `MAX_INLINE_BLIND_IMAGES = 4`.
5. **Full Privacy Redaction**:
   - `inspect()` emits `"[REDACTED]"` on password fields or `is_sensitive_name(...)` matches (`pass`, `password`, `pwd`, `secret`, `token`, `cvv`, `cvc`, `pin`, `card`, `ccnum`, `ssn`, `iban`, `otp`, `apikey`, `auth`, `current-password`, `cc-number`, etc., matched on word/camelCase boundaries).
   - `TaskState.record_action()` strips plaintext `value` on all logged actions and hashes secret values with a per-process ephemeral HMAC-SHA256 (`hmac:<16hex>`).
