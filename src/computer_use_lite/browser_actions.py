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
# AI Modification Note: Wave 0 extraction of browser DOM action dispatch, inspection,
# and privacy-safe state fingerprinting from browser_cdp.py.
"""Playwright/CDP element actions, coordinate input, inspection metadata, and signatures."""
from __future__ import annotations

import hashlib
import hmac
import time

from .browser_dom import _DIGEST_TEXT_JS, _IS_SENSITIVE_ELEM_JS, _NODE_PROBE_JS
from .cursor_overlay import cursor_for_action
from .resolver import StaleElementError
from .state import sanitize_ui_text, validate_key_spec, validate_type_text_args
from .takeover_guard import takeover_action_scope

_DATE_SETTER_JS = """function(rawVal) {
  const t = String(this.type || '').toLowerCase();
  if (this.tagName !== 'INPUT' || !['date','time','datetime-local','month','week'].includes(t)) {
    return {handled: false};
  }
  if (this.readOnly || this.disabled) return {handled: true, readonly: true};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set;
  if (setter) setter.call(this, String(rawVal));
  else this.value = String(rawVal);
  this.dispatchEvent(new Event('input', {bubbles: true}));
  this.dispatchEvent(new Event('change', {bubbles: true}));
  return {handled: true, value: String(this.value || '')};
}"""


def is_element_occluded(session, el) -> bool:
    sid = (el.get("ref") or {}).get("cdp_session_id")
    obj_id = session._resolve_node_id(el)
    if not obj_id:
        return False
    info = session._call_on_node(obj_id, """function() {
      const r = this.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) return {occluded: true};
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const hit = document.elementFromPoint(cx, cy);
      if (!hit) return {occluded: true};
      const ok = this.contains(hit) || (hit.tagName === 'LABEL' && hit.control === this);
      return {occluded: !ok};
    }""", session_id=sid)
    return bool((info or {}).get("occluded"))


def read_element_value(session, el):
    if el.get("is_password"):
        return "[REDACTED]"
    sid = (el.get("ref") or {}).get("cdp_session_id")
    obj_id = session._resolve_node_id(el)
    if not obj_id:
        return None
    return session._call_on_node(obj_id, f"""function() {{
      {_IS_SENSITIVE_ELEM_JS}
      if (_isSensitiveElem(this)) return '[REDACTED]';
      return (this.value !== undefined ? String(this.value) : (this.textContent || '')).slice(0, 400);
    }}""", session_id=sid)


