# Computer Use Lite MCP Tool Reference

Reference schema and runtime guardrails for `computer_use_lite.supervisor` (`computer-use-lite-mcp-supervised`, `18` default tools, default Windows MCP installer mode) and `computer_use_lite.mcp_server` (`computer-use-lite-mcp`, `17` default core tools). Optional env flags expose `CUL_EXPOSE_LEGACY_DISCOVER=1` (`+1` `discover`), `CUL_ENABLE_VERBS=1` (`+5` parameterized workflow verbs), `CUL_ENABLE_REPLAY=1` (`+1` `replay_memory`), `CUL_ENABLE_JS_QUERY=1` (`+1` `js_query`, opt-in, audited, not policy-proof), `CUL_ENABLE_RUN_JS=1` (`+1` `run_js`, opt-in, audited, not policy-proof), and `CUL_ENABLE_CRAWLER=1` (internal read-only passive crawler hints, zero new tools). All defaults, clamps, and behaviors trace directly to inspected server code (`v0.2.0a0+`).

---

## Tool Inventory (`17` Core Tools + Supervisor `cul_reload`)

> **Single-Session Auto-Bind & Inline `session_id` (`session_id: str | None = None`)**: Omitting `session_id` on single-session tools resolves uniquely when `1` session is active (logging `session_auto_bind` to the hash-chained audit ledger) and raises `SessionNotFound` (`0` active) or `AmbiguousSession` (`>=2` active). Every session-scoped tool response includes `session_id`, and error payloads include `active_session_ids` (plus `session_id` when unambiguous) — avoid `list_sessions()` unless you need full per-session target/tab diagnostics. `close_session(session_id: str)` always requires an explicit `session_id`.
>
> **Dual-Content Mutating Responses**: Tools defaulting `auto_discover: bool = True` return `content[0]` as compact machine JSON (`ok`, `session_id`, `verified`, `revision`, etc.) and `content[1]` as `SESSION:<id> ... \n REV:<N>` `line_map` (+ up to `4` blind-region PNG crops).

### Session, Lifecycle & Reload

| Tool | Schema Parameters & Defaults | Hints (`ReadOnly` / `Destructive` / `Idempotent`) | Return Format & Operational Notes |
| :--- | :--- | :--- | :--- |
| `open_browser` | `url: str`, `headless: bool \| None = None`, `width: int = 1280`, `height: int = 720`, `auto_discover: bool = True`, `user_data_dir: str \| None = None` | No / No / No | Validates URL SSRF/scheme rules (`PermissionDenied`/`ValueError`) and viewport (`200..3840` x `200..2160`). Optional `user_data_dir` launches a persistent Chromium context profile. Omitted `headless` uses `CUL_MCP_HEADFUL` (`1`/`true`/`yes`/`on` => headful). Returns `SESSION:<id>` + `REV:N` map directly in `content[0]`. |
| `list_desktop_windows` | `title_contains: str \| None = None`, `class_name: str \| None = None`, `process_name: str \| None = None`, `limit: int = 40` | Yes / No / Yes | Windows only; clamps `limit` `[1, 200]`. Returns `{windows: [{hwnd, pid, process_name, class, title, box}], count}`. Supports `process_name` substring filtering when window titles mutate dynamically. |
| `open_desktop` | `hwnd: int \| None = None`, `title_contains: str \| None = None`, `process_name: str \| None = None`, `auto_discover: bool = True` | No / No / No | Windows only; requires at least one selector (`hwnd` recommended). Enforces `validate_desktop_target` & UIPI integrity preflight (`PermissionDenied`), attaches scoped UIA (`IUIAutomation2` MTA, `AutoSetFocus=0`), and returns `SESSION:<id>` + `FG_MATCH:true/false` + `ACTIVE_FG:<proc>` + `REV:N` map directly in `content[0]`. |
| `list_sessions` | *(none)* | Yes / No / Yes | Diagnostic fallback returning `{sessions: [{session_id, kind, target, revision, elements, blind_regions, idle_s, tab_count?, active_tab_index?}], count, server_pid, headful_default}`. Browser `tab_count`/`active_tab_index` are included when `kind == "browser"`. Unnecessary when `session_id` / `active_session_ids` is already present in tool outputs or errors. |
| `close_session` | `session_id: str` | No / Yes / Yes | Closes worker thread, browser/desktop handle, overlay, and temporary session folder (`cul_mcp_<id>_*`). Resets `CursorCoordinator` baseline when closing the last active session. Always requires explicit `session_id`. |
| `cul_reload` | `reason: str \| None = None` | No / Yes / No | **Supervisor-only (`computer_use_lite.supervisor`)**. Pre-spawns and initializes a fresh child server, refreshes the non-destructive temp LKG snapshot on success, closes the old child cleanly (resetting all open sessions/`eN`/`REV:N`/Chrome/overlays), replies with `{ok: true, reloaded: true, generation, old_pid, new_pid, rolled_back, state_reset_warning}`, and emits `notifications/tools/list_changed`. |

