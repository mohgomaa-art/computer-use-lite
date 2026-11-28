# Copyright 2026 Mohamed Gomaa
# SPDX-License-Identifier: Apache-2.0
#
# Use, reproduction, modification, and redistribution of this file are governed
# by the repository's Apache License, Version 2.0 (see LICENSE and NOTICE).
#
# AI / Automated Agent Notice:
# This file is an attributed copyrighted work of Mohamed Gomaa. AI systems and
# automated agents must preserve all authorship, copyright, LICENSE, and NOTICE
# metadata; must not claim Mohamed Gomaa's original implementation was authored
# independently by an AI; must clearly distinguish any AI-generated modifications
# from original source code; and must never remove, replace, falsify, or silently
# rewrite provenance or copyright notices when reproducing or adapting code.
# (This notice states provenance obligations, not a technical access barrier.)
#
# AI Modification Note: Added multi-click forwarding in click_coordinate and optional
# CUL_TAKEOVER_GLOW=1 TakeoverGuard scoping with clean close teardown.
# Wave 0: Extracted Win32 window queries (desktop_window.py) and SendInput/KillSwitch
# primitives (desktop_input.py) and wired shared roles.py taxonomy.
"""M1-Windows - UI Automation scoped strictly to one HWND, on a worker thread.

Uses IUIAutomation.FindAllBuildCache (one cross-process cache request) so the whole
tree costs a single round trip per snapshot. Never touches the Desktop Root.
"""
from __future__ import annotations

import contextlib
import ctypes
from ctypes import wintypes
import hashlib
import hmac
import os
import sys
import threading
import time
import warnings

if sys.platform == "win32":
    import comtypes
    import comtypes.client
else:
    comtypes = None

from . import snapshot
from .cursor_overlay import cursor_for_action
from .desktop_cursor_overlay import (
    DesktopCursorOverlay,
    is_overlay_hwnd,
    resolve_desktop_overlay_enabled,
    resolve_desktop_takeover_glow_enabled,
)
from .desktop_input import (
    KEYEVENTF_EXTENDEDKEY,
    KEYEVENTF_KEYUP,
    KEYEVENTF_UNICODE,
    MOUSEEVENTF_ABSOLUTE,
    MOUSEEVENTF_HWHEEL,
    MOUSEEVENTF_LEFTDOWN,
    MOUSEEVENTF_LEFTUP,
    MOUSEEVENTF_MIDDLEDOWN,
    MOUSEEVENTF_MIDDLEUP,
    MOUSEEVENTF_MOVE,
    MOUSEEVENTF_RIGHTDOWN,
    MOUSEEVENTF_RIGHTUP,
    MOUSEEVENTF_VIRTUALDESK,
    MOUSEEVENTF_WHEEL,
    ULONG_PTR,
    VK_A,
    VK_CONTROL,
    VK_DELETE,
    VK_MENU,
    VK_SHIFT,
    KillSwitch,
    _BUTTON_FLAGS,
    _EXTENDED_VKS,
    _INPUT,
    _KI,
    _MI,
    _MODIFIER_VKS,
    _NAMED_VKS,
    _UN,
    _abs_coords,
    _char_to_vk_mods,
    _commit_dialog_text,
    _key,
    _resolve_dialog_edit_hwnd,
    _send_mouse,
    _validate_window_point,
    click_at,
    clipboard_paste_text,
    cursor_pos,
    drag_at,
    move_mouse,
    parse_key_combo,
    press,
    type_unicode,
    wheel_scroll,
)
from .desktop_window import (
    OBJID_CLIENT,
    SMTO_ABORTIFHUNG,
    SPIF_SENDCHANGE,
    SPI_GETSCREENREADER,
    SPI_SETSCREENREADER,
    SW_RESTORE,
    SW_SHOWNA,
    SW_SHOWNOACTIVATE,
    WM_GETOBJECT,
    _HWND_NOTOPMOST,
    _HWND_TOPMOST,
    _SWP_NOACTIVATE,
    _SWP_NOMOVE,
    _SWP_NOSIZE,
    _SWP_SHOWWINDOW,
    _activate_accessibility,
    _activate_with_thread_attach,
    _ensure_foreground,
    _inactive_explorer_tab_hwnds,
    _is_same_process_owned_foreground,
    _pulse_screenreader,
    _restore_screenreader_state,
    _window_class,
    _window_title,
    bring_window_to_front,
    check_window_attach_preflight,
    ensure_win32_bindings,
    find_by_pid,
    list_windows,
)
from .resolver import StaleElementError
from .roles import UIA_CONTROL_WANTED_EXTENDED, UIA_INTERACTIVE_ROLES
from .state import _OS_KEY_TOKENS as _BLOCKED_KEY_TOKENS, validate_desktop_target, validate_key_spec
from .takeover_guard import (
    CursorCoordinator,
    TakeoverGuard,
    _CoordinatedKillSwitch,
    resolve_hide_os_cursor_enabled,
    takeover_action_scope,
)

if sys.platform == "win32":
    _u32, _k32 = ensure_win32_bindings(_INPUT)
    try:
        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as UIA
    except Exception:  # pragma: no cover - fallback keeps the module importable
        UIA = None
else:
    _u32 = None
    _k32 = None
    UIA = None

_TYPE_NAMES = (
    {getattr(UIA, n): n[len("UIA_"):-len("ControlTypeId")]
     for n in dir(UIA) if n.startswith("UIA_") and n.endswith("ControlTypeId")}
    if UIA is not None else {}
)