def inspect_element_metadata(session, el) -> dict:
    """Extract rich interactive state (checked, selected, readonly, range bounds, select options)."""
    sid = (el.get("ref") or {}).get("cdp_session_id")
    obj_id = session._resolve_node_id(el)
    if not obj_id:
        return {}
    try:
        meta = session._call_on_node(obj_id, f"""function() {{
          {_IS_SENSITIVE_ELEM_JS}
          const _ab = (attr) => {{
            const v = this.getAttribute ? this.getAttribute(attr) : null;
            if (v === 'true') return true;
            if (v === 'false') return false;
            return null;
          }};
          const isSecret = {str(bool(el.get("is_password"))).lower()} || _isSensitiveElem(this);
          const out = {{
            input_type: this.type ? String(this.type).toLowerCase() : null,
            checked: this.checked !== undefined ? Boolean(this.checked) : _ab('aria-checked'),
            selected: this.selected !== undefined ? Boolean(this.selected) : _ab('aria-selected'),
            readonly: Boolean(this.readOnly || (this.getAttribute && this.getAttribute('aria-readonly') === 'true')),
            disabled: Boolean(this.disabled || (this.getAttribute && this.getAttribute('aria-disabled') === 'true')),
            expanded: _ab('aria-expanded'),
            pressed: _ab('aria-pressed'),
          }};
          const roleLow = String((this.getAttribute && this.getAttribute('role')) || '').toLowerCase();
          if (out.input_type === 'range' || out.input_type === 'number' || roleLow === 'slider' || roleLow === 'spinbutton'
              || (this.hasAttribute && (this.hasAttribute('aria-valuenow') || this.hasAttribute('aria-valuemin')))) {{
            out.valuemin = this.getAttribute?.('aria-valuemin') ?? (this.min !== '' ? this.min : null);
            out.valuemax = this.getAttribute?.('aria-valuemax') ?? (this.max !== '' ? this.max : null);
            const vn = this.getAttribute?.('aria-valuenow') ?? (this.value !== undefined ? String(this.value) : null);
            out.valuenow = isSecret ? '[REDACTED]' : vn;
          }}
          if (this.tagName === 'SELECT' && this.options) {{
            out.options = Array.from(this.options).slice(0, 40).map((o, idx) => ({{
              index: idx,
              value: String(o.value ?? ''),
              label: String(o.label ?? o.text ?? ''),
              selected: Boolean(o.selected),
            }}));
          }}
          if (this.placeholder !== undefined && this.placeholder !== '') {{
            out.placeholder = isSecret ? '[REDACTED]' : String(this.placeholder).slice(0, 200);
          }} else if (this.getAttribute && this.getAttribute('placeholder')) {{
            out.placeholder = isSecret ? '[REDACTED]' : String(this.getAttribute('placeholder')).slice(0, 200);
          }}
          if (this.value !== undefined || roleLow === 'textbox' || roleLow === 'searchbox') {{
            out.value = isSecret ? '[REDACTED]' : String(this.value !== undefined ? this.value : (this.textContent || '')).slice(0, 400);
          }}
          return out;
        }}""", session_id=sid)
        return {k: v for k, v in (meta or {}).items() if v is not None}
    except Exception:
        return {}
    finally:
        try:
            session._cdp_send("Runtime.releaseObject", {"objectId": obj_id}, session_id=sid)
        except Exception:
            pass


def perform_element_action(session, el, action, value=None, clear=True) -> dict:
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        if el.get("enabled") is False:
            raise RuntimeError(f"element {el.get('id') or el.get('name')} is disabled")
        if not session.headless and session.show_cursor:
            session._raise_playwright_browser_window(activate=False)

        ref = el.get("ref") or {}
        sid = ref.get("cdp_session_id")
        bx = el.get("box")
        x, y = session._center(el)
        expects_popup = False
        verification_scope = "same_frame_verified"
        obj_id = session._resolve_node_id(el)
        if obj_id:
            node_state = session._call_on_node(obj_id, _NODE_PROBE_JS, True, session_id=sid)
            if node_state:
                if node_state.get("disabled"):
                    raise RuntimeError("element is disabled")
                expects_popup = bool(node_state.get("opens_new_tab"))
                bx = node_state.get("box") or el["box"]
                if node_state.get("cross_origin") or sid:
                    try:
                        fx, fy = session._current_frame_offset(ref)
                        b_local = session._box_from_cdp_border(ref.get("backend_node_id"), session_id=sid)
                        bx = [round(b_local[0] + fx, 1), round(b_local[1] + fy, 1), b_local[2], b_local[3]]
                    except Exception:
                        pass
                is_oopif = bool(node_state.get("cross_origin") or sid)
                if is_oopif and node_state.get("click_rel_offset"):
                    ro = node_state["click_rel_offset"]
                    x, y = float(bx[0]) + float(ro[0]), float(bx[1]) + float(ro[1])
                elif not is_oopif and node_state.get("click_point"):
                    cp = node_state["click_point"]
                    x, y = float(cp[0]), float(cp[1])
                else:
                    x, y = session._center({"box": bx})
                if node_state.get("occluded"):
                    raise StaleElementError(f"element occluded at ({x:.1f}, {y:.1f})")
                if is_oopif:
                    hit_box = [x - 1, y - 1, 2, 2] if node_state.get("click_rel_offset") else bx
                    verification_scope = session._verify_top_frame_hit(ref, hit_box)
                elif node_state.get("in_iframe"):
                    verification_scope = session._verify_top_frame_hit(ref, [x - 1, y - 1, 2, 2])

        cid = cursor_for_action(action, role=el.get("role"), enabled=(el.get("enabled") is not False))
        session._move_cursor(x, y, cid, halo=bx)
        before_tabs = len(session._reconcile_pages()) if (action == "click" and expects_popup) else 0
        if action in ("click", "type", "focus"):
            session._dispatch_cursor("click", round(float(x), 1), round(float(y), 1), cid)
            session.page.mouse.click(x, y)
            if action == "click" and expects_popup:
                for _ in range(14):
                    if len(session._reconcile_pages()) > before_tabs:
                        break
                    try:
                        session.page.wait_for_timeout(15)
                    except Exception:
                        break
        if action == "type":
            date_handled = False
            if obj_id:
                try:
                    date_res = session._call_on_node(
                        obj_id, _DATE_SETTER_JS, "" if value is None else str(value), session_id=sid
                    )
                    date_handled = bool((date_res or {}).get("handled"))
                except Exception:
                    date_handled = False
            if not date_handled:
                if clear:
                    session.page.keyboard.press("Control+a")
                    session.page.keyboard.press("Backspace")
                if value is not None and str(value) != "":
                    session.page.keyboard.type(str(value))
        return {"x": round(x, 1), "y": round(y, 1), "verification_scope": verification_scope}