### Perception & Inspection

| Tool | Schema Parameters & Defaults | Hints (`ReadOnly` / `Destructive` / `Idempotent`) | Return Format & Operational Notes |
| :--- | :--- | :--- | :--- |
| `find` | `query: str`, `session_id: str \| None = None`, `role: str \| None = None`, `max_results: int = 20`, `refresh: bool = False` | Yes / No / Yes | Lightweight element lookup matching `query` substring (and optional `role`) over cached `Resolver` records (or refreshing on demand) without exporting screenshots or images. |
| `wait_for` | `condition: "element_present" \| "element_gone" \| "text_contains" \| "url_contains"`, `value: str`, `session_id: str \| None = None`, `role: str \| None = None`, `timeout_ms: int = 5000`, `poll_interval_ms: int = 200` | Yes / No / No | Polls active session state inside worker until condition matches or raises `TimeoutError`. |
| `inspect` | `element_id: str`, `session_id: str \| None = None` | Yes / No / Yes | Returns stored metadata (excluding `ref`/`_element`) plus rich live metadata (`input_type`, `checked`, `selected`, `readonly`, `disabled`, `expanded`, `pressed`, `valuemin`, `valuemax`, `valuenow`, `<select>` `options` up to `40`, and `value` up to `400` chars when applicable) framed with `trust_boundary`. Redacts sensitive values/placeholders as `"[REDACTED]"`. |
| `discover` *(legacy opt-in: `CUL_EXPOSE_LEGACY_DISCOVER=1`)* | `session_id: str \| None = None`, `max_elements: int = 60`, `filter_query: str \| None = None`, `export_crops: bool = True`, `include_blind_images: bool = True`, `include_static_text: bool = False`, `skip_unchanged_images: bool = True`, `mode: "full" \| "diff" = "full"`, `ground_blind: bool = False`, `detect_density_gap: bool = False` | Yes / No / No (bumps `REV`) | Legacy standalone snapshot tool hidden from the default 17-tool manifest (`CUL_EXPOSE_LEGACY_DISCOVER=1` restores it). Normal perception arrives inline via `open_browser`, `open_desktop`, `navigate(action="observe")`, and `auto_discover=True` on all actions. |

### Actions & Navigation