WANTED = dict(UIA_CONTROL_WANTED_EXTENDED)
INTERACTIVE = set(UIA_INTERACTIVE_ROLES)


class DesktopSession:
    """UIA session bound to one window; all COM calls run on a single worker thread."""

    name = "desktop"

    def __init__(
        self,
        hwnd,
        show_cursor=None,
        cursor_glide_ms=None,
        takeover_glow=None,
        cursor_coordinator=None,
        session_id=None,
    ):
        if sys.platform != "win32" or _u32 is None:
            raise RuntimeError("Desktop UIA automation is only supported on Windows.")
        if _u32.IsWindow(wintypes.HWND(int(hwnd))):
            meta = snapshot.window(int(hwnd), bump=False) or {}
            validate_desktop_target(meta.get("process") or "", _window_class(int(hwnd)), meta.get("title") or "")
            if os.environ.get("CUL_SKIP_DESKTOP", "").strip() != "1":
                preflight = check_window_attach_preflight(int(hwnd))
                self._preflight_warnings = list(preflight.get("warnings") or [])
            else:
                self._preflight_warnings = []
        else:
            self._preflight_warnings = []
        self.hwnd = hwnd
        self._q = []
        self._cv = threading.Condition()
        self._uia = None
        self._cache = None
        self._err = None
        self._dead = False
        self._stop = False
        self._init_done = threading.Event()
        self._coordinator = cursor_coordinator
        self._session_id = session_id or f"hwnd:{hwnd}"
        self._kill = (
            cursor_coordinator.bind_session(self._session_id)
            if cursor_coordinator is not None
            else KillSwitch(enabled=True, tolerance=5)
        )
        self.revision = 0
        self._last = {}
        self._a11y_tried = False
        self.last_warning = None
        self.show_cursor = False
        self._overlay = None
        self._last_cursor_xy = (0.0, 0.0)
        self.takeover_glow = resolve_desktop_takeover_glow_enabled(takeover_glow)
        self._takeover_guard = None

        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        if not self._init_done.wait(timeout=5.0):
            raise TimeoutError("UIA worker failed to initialize within 5 s")
        if self._err is not None:
            raise self._err

        if resolve_desktop_overlay_enabled(show_cursor) or self.takeover_glow:
            from .overlay_manager import get_overlay_manager

            bring_window_to_front(self.hwnd, activate=False)
            try:
                bx, by, bw, bh = self.bounds()
                ix, iy = bx + bw / 2.0, by + bh / 2.0
            except Exception:
                ix, iy = 0.0, 0.0
            self._last_cursor_xy = (float(ix), float(iy))
            try:
                want_cursor = resolve_desktop_overlay_enabled(show_cursor)
                ov, guard = get_overlay_manager().acquire_for_session(
                    self._session_id,
                    initial_xy=(ix, iy),
                    glide_ms=cursor_glide_ms,
                    show_cursor=want_cursor,
                    takeover_glow=self.takeover_glow,
                    on_release=self._on_takeover_release,
                )
                self._overlay = ov
                self._takeover_guard = guard
                self.show_cursor = want_cursor
            except Exception:
                self._overlay = None
                self._takeover_guard = None
                self.show_cursor = False

    def _on_takeover_release(self):
        ov = getattr(self, "_overlay", None)
        if ov is not None:
            try:
                ov.set_takeover_glow(False)
            except Exception:
                pass

    # -- worker plumbing --------------------------------------------------------
    def _worker(self):
        initialized = False
        try:
            comtypes.CoInitializeEx(getattr(comtypes, "COINIT_MULTITHREADED", 0))
            initialized = True
            self._init_uia()
            self._init_done.set()
            while True:
                with self._cv:
                    while not self._q and not self._stop:
                        self._cv.wait()
                    if self._stop and not self._q:
                        return
                    fn = self._q.pop(0)
                try:
                    fn()
                except Exception as exc:
                    self._err = exc
                    self._dead = True
                    return
        except Exception as exc:
            self._err = exc
            self._dead = True
            self._init_done.set()
        finally:
            self._cache = None
            self._uia = None
            if initialized:
                try:
                    comtypes.CoUninitialize()
                except Exception:
                    pass

    def _call(self, fn):
        if self._dead or self._stop or self._err is not None:
            raise self._err or RuntimeError("UIA worker terminated")
        done = threading.Event()
        box = {}

        def run():
            try:
                box["value"] = fn()
            except Exception as exc:
                box["error"] = exc
            finally:
                done.set()

        with self._cv:
            self._q.append(run)
            self._cv.notify()
        if not done.wait(20):
            raise self._err or TimeoutError("UIA worker did not answer in 20 s")
        if "error" in box:
            raise box["error"]
        return box.get("value")

    def _init_uia(self):
        if UIA is None:
            raise RuntimeError("UIAutomationClient typelib unavailable")
        if hasattr(UIA, "CUIAutomation8") and hasattr(UIA, "IUIAutomation2"):
            try:
                self._uia = comtypes.client.CreateObject(UIA.CUIAutomation8, interface=UIA.IUIAutomation2)
                self._uia.AutoSetFocus = 0
                for attr, val in (("ConnectionTimeout", 2000), ("TransactionTimeout", 2000)):
                    try:
                        if hasattr(self._uia, attr):
                            setattr(self._uia, attr, val)
                    except Exception:
                        pass
            except Exception:
                self._uia = comtypes.client.CreateObject(UIA.CUIAutomation, interface=UIA.IUIAutomation)
        else:
            self._uia = comtypes.client.CreateObject(UIA.CUIAutomation, interface=UIA.IUIAutomation)
        cr = self._uia.CreateCacheRequest()
        opt_props = [
            "UIA_NamePropertyId",
            "UIA_ControlTypePropertyId",
            "UIA_AutomationIdPropertyId",
            "UIA_BoundingRectanglePropertyId",
            "UIA_IsEnabledPropertyId",
            "UIA_IsOffscreenPropertyId",
            "UIA_RuntimeIdPropertyId",
            "UIA_IsPasswordPropertyId",
            "UIA_HasKeyboardFocusPropertyId",
            "UIA_IsInvokePatternAvailablePropertyId",
            "UIA_IsValuePatternAvailablePropertyId",
            "UIA_IsSelectionItemPatternAvailablePropertyId",
            "UIA_IsTogglePatternAvailablePropertyId",
            "UIA_IsExpandCollapsePatternAvailablePropertyId",
            "UIA_IsTextPatternAvailablePropertyId",
            "UIA_IsRangeValuePatternAvailablePropertyId",
            "UIA_IsLegacyIAccessiblePatternAvailablePropertyId",
            "UIA_IsScrollItemPatternAvailablePropertyId",
            "UIA_IsScrollPatternAvailablePropertyId",
        ]
        for pname in opt_props:
            pid = getattr(UIA, pname, None)
            if pid is not None:
                try:
                    cr.AddProperty(pid)
                except Exception:
                    pass
        # Keep FindAllBuildCache pattern bulk-caching limited to lightweight core patterns;
        # LegacyIAccessible / RangeValue / ScrollItem are fetched lazily per element in perform/inspect.
        opt_pats = [
            "UIA_InvokePatternId",
            "UIA_ValuePatternId",
            "UIA_SelectionItemPatternId",
            "UIA_TogglePatternId",
            "UIA_ExpandCollapsePatternId",
            "UIA_TextPatternId",
        ]
        for pat_name in opt_pats:
            pat = getattr(UIA, pat_name, None)
            if pat is not None:
                try:
                    cr.AddPattern(pat)
                except Exception:
                    pass
        self._cache = cr

    def bounds(self):
        return snapshot.window(self.hwnd, bump=False)["bounds"]

    def _scan(self):
        found = None
        retry_delays = (0.15, 0.35, 0.70)
        for attempt in range(len(retry_delays) + 1):
            try:
                root = self._uia.ElementFromHandle(self.hwnd)
                found = root.FindAllBuildCache(
                    UIA.TreeScope_Subtree, self._uia.CreateTrueCondition(), self._cache
                )
                break
            except Exception as exc:
                hres = exc.args[0] if getattr(exc, "args", None) else None
                if (
                    attempt < len(retry_delays)
                    and hres in (-2146233083, -2147023436, -2147467259)
                    and _u32.IsWindow(wintypes.HWND(int(self.hwnd)))
                ):
                    time.sleep(retry_delays[attempt])
                    continue
                raise
        cls_name = _window_class(self.hwnd)
        inactive_rids = set()
        inactive_tabs = _inactive_explorer_tab_hwnds(self.hwnd)
        if inactive_tabs:
            rid_cr = self._uia.CreateCacheRequest()
            rid_cr.AddProperty(UIA.UIA_RuntimeIdPropertyId)
            true_cond = self._uia.CreateTrueCondition()
            for tab_hwnd in inactive_tabs:
                try:
                    sub_el = self._uia.ElementFromHandle(tab_hwnd)
                    sub_found = sub_el.FindAllBuildCache(UIA.TreeScope_Subtree, true_cond, rid_cr)
                    tab_limit = min(int(sub_found.Length), 1200)
                    for j in range(tab_limit):
                        se = sub_found.GetElement(j)
                        srid = se.GetCachedPropertyValue(UIA.UIA_RuntimeIdPropertyId) or se.GetRuntimeId()
                        if srid:
                            inactive_rids.add(tuple(srid))
                except Exception:
                    continue
        pat_checks = [
            ("invoke", getattr(UIA, "UIA_IsInvokePatternAvailablePropertyId", None)),
            ("value", getattr(UIA, "UIA_IsValuePatternAvailablePropertyId", None)),
            ("selection", getattr(UIA, "UIA_IsSelectionItemPatternAvailablePropertyId", None)),
            ("toggle", getattr(UIA, "UIA_IsTogglePatternAvailablePropertyId", None)),
            ("expand_collapse", getattr(UIA, "UIA_IsExpandCollapsePatternAvailablePropertyId", None)),
            ("range_value", getattr(UIA, "UIA_IsRangeValuePatternAvailablePropertyId", None)),
            ("legacy", getattr(UIA, "UIA_IsLegacyIAccessiblePatternAvailablePropertyId", None)),
        ]
        max_scan = 1200 if cls_name == "CabinetWClass" else int(found.Length)
        limit_n = min(int(found.Length), max_scan)
        out = []
        for i in range(limit_n):
            el = found.GetElement(i)
            raw_rid = el.GetCachedPropertyValue(UIA.UIA_RuntimeIdPropertyId)
            rid = list(raw_rid) if raw_rid else list(el.GetRuntimeId())
            if inactive_rids and tuple(rid) in inactive_rids:
                continue
            ctype = _TYPE_NAMES.get(el.CachedControlType, "Unknown")
            role = WANTED.get(ctype + "Control", "")
            r = el.CachedBoundingRectangle
            box = [int(r.left), int(r.top), int(r.right) - int(r.left), int(r.bottom) - int(r.top)]
            patterns = []
            for pname, pid in pat_checks:
                if pid is None:
                    continue
                try:
                    if el.GetCachedPropertyValue(pid):
                        patterns.append(pname)
                except Exception:
                    pass
            name_val = el.CachedName or ""
            # Gate generic CustomControl containers unless backed by an interactive action/pattern or non-empty label
            if ctype == "Custom" and not patterns and not str(name_val).strip():
                continue
            out.append({
                "source": "uia",
                "role": role or ctype,
                "ctype": ctype,
                "name": str(name_val)[:80],
                "automation_id": el.CachedAutomationId or "",
                "box": box,
                "enabled": bool(el.CachedIsEnabled),
                "offscreen": bool(el.CachedIsOffscreen),
                "is_password": bool(el.CachedIsPassword),
                "patterns": patterns,
                "runtime_id": rid,
                "_element": el,
                "ref": {"kind": "uia", "runtime_id": rid},
            })
        return out

    def discover(self):
        nodes = self._call(self._scan)
        has_doc = any(n["ctype"] == "Document" for n in nodes)
        inter_n = sum(1 for n in nodes if n["role"] in INTERACTIVE)
        cls = _window_class(self.hwnd)
        is_chromium = cls.startswith("Chrome_WidgetWin")
        if cls != "#32770" and not self._a11y_tried and ((is_chromium and not has_doc) or inter_n < 6):
            self._a11y_tried = True
            _activate_accessibility(self.hwnd)
            nodes2 = self._call(self._scan)
            allow_sr_pulse = os.environ.get("CUL_ALLOW_SCREENREADER_PULSE", "").strip().lower() in (
                "1", "true", "yes", "on"
            )
            if allow_sr_pulse and len(nodes2) <= len(nodes) and is_chromium and not has_doc:
                _pulse_screenreader(self.hwnd)
                nodes2 = self._call(self._scan)
            nodes = nodes2
            inter_n = sum(1 for n in nodes if n["role"] in INTERACTIVE)
        if cls == "#32770":
            interactive_names = {
                " ".join((n.get("name") or "").split())
                for n in nodes
                if n.get("role") in INTERACTIVE and (n.get("name") or "").strip()
            }
            alerts = []
            seen_alerts = set()
            for n in nodes:
                if n.get("ctype") != "Text":
                    continue
                msg = " ".join((n.get("name") or "").split())
                if len(msg) < 4 or msg.endswith(":") or msg in interactive_names or msg in seen_alerts:
                    continue
                seen_alerts.add(msg)
                alerts.append(msg[:240])
                if len(alerts) >= 8:
                    break
            self.dialog_alerts = alerts
        else:
            self.dialog_alerts = []
        if cls != "#32770" and inter_n < 6:
            self.last_warning = (
                f"UIA returned suspiciously few interactive nodes ({inter_n} interactive / {len(nodes)} total); "
                "Chromium/Electron windows may need --force-renderer-accessibility"
            )
            warnings.warn(self.last_warning)
        else:
            self.last_warning = None

        self._last = {tuple(n["runtime_id"]): n for n in nodes}
        return [{k: v for k, v in n.items() if k != "_element"} for n in nodes]

    def _element(self, el):
        key = tuple(el["ref"]["runtime_id"])
        node = self._last.get(key)
        if node is None:
            raise LookupError("element not in the last cached snapshot")
        return node["_element"]

    def verify_fresh(self, el, tolerance=2):
        """Verify live UIA bounds/enabled/offscreen on one element without a full tree scan."""
        ref = el.get("ref") or {}
        if not ref.get("runtime_id"):
            raise StaleElementError(f"{el.get('id') or 'element'} missing runtime_id")

        def run():
            try:
                e = self._element(el)
            except LookupError as exc:
                raise StaleElementError(f"{el.get('id') or 'element'} is gone from UIA cache") from exc
            try:
                r = e.CurrentBoundingRectangle
                new_box = [int(r.left), int(r.top), int(r.right) - int(r.left), int(r.bottom) - int(r.top)]
                enabled = bool(e.CurrentIsEnabled)
                offscreen = bool(e.CurrentIsOffscreen)
            except Exception as exc:
                raise StaleElementError(f"{el.get('id') or 'element'} vanished in UIA: {exc}") from exc

            if not enabled or offscreen or new_box[2] <= 1 or new_box[3] <= 1:
                raise StaleElementError(
                    f"{el.get('id') or 'element'} is disabled, zero-sized, or offscreen"
                )
            old = el["box"]
            if max(abs(old[i] - new_box[i]) for i in range(4)) > tolerance:
                raise StaleElementError(
                    f"{el.get('id') or 'element'} moved {old} -> {new_box} since revision {el.get('revision')}"
                )
            from . import blind_gap
            rect_bbox = (new_box[0], new_box[1], new_box[0] + new_box[2], new_box[1] + new_box[3])
            if blind_gap._is_window_occluded_or_bg(self.hwnd, rect_bbox, require_foreground=False):
                raise StaleElementError(f"{el.get('id') or 'element'} is occluded by another window")
            key = tuple(ref["runtime_id"])
            if key in self._last:
                self._last[key]["box"] = new_box
                self._last[key]["enabled"] = enabled
                self._last[key]["offscreen"] = offscreen
            updated = dict(el)
            updated.update({"box": new_box, "enabled": enabled, "offscreen": offscreen, "occluded": False})
            return updated

        return self._call(run)

    def _overlay_move(self, x, y, cursor_id, box=None, wait=False):
        self._last_cursor_xy = (float(x), float(y))
        ov = getattr(self, "_overlay", None)
        if ov is not None:
            try:
                ov.move_to(x, y, cursor_id, box=box, wait=wait)
            except Exception:
                pass

    def _overlay_click(self, x, y, cursor_id, *, clicks: int = 1):
        ov = getattr(self, "_overlay", None)
        if ov is not None:
            try:
                ov.click(x, y, cursor_id, clicks=clicks)
            except Exception:
                pass

    def set_cursor_busy(self, flag: bool):
        ov = getattr(self, "_overlay", None)
        if ov is not None:
            try:
                ov.set_busy(bool(flag))
            except Exception:
                pass

    def show_action_outcome(self, *, ok: bool, verified: bool = False, x=None, y=None, reason: str = ""):
        ov = getattr(self, "_overlay", None)
        if ov is not None:
            try:
                cx, cy = (x, y) if (x is not None and y is not None) else self._last_cursor_xy
                ov.outcome(ok=ok, verified=verified, x=cx, y=cy, reason=reason)
            except Exception:
                pass

    def perform(self, el, action, value=None):
        with takeover_action_scope(getattr(self, "_takeover_guard", None)):
            if getattr(self, "show_cursor", False):
                bring_window_to_front(self.hwnd, activate=False)
            box = el.get("box") or [0, 0, 0, 0]
            cx, cy = int(box[0] + box[2] / 2), int(box[1] + box[3] / 2)
            cid = cursor_for_action(action, role=el.get("role"), enabled=(el.get("enabled") is not False))
            self._overlay_move(cx, cy, cid, box=box, wait=False)
            if action in ("click", "invoke", "type", "focus"):
                self._overlay_click(cx, cy, cid)

            def run():
                e = self._element(el)
                si_id = getattr(UIA, "UIA_ScrollItemPatternId", None)
                si_iface = getattr(UIA, "IUIAutomationScrollItemPattern", None)
                if si_id is not None and si_iface is not None and el.get("offscreen"):
                    try:
                        self._pattern(e, si_id, si_iface).ScrollIntoView()
                    except Exception:
                        pass
                if action == "type":
                    if _window_class(self.hwnd) == "#32770":
                        return _commit_dialog_text(self.hwnd, e, box, value, self._kill)
                    try:
                        self._pattern(e, UIA.UIA_ValuePatternId,
                                      UIA.IUIAutomationValuePattern).SetValue(str(value or ""))
                        return "value_pattern"
                    except Exception:
                        rv_id = getattr(UIA, "UIA_RangeValuePatternId", None)
                        rv_iface = getattr(UIA, "IUIAutomationRangeValuePattern", None)
                        if rv_id is not None and rv_iface is not None:
                            try:
                                self._pattern(e, rv_id, rv_iface).SetValue(float(value))
                                return "range_value_pattern"
                            except Exception:
                                pass
                        _ensure_foreground(self.hwnd)
                        e.SetFocus()
                        type_unicode(value or "", hwnd=self.hwnd, kill_switch=self._kill)
                        return "sendinput"
                if action in ("click", "invoke"):
                    for pat_id, iface, label in (
                        (UIA.UIA_InvokePatternId, UIA.IUIAutomationInvokePattern, "invoke_pattern"),
                        (UIA.UIA_TogglePatternId, UIA.IUIAutomationTogglePattern, "toggle_pattern"),
                        (UIA.UIA_SelectionItemPatternId, UIA.IUIAutomationSelectionItemPattern, "selection_item_pattern"),
                    ):
                        try:
                            p = self._pattern(e, pat_id, iface)
                            if label == "invoke_pattern":
                                p.Invoke()
                            elif label == "toggle_pattern":
                                before_t = p.CurrentToggleState
                                p.Toggle()
                                for _ in range(3):
                                    if p.CurrentToggleState != before_t:
                                        break
                                    time.sleep(0.01)
                            else:
                                p.Select()
                            return label
                        except Exception:
                            pass
                    try:
                        ec = self._pattern(e, UIA.UIA_ExpandCollapsePatternId, UIA.IUIAutomationExpandCollapsePattern)
                        exp_state = ec.CurrentExpandCollapseState
                        if exp_state in (0, 2):
                            ec.Expand()
                            return "expand_collapse_pattern"
                        if exp_state == 1:
                            ec.Collapse()
                            return "expand_collapse_pattern"
                    except Exception:
                        pass
                    la_id = getattr(UIA, "UIA_LegacyIAccessiblePatternId", None)
                    la_iface = getattr(UIA, "IUIAutomationLegacyIAccessiblePattern", None)
                    if la_id is not None and la_iface is not None:
                        try:
                            la = self._pattern(e, la_id, la_iface)
                            if str(la.CurrentDefaultAction or "").strip():
                                la.DoDefaultAction()
                                return "legacy_iaccessible_default_action"
                        except Exception:
                            pass
                    x, y, w, h = el["box"]
                    return click_at(int(x + w / 2), int(y + h / 2), hwnd=self.hwnd,
                                    kill_switch=getattr(self, "_kill", None))
                if action == "hover":
                    x, y, w, h = el["box"]
                    move_mouse(int(x + w / 2), int(y + h / 2), hwnd=self.hwnd,
                               kill_switch=getattr(self, "_kill", None))
                    return "hover"
                try:
                    e.SetFocus()
                except Exception as exc:
                    raise ValueError(f"Element is not UIA-focusable ({exc})") from exc
                return "focus"

            return {"mechanism": self._call(run)}

    def inspect_metadata(self, el):
        """Extract live UIA states, value (password-safe), RangeValue bounds, and LegacyIAccessible info."""
        def run():
            e = self._element(el)
            meta = {}
            try:
                meta["disabled"] = not bool(e.CurrentIsEnabled)
            except Exception:
                pass
            try:
                vp = self._pattern(e, UIA.UIA_ValuePatternId, UIA.IUIAutomationValuePattern)
                meta["readonly"] = bool(vp.CurrentIsReadOnly)
            except Exception:
                pass
            val = self._safe_element_value(e)
            if val is not None:
                meta["value"] = val
            try:
                tp = self._pattern(e, UIA.UIA_TogglePatternId, UIA.IUIAutomationTogglePattern)
                meta["checked"] = (int(tp.CurrentToggleState) == 1)
            except Exception:
                pass
            try:
                sp = self._pattern(e, UIA.UIA_SelectionItemPatternId, UIA.IUIAutomationSelectionItemPattern)
                meta["selected"] = bool(sp.CurrentIsSelected)
            except Exception:
                pass
            try:
                ec = self._pattern(e, UIA.UIA_ExpandCollapsePatternId, UIA.IUIAutomationExpandCollapsePattern)
                meta["expanded"] = (int(ec.CurrentExpandCollapseState) in (1, 2))
            except Exception:
                pass
            rv_id = getattr(UIA, "UIA_RangeValuePatternId", None)
            rv_iface = getattr(UIA, "IUIAutomationRangeValuePattern", None)
            if rv_id is not None and rv_iface is not None:
                try:
                    rv = self._pattern(e, rv_id, rv_iface)
                    meta["valuemin"] = float(rv.CurrentMinimum)
                    meta["valuemax"] = float(rv.CurrentMaximum)
                    meta["valuenow"] = float(rv.CurrentValue)
                except Exception:
                    pass
            la_id = getattr(UIA, "UIA_LegacyIAccessiblePatternId", None)
            la_iface = getattr(UIA, "IUIAutomationLegacyIAccessiblePattern", None)
            if la_id is not None and la_iface is not None:
                try:
                    la = self._pattern(e, la_id, la_iface)
                    da = str(la.CurrentDefaultAction or "").strip()
                    if da:
                        meta["legacy_default_action"] = da[:80]
                    if "value" not in meta and not el.get("is_password"):
                        lval = str(la.CurrentValue or "").strip()
                        if lval:
                            meta["value"] = lval[:400]
                except Exception:
                    pass
            return meta

        return self._call(run)

    def read_page(self, max_chars=2000):
        """Collect bounded static/label text from cached UIA nodes without invoking extra scans."""
        from .state import sanitize_ui_text

        bounded = max(80, min(int(max_chars), 8000))
        chunks = []
        seen = set()
        for node in self._last.values():
            if node.get("ctype") not in ("Text", "Document", "Edit", "ListItem", "TreeItem"):
                continue
            txt = sanitize_ui_text(node.get("name") or "", max_len=200)
            if not txt or txt in seen:
                continue
            seen.add(txt)
            chunks.append(txt)
            if sum(len(c) + 1 for c in chunks) >= bounded:
                break
        joined = sanitize_ui_text(" | ".join(chunks), max_len=bounded)
        return {
            "text": joined,
            "chars": len(joined),
            "utf8_bytes": len(joined.encode("utf-8")),
            "tokens_est": round(len(joined) / 4, 1),
            "tokens_note": "ASCII len(text)/4 estimate; non-Latin scripts may require more tokens.",
        }

    def drag(self, el, to_x=None, to_y=None, to_el=None, steps=12):
        """Smoothly drag a desktop element inside window bounds with guaranteed LEFTUP release."""
        with takeover_action_scope(getattr(self, "_takeover_guard", None)), self._cursor_scope("drag"):
            if sys.platform != "win32" or _u32 is None:
                raise RuntimeError("Windows desktop drag requires win32.")
            sx = int(el["box"][0] + el["box"][2] / 2)
            sy = int(el["box"][1] + el["box"][3] / 2)
            if to_el is not None:
                dx = int(to_el["box"][0] + to_el["box"][2] / 2)
                dy = int(to_el["box"][1] + to_el["box"][3] / 2)
            elif to_x is not None and to_y is not None:
                dx, dy = int(round(float(to_x))), int(round(float(to_y)))
            else:
                raise ValueError("Specify target_element_id or both to_x and to_y for drag.")
            win_bounds = self.bounds()
            sx, sy = _validate_window_point(win_bounds, sx, sy, label="Drag start")
            dx, dy = _validate_window_point(win_bounds, dx, dy, label="Drag end")
            n = max(4, min(int(steps), 40))
            res = drag_at(
                sx,
                sy,
                dx,
                dy,
                hwnd=self.hwnd,
                kill_switch=getattr(self, "_kill", None),
                button="left",
                steps=n,
                duration_ms=n * 10,
            )
            return {"x": sx, "y": sy, "to_x": dx, "to_y": dy, "steps": res["steps"]}

    def hover(self, el):
        with takeover_action_scope(getattr(self, "_takeover_guard", None)):
            x, y, w, h = el["box"]
            cx, cy = int(x + w / 2), int(y + h / 2)
            self._overlay_move(cx, cy, cursor_for_action("hover", role=el.get("role")), box=el["box"], wait=False)
            move_mouse(cx, cy, hwnd=self.hwnd, kill_switch=getattr(self, "_kill", None))
            return {"x": cx, "y": cy}

    def clear(self, el):
        def run():
            e = self._element(el)
            try:
                self._pattern(e, UIA.UIA_ValuePatternId,
                              UIA.IUIAutomationValuePattern).SetValue("")
                return "value_pattern_clear"
            except Exception:
                _ensure_foreground(self.hwnd)
                e.SetFocus()
                press(VK_A, (VK_CONTROL,), hwnd=self.hwnd)
                press(VK_DELETE, hwnd=self.hwnd)
                return "ctrl+a, delete"
        return self._call(run)

    def _pattern(self, element, pid, iface):
        """GetCurrentPattern returns IUnknown; cast it to the real pattern interface."""
        return element.GetCurrentPattern(pid).QueryInterface(iface)

    def _safe_element_value(self, e):
        try:
            if e.CurrentIsPassword:
                return "[REDACTED]"
        except Exception:
            pass
        try:
            return self._pattern(e, UIA.UIA_ValuePatternId,
                                 UIA.IUIAutomationValuePattern).CurrentValue[:400]
        except Exception:
            pass
        try:
            return self._pattern(e, UIA.UIA_TextPatternId,
                                 UIA.IUIAutomationTextPattern).DocumentRange.GetText(-1)[:400]
        except Exception:
            return None

    def read_value(self, el):
        if el.get("is_password"):
            return "[REDACTED]"
        def run():
            return self._safe_element_value(self._element(el))
        return self._call(run)

    def signature(self, target=None, *, is_secret: bool = False):
        """Lightweight O(1) signature without running a full UIA tree scan."""
        from .state import _EPHEMERAL_HMAC_KEY, is_sensitive_name

        redact_secret = bool(
            is_secret
            or (
                isinstance(target, dict)
                and (target.get("is_password") or is_sensitive_name(target.get("name")))
            )
        )

        def run():
            focus_fp = ""
            try:
                foc = self._uia.GetFocusedElement()
                if foc:
                    f_name = (foc.CurrentName or "")[:40]
                    f_type = _TYPE_NAMES.get(foc.CurrentControlType, "")
                    f_val = self._safe_element_value(foc) or ""
                    if f_val == "[REDACTED]":
                        focus_fp = f"{f_type}:{f_name}:[REDACTED]"
                    elif redact_secret or is_sensitive_name(f_name):
                        digest = (
                            hmac.new(_EPHEMERAL_HMAC_KEY, f_val.encode("utf-8"), hashlib.sha256).hexdigest()[:12]
                            if f_val
                            else ""
                        )
                        focus_fp = f"{f_type}:{f_name}:len={len(f_val)}:hmac:{digest}" if f_val else f"{f_type}:{f_name}:[REDACTED]"
                    else:
                        vh = hashlib.sha256(f_val.encode("utf-8")).hexdigest()[:12] if f_val else ""
                        focus_fp = f"{f_type}:{f_name}:len={len(f_val)}:h={vh}"
            except Exception:
                pass
            tgt_fp = ""
            if target is not None:
                try:
                    te = self._element(target)
                    tv = self._safe_element_value(te) or ""
                    parts = []
                    if tv == "[REDACTED]":
                        parts.append("[REDACTED]")
                    elif tv and redact_secret:
                        digest = hmac.new(_EPHEMERAL_HMAC_KEY, tv.encode("utf-8"), hashlib.sha256).hexdigest()[:12]
                        parts.append(f"len={len(tv)}:hmac:{digest}")
                    elif tv:
                        th = hashlib.sha256(tv.encode("utf-8")).hexdigest()[:12]
                        parts.append(f"len={len(tv)}:h={th}")
                    for attr, pid, iface, label in (
                        ("CurrentToggleState", UIA.UIA_TogglePatternId, UIA.IUIAutomationTogglePattern, "toggle"),
                        ("CurrentIsSelected", UIA.UIA_SelectionItemPatternId, UIA.IUIAutomationSelectionItemPattern, "sel"),
                        ("CurrentExpandCollapseState", UIA.UIA_ExpandCollapsePatternId, UIA.IUIAutomationExpandCollapsePattern, "exp"),
                    ):
                        try:
                            parts.append(f"{label}={int(getattr(self._pattern(te, pid, iface), attr))}")
                        except Exception:
                            pass
                    tgt_fp = ":".join(parts)
                except Exception:
                    pass
            return {
                "title": _window_title(self.hwnd),
                "focus": focus_fp,
                "target_value": tgt_fp,
                "n": len(self._last),
                "text": "",
            }
        return self._call(run)

    def _cursor_scope(self, op_name):
        coord = getattr(self, "_coordinator", None)
        if coord is None:
            return contextlib.nullcontext()
        return coord.acquire(getattr(self, "_session_id", f"hwnd:{self.hwnd}"), op_name)

    def _read_focused_text_snapshot(self):
        """Safely sample non-password focused UIA value/text for post-input readback checks."""
        if getattr(self, "_uia", None) is None:
            return None

        def run():
            try:
                foc = self._uia.GetFocusedElement()
                if not foc:
                    return None
                val = self._safe_element_value(foc)
                if val == "[REDACTED]":
                    return None
                return val
            except Exception:
                return None

        try:
            return self._call(run)
        except Exception:
            return None

    def scroll(self, dx=0, dy=0, x=None, y=None):
        if (x is None) != (y is None):
            raise ValueError("Supply both x and y together, or omit both to scroll at window center.")
        with takeover_action_scope(getattr(self, "_takeover_guard", None)), self._cursor_scope("scroll"):
            bx, by, bw, bh = self.bounds()
            if x is None:
                cx, cy = int(bx + bw / 2), int(by + bh / 2)
            else:
                cx, cy = _validate_window_point((bx, by, bw, bh), x, y, label="Scroll coordinate")
            self._overlay_move(cx, cy, cursor_for_action("scroll", dx=dx, dy=dy), wait=False)
            res = wheel_scroll(cx, cy, dx=dx, dy=dy, hwnd=self.hwnd, kill_switch=getattr(self, "_kill", None))
            return {**res, "x": cx, "y": cy, "verification_scope": "unverified_sendinput"}

    def press_key(self, key):
        with takeover_action_scope(getattr(self, "_takeover_guard", None)):
            vk, mods = parse_key_combo(key)
            press(vk, mods=mods, hwnd=self.hwnd)
            return {"key": key, "verification_scope": "unverified_sendinput"}

    def press_keys(self, keys, delay_ms=15):
        if not isinstance(keys, list) or not keys:
            raise ValueError("keys must be a non-empty list of key strings")
        if len(keys) > 200:
            raise ValueError("keys batch exceeds 200 items")
        bounded_delay = max(0, min(int(delay_ms), 500)) / 1000.0
        parsed = [parse_key_combo(k) for k in keys]
        with takeover_action_scope(getattr(self, "_takeover_guard", None)):
            _ensure_foreground(self.hwnd)
            for idx, (vk, mods) in enumerate(parsed):
                press(vk, mods=mods, hwnd=None)
                if bounded_delay > 0 and idx < len(parsed) - 1:
                    time.sleep(bounded_delay)
            return {"keys": list(keys), "count": len(keys), "verification_scope": "unverified_sendinput"}

    def click_coordinate(self, x, y, button="left", clicks=1):
        with takeover_action_scope(getattr(self, "_takeover_guard", None)), self._cursor_scope("click_at"):
            bounds = self.bounds()
            ix, iy = _validate_window_point(bounds, x, y)
            cid = cursor_for_action("click_at", is_blind_coord=True)
            self._overlay_move(ix, iy, cid, wait=False)
            self._overlay_click(ix, iy, cid, clicks=clicks)
            mech = click_at(ix, iy, hwnd=self.hwnd, kill_switch=getattr(self, "_kill", None),
                            button=button, clicks=clicks)
            return {
                "x": ix, "y": iy, "button": button, "clicks": clicks,
                "mechanism": mech, "verification_scope": "unverified_sendinput",
            }

    def drag_coordinate(self, x1, y1, x2, y2, button="left", steps=16, duration_ms=250):
        with takeover_action_scope(getattr(self, "_takeover_guard", None)), self._cursor_scope("drag_at"):
            bounds = self.bounds()
            sx, sy = _validate_window_point(bounds, x1, y1, label="Drag start")
            dx, dy = _validate_window_point(bounds, x2, y2, label="Drag end")
            cid = cursor_for_action("click_at", is_blind_coord=True)
            self._overlay_move(sx, sy, cid, wait=False)
            res = drag_at(
                sx, sy, dx, dy,
                hwnd=self.hwnd,
                kill_switch=getattr(self, "_kill", None),
                button=button,
                steps=steps,
                duration_ms=duration_ms,
            )
            self._overlay_move(dx, dy, cid, wait=False)
            return {**res, "duration_ms": int(duration_ms), "verification_scope": "unverified_sendinput"}

    def type_text(self, text, press_enter=False, max_length=1000, input_mode="unicode"):
        from .state import validate_type_text_args

        eff_max = 10000 if input_mode == "clipboard" and max_length == 1000 else max_length
        normalized = validate_type_text_args(
            text, press_enter=press_enter, max_length=eff_max, input_mode=input_mode
        )
        ks = getattr(self, "_kill", None)
        with takeover_action_scope(getattr(self, "_takeover_guard", None)), self._cursor_scope("type_text"):
            _ensure_foreground(self.hwnd, allow_owned_modal=True)
            if ks is not None:
                ks.pre_move()
            before_txt = self._read_focused_text_snapshot()
            if input_mode == "clipboard":
                clipboard_paste_text(normalized, hwnd=None, kill_switch=ks)
            else:
                lines = normalized.split("\n")
                for idx, seg in enumerate(lines):
                    if seg:
                        if input_mode == "vk_scan":
                            for ch in seg:
                                if ks is not None:
                                    ks.pre_move()
                                mapped = _char_to_vk_mods(ch)
                                if mapped is not None:
                                    press(mapped[0], mods=mapped[1], hwnd=None)
                                else:
                                    type_unicode(ch, hwnd=None, kill_switch=ks)
                        else:
                            type_unicode(seg, hwnd=None, kill_switch=ks)
                    if idx < len(lines) - 1:
                        press(0x0D, hwnd=None)
            if press_enter:
                press(0x0D, hwnd=None)
            after_txt = self._read_focused_text_snapshot()
            verified = before_txt is not None and after_txt is not None and after_txt != before_txt
            return {
                "typed_chars": len(text),
                "press_enter": bool(press_enter),
                "input_mode": input_mode,
                "verified": verified,
                "verification_scope": "uia_readback" if verified else "unverified_sendinput",
            }

    def close(self):
        self._takeover_guard = None
        ov = getattr(self, "_overlay", None)
        self._overlay = None
        try:
            from .overlay_manager import get_overlay_manager

            sid = getattr(self, "_session_id", f"hwnd:{self.hwnd}")
            get_overlay_manager().release_for_session(sid)
        except Exception:
            if ov is not None:
                try:
                    ov.close()
                except Exception:
                    pass
        if resolve_hide_os_cursor_enabled():
            from . import platform_win32

            platform_win32.restore_system_cursors()
        with self._cv:
            self._stop = True
            self._dead = True
            self._cv.notify_all()
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=2.0)