def hover_element(session, el) -> dict:
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        x, y = session._center(el)
        cid = cursor_for_action("hover", role=el.get("role"))
        session._move_cursor(x, y, cid, halo=el.get("box"))
        session.page.mouse.move(x, y)
        return {"x": x, "y": y}


def read_page_text(session, max_chars=2000) -> dict:
    """Return compact bounded visible text from the active browser page."""
    bounded = max(80, min(int(max_chars), 8000))
    raw = session.page.evaluate(
        "() => (document.body && document.body.innerText ? document.body.innerText : '').slice(0, 12000)"
    )
    clean = sanitize_ui_text(raw or "", max_len=bounded)
    return {
        "text": clean,
        "chars": len(clean),
        "utf8_bytes": len(clean.encode("utf-8")),
        "tokens_est": round(len(clean) / 4, 1),
        "tokens_note": "ASCII len(text)/4 estimate; non-Latin scripts (Arabic/CJK) may require 2-4x more tokens.",
    }


def drag_element(session, el, to_x=None, to_y=None, to_el=None, steps=12) -> dict:
    """Smoothly drag a browser element toward another element or explicit viewport coordinate."""
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        if el.get("enabled") is False:
            raise RuntimeError(f"element {el.get('id') or el.get('name')} is disabled")
        bx = el.get("box")
        sx, sy = session._center(el)
        verification_scope = "same_frame_verified"
        ref = el.get("ref") or {}
        sid = ref.get("cdp_session_id")
        obj_id = session._resolve_node_id(el)
        if obj_id:
            st = session._call_on_node(obj_id, _NODE_PROBE_JS, True, session_id=sid)
            if st:
                if st.get("disabled"):
                    raise RuntimeError("element is disabled")
                if st.get("occluded"):
                    raise StaleElementError(f"element occluded at ({sx:.1f}, {sy:.1f})")
                if st.get("click_point"):
                    sx, sy = float(st["click_point"][0]), float(st["click_point"][1])
                bx = st.get("box") or bx
        if to_el is not None:
            dx, dy = session._center(to_el)
        elif to_x is not None and to_y is not None:
            dx, dy = float(to_x), float(to_y)
        else:
            raise ValueError("Specify target_element_id or both to_x and to_y for drag.")
        vx, vy, vw, vh = session.bounds()
        dx = max(vx, min(vx + vw - 1, dx))
        dy = max(vy, min(vy + vh - 1, dy))
        cid = cursor_for_action("click", role=el.get("role"))
        session._move_cursor(sx, sy, cid, halo=bx)
        session.page.mouse.move(sx, sy)
        n = max(4, min(int(steps), 40))
        pressed = False
        try:
            session.page.mouse.down()
            pressed = True
            for i in range(1, n + 1):
                ix = sx + (dx - sx) * (i / n)
                iy = sy + (dy - sy) * (i / n)
                session.page.mouse.move(ix, iy)
            session._move_cursor(dx, dy, cid)
        finally:
            if pressed:
                try:
                    session.page.mouse.up()
                except Exception:
                    pass
        return {
            "x": round(sx, 1),
            "y": round(sy, 1),
            "to_x": round(dx, 1),
            "to_y": round(dy, 1),
            "steps": n,
            "verification_scope": verification_scope,
        }