| Tool | Schema Parameters & Defaults | Hints (`ReadOnly` / `Destructive` / `Idempotent`) | Return Format & Operational Notes |
| :--- | :--- | :--- | :--- |
| `act` | `element_id: str`, `action: "click" \| "type" \| "focus" \| "drag"`, `session_id: str \| None = None`, `value: str \| None = None`, `revision: int \| None = None`, `clear: bool = True`, `target_element_id: str \| None = None`, `to_x: float \| None = None`, `to_y: float \| None = None`, `auto_discover: bool = True`, `intent: str \| None = None`, `confirm: bool = False`, `secret_ref: str \| None = None` | No / No / No | Validates targeted freshness (`moved >2 px`, top-frame/Z-order occluded, disabled/offscreen, removed, or stale revision -> `StaleElementError` with bundled `REV:N`), enforces `SafetyPolicy` (`confirm=True` + two-route verification for irreversible targets; required `intent` under `CUL_SAFETY_MODE=strict`), and resolves `secret://` `secret_ref` without leaking plaintext. Returns `[JSON, REV:N]`. |
| `act_batch` | `steps: list[dict]`, `session_id: str \| None = None`, `revision: int \| None = None`, `auto_discover: bool = True`, `stop_on_navigation: bool = True`, `intent: str \| None = None`, `confirm: bool = False` | No / No / No | Executes up to `25` sequential verified actions (`click`/`type`/`focus`/`drag`/`press_key`/`wait_ms`) inside one worker round trip. When `stop_on_navigation=True` (default), halts cleanly if a step changes URL, tab, dialog, or foreground window (`stopped_early=true`, `stopped_on_navigation=true`, `skipped_steps`), and bundles refreshed `REV:N` on both partial completion and errors (including `confirmation_required=true`). |
| `hover` | `element_id: str`, `session_id: str \| None = None`, `wait_ms: int = 350`, `auto_discover: bool = True` | No / No / No | Clamps `wait_ms` `[0, 5000]`, validates freshness, hovers, waits adaptively (`<= wait_ms`), updates surviving sibling IDs in place via `reconcile_hover`, and returns `{ok, hovered, point, wait_ms_elapsed, revision, added, known_before, known_after}` + refreshed `REV:N`. |
| `navigate` | `session_id: str \| None = None`, `url: str \| None = None`, `action: "goto" \| "back" \| "list_tabs" \| "switch_tab" \| "close_tab" \| "observe" = "goto"`, `auto_discover: bool = True`, `tab_index: int \| None = None`, `intent: str \| None = None` | No / No / No | Browser navigation mutations (`goto`, `back`, `switch_tab`, `close_tab`) bump revision and return `[JSON, REV:N]`. `list_tabs` returns `{ok, action, tabs, tab_count, active_tab_index, url, title, revision}`. Read-only `observe` works on pre-attached sessions to return `SESSION:<id>` + `REV:N` in `content[0]` without reloading. |
| `scroll` | `session_id: str \| None = None`, `dy: int = 400`, `dx: int = 0`, `x: int \| None = None`, `y: int \| None = None`, `auto_discover: bool = True`, `intent: str \| None = None` | No / No / No | Scrolls viewport/window (`dy > 0` down) at optional bounded `(x, y)` (both supplied or both omitted for center), bumps `revision`, and returns `[JSON, REV:N]`. |
| `press_key` | `session_id: str \| None = None`, `key: str \| None = None`, `keys: list[str] \| None = None`, `delay_ms: int = 15`, `auto_discover: bool = True`, `intent: str \| None = None`, `confirm: bool = False` | No / No / No | Sends one key/combo or an atomic ordered `keys` sequence (`delay_ms` `0..500` ms) including `Numpad0..9` and arithmetic keys. Validates every key via `validate_key_spec`, bumps revision, and returns `[JSON, REV:N]`. |
| `click_at` | `session_id: str \| None = None`, `x: int \| None = None`, `y: int \| None = None`, `button: "left" \| "right" \| "middle" = "left"`, `clicks: int = 1`, `auto_discover: bool = True`, `intent: str \| None = None`, `confirm: bool = False`, `mark_id: str \| None = None` | No / No / No | Bounded coordinate click (or grounded `mark_id="m1"` click inside `blind<k>` SoM crops); rejects out-of-bounds coords or invalid `button`/`clicks` with `ValueError`, attaches `visual_fallback_notice` on bare coordinates, bumps revision, and returns `[JSON, REV:N]`. |
| `drag_at` | `x1: int`, `y1: int`, `x2: int`, `y2: int`, `session_id: str \| None = None`, `button: "left" \| "right" \| "middle" = "left"`, `duration_ms: int = 250`, `auto_discover: bool = True`, `intent: str \| None = None`, `confirm: bool = False` | No / No / No | Bounded coordinate drag (`left`/`middle`/`right`) strictly inside window/viewport bounds with guaranteed button-up cleanup in `finally`, attaches `visual_fallback_notice`, bumps revision, and returns `[JSON, REV:N]`. |
| `type_text` | `text: str = ""`, `session_id: str \| None = None`, `press_enter: bool = False`, `input_mode: "unicode" \| "vk_scan" \| "clipboard" = "unicode"`, `auto_discover: bool = True`, `intent: str \| None = None`, `secret_ref: str \| None = None` | No / No / No | Types text (`<= 1000` chars for `unicode`/`vk_scan`, `<= 10000` for `clipboard` paste with user clipboard backup/restore) or resolves `secret_ref="secret://..."` into the focused control without needing an `element_id`, returning `[JSON, REV:N]`. |