def scroll_viewport(session, dx=0, dy=0, x=None, y=None) -> dict:
    if (x is None) != (y is None):
        raise ValueError("Supply both x and y together, or omit both to scroll at viewport center.")
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        vx, vy, vw, vh = session.bounds()
        if x is None:
            cx, cy = vx + vw / 2, vy + vh / 2
        else:
            fx, fy = float(x), float(y)
            if not (vx <= fx < vx + vw and vy <= fy < vy + vh):
                raise ValueError(f"Scroll coordinate ({fx}, {fy}) is outside viewport {[vx, vy, vw, vh]}")
            cx, cy = fx, fy
        session._move_cursor(cx, cy, cursor_for_action("scroll", dx=dx, dy=dy))
        session.page.mouse.move(cx, cy)
        session.page.mouse.wheel(dx, dy)
        pos = session.page.evaluate(
            "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => "
            "r([Math.round(window.scrollX), Math.round(window.scrollY)]))))"
        )
        return {
            "dx": dx, "dy": dy, "x": round(cx, 1), "y": round(cy, 1),
            "scroll_x": pos[0], "scroll_y": pos[1], "verification_scope": "dom_scroll",
        }


def drag_viewport_coordinate(session, x1, y1, x2, y2, button="left", steps=16, duration_ms=250) -> dict:
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        if button not in ("left", "right", "middle"):
            raise ValueError(f"Unsupported mouse button: {button!r}")
        vx, vy, vw, vh = session.bounds()
        sx, sy = float(x1), float(y1)
        dx, dy = float(x2), float(y2)
        for label, px, py in (("Drag start", sx, sy), ("Drag end", dx, dy)):
            if not (vx <= px < vx + vw and vy <= py < vy + vh):
                raise ValueError(f"{label} ({px}, {py}) is outside viewport {[vx, vy, vw, vh]}")
        cid = cursor_for_action("click_at", is_blind_coord=True)
        session._move_cursor(sx, sy, cid)
        session.page.mouse.move(sx, sy)
        n = max(4, min(int(steps), 40))
        pressed = False
        try:
            session.page.mouse.down(button=button)
            pressed = True
            for i in range(1, n + 1):
                ix = sx + (dx - sx) * (i / n)
                iy = sy + (dy - sy) * (i / n)
                session.page.mouse.move(ix, iy)
            session._move_cursor(dx, dy, cid)
        finally:
            if pressed:
                try:
                    session.page.mouse.up(button=button)
                except Exception:
                    pass
        return {
            "x1": round(sx, 1), "y1": round(sy, 1),
            "x2": round(dx, 1), "y2": round(dy, 1),
            "button": button, "steps": n, "duration_ms": int(duration_ms),
            "verification_scope": "unverified_cdp_input",
        }


def type_text_focused(session, text, press_enter=False, max_length=1000, input_mode="unicode") -> dict:
    eff_max = 10000 if input_mode == "clipboard" and max_length == 1000 else max_length
    normalized = validate_type_text_args(
        text, press_enter=press_enter, max_length=eff_max, input_mode=input_mode
    )
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        lines = normalized.split("\n")
        for idx, seg in enumerate(lines):
            if seg:
                session.page.keyboard.insert_text(seg)
            if idx < len(lines) - 1:
                session.page.keyboard.press("Enter")
        if press_enter:
            session.page.keyboard.press("Enter")
        return {
            "typed_chars": len(text),
            "press_enter": bool(press_enter),
            "input_mode": input_mode,
            "verified": False,
            "verification_scope": "unverified_cdp_input",
        }


def normalize_browser_key(key: str) -> str:
    validate_key_spec(key)
    aliases = {
        "ctrl": "Control", "esc": "Escape", "return": "Enter",
        "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight",
        "del": "Delete",
    }
    parts = [p.strip() for p in key.split("+") if p.strip()]
    return "+".join(aliases.get(p.lower(), p) for p in parts)