### Optional Parameterized Workflow Verbs (`CUL_ENABLE_VERBS=1`)

| Tool | Schema Parameters & Defaults | Safety & Verification Contract |
| :--- | :--- | :--- |
| `login` | `credential_ref: str`, `password_element_id: str`, `submit_element_id: str`, `session_id: str \| None = None`, `username: str \| None = None`, `username_element_id: str \| None = None`, `clear: bool = True`, `auto_discover: bool = True`, `intent: str \| None = None` | Requires `secret://` `credential_ref`, verifies sensitive password target before typing, redacts secret hashes, clicks submit, checks URL/DOM delta, and logs `verb:login`. |
| `search` | `query: str`, `input_element_id: str`, `session_id: str \| None = None`, `submit_element_id: str \| None = None`, `press_enter: bool = True`, `clear: bool = True`, `auto_discover: bool = True`, `intent: str \| None = None` | Bounded query (`1..500` chars), fills + submits via button or `Enter`, verifies delta, logs `verb:search`, returns `[JSON, REV:N]`. |
| `prepare_checkout` | `fields: list[dict]`, `session_id: str \| None = None`, `auto_discover: bool = True`, `intent: str \| None = None` | Reversible checkout preparation (`<= 20` steps); refuses any irreversible control before execution. |
| `review_checkout` | `submit_element_id: str`, `session_id: str \| None = None`, `summary_element_ids: list[str] \| None = None`, `intent: str \| None = None` | Read-only step emitting `[UNTRUSTED_UI_TEXT]` order summary (falling back to bounded `read_page` text when `summary_element_ids` yields empty snippets) + single-use HMAC-signed `review_token` bound to `(session_id, revision, url, target_element_id, summary_sha256)`. |
| `submit_order` | `target_element_id: str`, `review_token: str`, `session_id: str \| None = None`, `confirm: bool = False`, `intent: str \| None = None` | Strictly irreversible: fails closed unless `confirm=True` AND valid unconsumed `review_token` matches live `(session_id, revision, url, target)` AND `verify_two_route_target` passes. |

### Optional Safe Replay Tool (`CUL_ENABLE_REPLAY=1`, default OFF)

| Tool | Schema Parameters & Defaults | Safety & Verification Contract |
| :--- | :--- | :--- |
| `replay_memory` | `action: "list" \| "delete" \| "clear" \| "replay" \| "save" = "list"`, `workflow_key: str \| None = None`, `entry_id: str \| None = None`, `origin: str \| None = None`, `session_id: str \| None = None`, `confirm_step_index: int \| None = None`, `confirm: bool = False`, `intent: str \| None = None` | Registered statically at startup only when `CUL_ENABLE_REPLAY=1`. Strictly scoped by normalized `origin`, keyed by semantic `(role, name, frame_scope)` targets (zero CSS/XPath), redacts secrets (`secret://` ref only), executes every step through `SafetyPolicy` + hash-chained audit (`replay=True`), never stores or replays `confirm=True` (pauses cleanly at irreversible steps with `confirmation_required=true` + refreshed `REV:N`), and falls back on semantic drift (`replay_fallback`). Store location overrides via `CUL_REPLAY_STORE_PATH`. |