def press_single_key(session, key) -> dict:
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        normalized = normalize_browser_key(key)
        session.page.keyboard.press(normalized)
        return {"key": normalized, "verification_scope": "unverified_cdp_input"}


def press_key_sequence(session, keys, delay_ms=15) -> dict:
    if not isinstance(keys, list) or not keys:
        raise ValueError("keys must be a non-empty list of key strings")
    if len(keys) > 200:
        raise ValueError("keys batch exceeds 200 items")
    bounded_delay = max(0, min(int(delay_ms), 500)) / 1000.0
    normalized = [normalize_browser_key(k) for k in keys]
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        for idx, norm in enumerate(normalized):
            session.page.keyboard.press(norm)
            if bounded_delay > 0 and idx < len(normalized) - 1:
                time.sleep(bounded_delay)
        return {"keys": normalized, "count": len(normalized), "verification_scope": "unverified_cdp_input"}


def click_viewport_coordinate(session, x, y, button="left", clicks=1) -> dict:
    with takeover_action_scope(getattr(session, "_takeover_guard", None)):
        if button not in ("left", "right", "middle"):
            raise ValueError(f"Unsupported mouse button: {button!r}")
        if clicks < 1 or clicks > 3:
            raise ValueError(f"Unsupported click count: {clicks}")
        vx, vy, vw, vh = session.bounds()
        if not (vx <= x < vx + vw and vy <= y < vy + vh):
            raise ValueError(f"Coordinate ({x}, {y}) is outside viewport {[vx, vy, vw, vh]}")
        cid = cursor_for_action("click_at", is_blind_coord=True)
        session._move_cursor(x, y, cid)
        session._dispatch_cursor(
            "click", round(float(x), 1), round(float(y), 1), cid, {"button": button, "clicks": clicks}
        )
        session.page.mouse.click(x, y, button=button, click_count=clicks)
        return {"x": x, "y": y, "button": button, "clicks": clicks, "verification_scope": "unverified_cdp_input"}


def target_signature(session, target) -> dict:
    """Inspect target element value, control state, readonly flag, and subframe text via CDP."""
    ref = (target or {}).get("ref") or {}
    bid = ref.get("backend_node_id")
    if not bid:
        return {"target_value": "", "target_frame": "", "target_readonly": False}
    sid = ref.get("cdp_session_id")
    is_subframe = bool(ref.get("frame_id") or sid)
    obj_id = None
    try:
        resolved = session._cdp_send("DOM.resolveNode", {"backendNodeId": int(bid)}, session_id=sid)
        obj_id = (resolved.get("object") or {}).get("objectId")
        if not obj_id:
            return {"target_value": "__detached__", "target_frame": "", "target_readonly": False}
        fn = f"""function() {{
          {_IS_SENSITIVE_ELEM_JS}
          const val = this.value !== undefined ? String(this.value) : (this.textContent || '').slice(0, 80);
          const ro = !!(this.readOnly || (this.getAttribute && this.getAttribute('aria-readonly') === 'true'));
          const chk = this.checked !== undefined ? String(!!this.checked)
            : (this.getAttribute ? this.getAttribute('aria-checked') : null);
          const exp = this.getAttribute ? this.getAttribute('aria-expanded') : null;
          const prs = this.getAttribute ? this.getAttribute('aria-pressed') : null;
          const sel = this.selected !== undefined ? String(!!this.selected)
            : (this.getAttribute ? this.getAttribute('aria-selected') : null);
          const open = this.open !== undefined ? String(!!this.open) : null;
          {_DIGEST_TEXT_JS}
          const inSubdoc = Boolean(
            {str(is_subframe).lower()}
            || (this.ownerDocument && (this.ownerDocument !== document || window !== window.top))
          );
          const bodyText = inSubdoc && this.ownerDocument && this.ownerDocument.body
            ? _digestText(this.ownerDocument.body.innerText || '') : '';
          return {{
            ro,
            secret: _isSensitiveElem(this),
            val,
            chk: chk === null ? '' : String(chk),
            exp: exp === null ? '' : String(exp),
            prs: prs === null ? '' : String(prs),
            sel: sel === null ? '' : String(sel),
            open: open === null ? '' : String(open),
            doc_text: bodyText,
          }};
        }}"""
        call = session._cdp_send(
            "Runtime.callFunctionOn",
            {"objectId": obj_id, "functionDeclaration": fn, "returnByValue": True},
            session_id=sid,
        )
        info = (call.get("result") or {}).get("value") or {}
    except Exception:
        return {"target_value": "__detached__", "target_frame": "", "target_readonly": False}
    finally:
        if obj_id:
            try:
                session._cdp_send("Runtime.releaseObject", {"objectId": obj_id}, session_id=sid)
            except Exception:
                pass
    val = info.get("val") or ""
    if info.get("secret"):
        vh = hmac.new(session._sig_hmac_key, val.encode("utf-8"), hashlib.sha256).hexdigest()[:12] if val else ""
        val_fp = f"[REDACTED]:len={len(val)}:ephem={vh}"
    else:
        vh = hashlib.sha256(val.encode("utf-8")).hexdigest()[:12] if val else ""
        val_fp = f"len={len(val)}:h={vh}"
    ro = bool(info.get("ro"))
    tgt_fp = (
        f"ro={int(ro)}:chk={info.get('chk', '')}:exp={info.get('exp', '')}:"
        f"prs={info.get('prs', '')}:sel={info.get('sel', '')}:open={info.get('open', '')}:{val_fp}"
    )
    return {
        "target_value": tgt_fp,
        "target_frame": info.get("doc_text") or "",
        "target_readonly": ro,
    }