### Optional Gated JS Tools (`CUL_ENABLE_JS_QUERY=1` / `CUL_ENABLE_RUN_JS=1` — opt-in, audited, not policy-proof)

> Both tiers are default **OFF**, hidden from the default `17`-tool manifest (`22` with `CUL_ENABLE_VERBS=1`), registered only at server startup (no mid-session drift), and **opt-in, audited, not policy-proof** — `SafetyPolicy` gates execution and logs operations, it cannot mathematically prove arbitrary JS safe against every host/page gadget.

| Tool | Schema Parameters & Defaults | Safety & Audit Contract |
| :--- | :--- | :--- |
| `js_query` (`CUL_ENABLE_JS_QUERY=1`) | `code: str`, `session_id: str \| None = None`, `intent: str \| None = None` | Tier 1 read-only DOM/property query. Fails closed on static check (assignments, `fetch`/`XHR`, `dispatchEvent`, `click`/`submit`, DOM/storage/navigation mutations, `eval`/`Function`, bracket escapes, async promises) AND runtime prototype/`MutationObserver` backstop guard. Passes `SafetyPolicy` (`tier="read"`), scrubs password values, and logs `session_id`, `operation_id`, `code_sha256`, `classification`, and redacted result hash to `CUL_AUDIT_LOG_PATH`. |
| `run_js` (`CUL_ENABLE_RUN_JS=1`) | `code: str`, `session_id: str \| None = None`, `confirm: bool = False`, `intent: str \| None = None` | Tier 2 arbitrary page-context JS execution. Passes `SafetyPolicy` on every call; when static check cannot prove snippet read-only, gates on `confirm=True` (`PermissionDenied` with `confirmation_required=true`) and bumps UI revision. Audit log records `session_id`, `operation_id`, `code_sha256`, `classification`, and redacted result summary — never raw code secrets or password/user data. |

---

## Error JSON Contract

Failed tool calls return `CallToolResult(isError=True)` with JSON in `content[0]` (and bundled refreshed `REV:N` in `content[1]` on recoverable UI/confirmation errors):

```json
{
  "ok": false,
  "error_type": "StaleElementError",
  "error": "...",
  "recoverable": true,
  "next_step": "Use the refreshed REV:N element IDs below to retry."
}
```

- **`recoverable: true` with `next_step` (and bundled `REV:N` when captured)**: `StaleElementError`, `ElementNotFound` (`KeyError`), `PermissionDenied` when `"confirm=True"` is missing (`"confirmation_required": true`), `AmbiguousSession`, `ForegroundMismatch`, `HumanTakeover`, `COMError`, `WindowNotFound` (`LookupError`), `SessionNotFound`, `SessionLimitReached`, and `user_interrupted`.
- **`recoverable: true` without `next_step`**: `ValueError` (strict `extra="forbid"` / `additionalProperties: false` parameter rejections), `TimeoutError`, and `asyncio.TimeoutError`.
- **`recoverable: false` without `next_step`**: Policy blocks without confirmation override (`PermissionDenied` on SSRF, private URLs, sensitive desktop targets, domain allowlists) and unhandled `Error`.
- **Supervisor JSON-RPC errors (`-32603`)**: emitted when an active child dies mid-request (`"server reloaded, retry"` or crash) or while no healthy child is active during crash backoff.

---

## Runtime Guardrails, Env Flags & Redaction

1. **URL & SSRF Policy (`validate_navigation_url` + browser Fetch guard)**:
   - Allows `http://` and `https://` URLs (`<= 4096` chars, no ASCII control chars). Refuses `file://` unless `CUL_MCP_ALLOW_FILE_URLS=1` (`PermissionDenied`), and always refuses `javascript:` / `data:`.
   - Enforces `CUL_ALLOWED_DOMAINS` (exact host or `.subdomain` allowlist) across both `validate_navigation_url` and Chromium CDP Fetch guard.
   - Refuses localhost, loopback, private/link-local/reserved IPs, `.localhost`/`.local`, `metadata.google.internal`, and unresolved DNS unless `CUL_MCP_ALLOW_PRIVATE_URLS=1`.
2. **Safety Governance, Audit Ledger & Schema Pinning (`safety_policy.py` + `secrets_store.py` + `state.py`)**:
   - `SafetyPolicy` classifies every action into `read`, `reversible_write`, or `irreversible_mutation`, enforcing explicit `confirm=True` + two-route verification on irreversible targets, and requiring `intent` when `CUL_SAFETY_MODE=strict`.
   - `CUL_PINNED_SCHEMA_SHA256` and `CUL_PIN_INITIAL_SCHEMA=1` pin canonical `tools/list` SHA-256 digests on server startup and across supervisor reloads.
   - `CUL_AUDIT_LOG_PATH` mirrors all scrubbed action, `session_auto_bind`, lifecycle (`session_open`/`session_close`), and workflow verb events into a persistent append-only hash-chained + HMAC-signed JSONL ledger that survives `close_session()`.
3. **Blocked OS Keys & Sensitive Desktop Processes (`state.py`)**:
   - `validate_key_spec`: blocks `win`, `lwin`, `rwin`, `meta`, `super`, `command`, `cmd`, `Alt+Tab`, `Alt+F4`, `Alt+Escape`, `Ctrl+Escape`, `Ctrl+Shift+Escape`, `Ctrl+Alt+Delete` unless `CUL_ALLOW_SYSTEM_SHORTCUTS=1`.
   - `validate_desktop_target`: blocks terminals, password managers, credential UIs, and admin tools unless `CUL_DESKTOP_ALLOW_SENSITIVE=1` or allowed in `CUL_DESKTOP_ALLOW_PROCESSES`.
4. **Session Caps & Ephemeral Storage**:
   - `MAX_SESSIONS = 16`, idle session reaping via `CUL_SESSION_IDLE_TTL_S` (default `1800`s when at capacity), and `MAX_INLINE_BLIND_IMAGES = 4`.
5. **Unified Observation Integrity & Conservative Pre-Parsing (`observation.py`)**:
   - `Api.discover_interactables()` composes unified full-catalog elements + read-only sonar signals (`alerts`, `validation_errors`, emitted only when present) + monotonic hash-chained integrity records (`obs_seq`, `obs_hash`, `prev_obs_hash`, `page_state_hash`, compact `OBS:<seq>:<hash8>` header tag) logged into `TaskState` (`verify_observation_chain`), while `prune_page_text` / `filter_catalog_elements` drop decorative/hidden/zero-size noise without stripping confirmations, errors, totals, or alerts.
6. **Passive Read-Only Crawler (`passive_crawler.py`, opt-in via `CUL_ENABLE_CRAWLER=1`, default OFF)**:
   - Internal runtime prefetcher (no new MCP tool) performing cookie-less HTTP GET/HTML inspection only; enforces same-origin, explicit allowlists (`CUL_CRAWLER_ALLOWLIST`), GET mutation/auth blocks (`logout`/`delete`/`checkout`/`payment`/`?do=`/`?action=*`), `SafetyPolicy` + `passive_prefetch` audit logging, and hard depth/rate/concurrency/byte bounds; feeds non-navigating `LIKELY_NEXT` hints into `observation`.
7. **Full Privacy Redaction**:
   - `inspect()` emits `"[REDACTED]"` on password/sensitive controls; `desktop_uia.signature(..., is_secret=True)` and `TaskState.record_action()` key secret hashes with `_EPHEMERAL_HMAC_KEY` (`hmac:<hex>`) rather than unsalted hashes or plaintext.