def page_signature(session, target=None) -> dict:
    """Cheap privacy-safe state fingerprint for post-action diffing (hashes active value)."""
    url = session._safe_url()
    tgt = target_signature(session, target) if target is not None else {
        "target_value": "", "target_frame": "", "target_readonly": False,
    }
    try:
        raw = session.page.evaluate(f"""() => {{
          {_IS_SENSITIVE_ELEM_JS}
          const els = document.querySelectorAll('input,button,a,select,textarea,[role]');
          const ae = document.activeElement;
          let aeTag = '', aeVal = '', aeSecret = false;
          if (ae) {{
            aeTag = ae.tagName || '';
            aeSecret = _isSensitiveElem(ae);
            aeVal = ae.value !== undefined ? String(ae.value) : (ae.textContent || '').slice(0, 80);
          }}
          {_DIGEST_TEXT_JS}
          return {{
            title: document.title,
            ae_tag: aeTag,
            ae_val: aeVal,
            ae_secret: aeSecret,
            text: _digestText(document.body.innerText || ''),
            n: els.length,
          }};
        }}""")
    except Exception as exc:
        msg = str(exc).lower()
        if "execution context" in msg or "navigat" in msg:
            return {
                "url": session._safe_url() or url, "title": "", "focus": "", "text": "", "n": 0,
                "target_value": tgt["target_value"], "target_frame": tgt["target_frame"],
                "target_readonly": tgt["target_readonly"],
            }
        raise
    ae_val = raw.get("ae_val") or ""
    if raw.get("ae_secret"):
        ephem = hmac.new(session._sig_hmac_key, ae_val.encode("utf-8"), hashlib.sha256).hexdigest()[:12] if ae_val else ""
        focus_fp = f"{raw.get('ae_tag', '')}:[REDACTED]:len={len(ae_val)}:ephem={ephem}"
    else:
        val_hash = hashlib.sha256(ae_val.encode("utf-8")).hexdigest()[:12] if ae_val else ""
        focus_fp = f"{raw.get('ae_tag', '')}:len={len(ae_val)}:h={val_hash}"
    tab_count = len(session._reconcile_pages())
    return {
        "url": session._safe_url() or url,
        "title": raw.get("title", ""),
        "focus": focus_fp,
        "text": raw.get("text", ""),
        "n": raw.get("n", 0),
        "target_value": tgt["target_value"],
        "target_frame": tgt["target_frame"],
        "target_readonly": tgt["target_readonly"],
        "tabs": tab_count,
    }
