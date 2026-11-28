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
# AI Modification Note: CUL 0.2 Phase 2 failing-first TDD tests covering Part A
# (review_checkout read_page fallback), Part B (safe_replay policy/audit/confirm/drift/
# origin/provenance/secrets/opt-in), and Part C (observation unified hash-chain integrity,
# event sonar, conservative pre-parser, zero instructions injection, zero mid-session drift).
"""TDD suite for CUL 0.2 Phase 2 (Safe Replay & Unified Observation)."""
from __future__ import annotations

import asyncio
import http.server
import json
import os
from pathlib import Path
import socketserver
import subprocess
import sys
import threading

import pytest

from computer_use_lite import mcp_server, state, verbs
from computer_use_lite.secrets_store import SecretStore
from computer_use_lite.session_manager import SessionManager


class _Phase2Handler(http.server.BaseHTTPRequestHandler):
    drift_mode = False

    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path.startswith("/checkout"):
            body = """<!doctype html><html><body>
                <label for="addr">Shipping Address</label>
                <input id="addr" aria-label="Shipping Address" type="text" placeholder="Address" />
                <label for="promo">Promo Code</label>
                <input id="promo" aria-label="Promo Code" type="text" placeholder="Promo" />
                <div id="order_summary">Subtotal: $59.00 | Shipping: Free | Total: $59.00</div>
                <button id="place_order" onclick="document.getElementById('status').textContent='PLACED:'+document.getElementById('addr').value+'|'+document.getElementById('promo').value">Place Order</button>
                <div id="status">PENDING</div>
            </body></html>"""
        elif self.path.startswith("/login"):
            body = """<!doctype html><html><body>
                <input id="usr" aria-label="Username" type="text" />
                <input id="pw" aria-label="Password" type="password" />
                <button id="go" onclick="document.getElementById('status').textContent=document.getElementById('usr').value+':'+document.getElementById('pw').value.length">Sign In</button>
                <div id="status">IDLE</div>
            </body></html>"""
        elif self.path.startswith("/drift"):
            if _Phase2Handler.drift_mode:
                body = """<!doctype html><html><body>
                    <input id="name_in" aria-label="Project Name" type="text" />
                    <div role="alert" id="warn_msg">Warning: Deployment button renamed due to policy check.</div>
                    <button id="alt_btn" onclick="document.getElementById('out').textContent='ALT'">Renamed Action</button>
                    <div id="out">WAIT</div>
                </body></html>"""
            else:
                body = """<!doctype html><html><body>
                    <input id="name_in" aria-label="Project Name" type="text" />
                    <button id="save_btn" onclick="document.getElementById('out').textContent='SAVED:'+document.getElementById('name_in').value">Save Project</button>
                    <div id="out">WAIT</div>
                </body></html>"""
        elif self.path.startswith("/alerts"):
            body = """<!doctype html><html><body>
                <div style="display:none" id="hidden_noise">SECRET_HIDDEN_DECORATION</div>
                <div role="alert" id="err_banner">Error: Payment gateway requires verification!</div>
                <div aria-live="polite" id="confirm_text">Confirm deletion of workspace? Total remaining: $12.00</div>
                <form><input id="req_email" aria-label="Work Email" type="email" required /></form>
                <button id="btn_vis" onclick="document.getElementById('confirm_text').textContent='Deleted OK'">Confirm Delete</button>
                <button id="btn_hid" style="display:none">Hidden Ghost Button</button>
            </body></html>"""
        else:
            body = """<!doctype html><html><body>
                <input id="q" aria-label="Search Box" type="text" />
                <button id="sub" onclick="document.getElementById('out').textContent='DONE:'+document.getElementById('q').value">Apply</button>
                <div id="out">INIT</div>
            </body></html>"""
        raw = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class _Phase2Server:
    def __enter__(self):
        class _TCP(socketserver.ThreadingMixIn, http.server.HTTPServer):
            allow_reuse_address = True

        self._srv = _TCP(("127.0.0.1", 0), _Phase2Handler)
        self._th = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._th.start()
        host, port = self._srv.server_address
        self.base_url = f"http://{host}:{port}"
        return self

    def __exit__(self, *_a):
        self._srv.shutdown()
        self._srv.server_close()
        self._th.join(timeout=2)


def _find_eid(line_map: str, needle: str) -> str:
    for ln in line_map.splitlines():
        if ln.startswith("e") and needle in ln:
            return ln.split("|", 1)[0]
    raise AssertionError(f"Could not find {needle!r} in:\n{line_map}")


def test_phase2_review_checkout_empty_summary_fallback_reads_page(monkeypatch):
    """Part A: review_checkout with empty summary_element_ids must fall back to read_page without bumping revision."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")

    async def scenario():
        with _Phase2Server() as srv:
            mgr = SessionManager()
            try:
                opened = await mgr.open_browser(url=f"{srv.base_url}/checkout", headless=True, auto_discover=True)
                lm = opened["discovery"]["line_map"]
                addr_id = _find_eid(lm, "Shipping Address")
                promo_id = _find_eid(lm, "Promo Code")
                order_btn = _find_eid(lm, "Place Order")

                prep = await verbs.prepare_checkout(
                    mgr,
                    fields=[
                        {"element_id": addr_id, "action": "type", "value": "42 Giza Rd"},
                        {"element_id": promo_id, "action": "type", "value": "SAVE10"},
                    ],
                )
                rev_before = prep["discovery"]["stats"]["revision"]

                # Call review_checkout WITHOUT summary_element_ids and WITHOUT prior include_static_text=True
                rev = await verbs.review_checkout(mgr, submit_element_id=order_btn, intent="review summary")
                assert rev["ok"] is True
                assert rev["revision"] == rev_before, "review_checkout read_page fallback must not mutate revision"
                assert rev["summary"], "review_checkout returned empty summary despite $59.00 on page"
                joined = "\n".join(rev["summary"])
                assert "$59.00" in joined
                assert "[UNTRUSTED_UI_TEXT]" in joined

                done = await verbs.submit_order(
                    mgr,
                    target_element_id=order_btn,
                    review_token=rev["review_token"],
                    confirm=True,
                    intent="submit confirmed order",
                )
                assert done["ok"] is True
            finally:
                await mgr.close_all()

    asyncio.run(scenario())


def test_phase2_safe_replay_policy_audit_and_confirm_gate_never_bypassed(monkeypatch, tmp_path):
    """Part B (1,2): Replayed steps execute through SafetyPolicy + audit chain and NEVER replay past confirm=True."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    audit_log = tmp_path / "replay_audit.jsonl"
    monkeypatch.setenv("CUL_AUDIT_LOG_PATH", str(audit_log))
    replay_path = tmp_path / "replay_memory.json"

    from computer_use_lite import safe_replay

    store = safe_replay.ReplayStore(store_path=replay_path)
    async def scenario():
        with _Phase2Server() as srv:
            origin = srv.base_url
            entry = store.record_workflow(
                origin=origin,
                workflow_key="checkout_flow",
                steps=[
                    {"action": "type", "target": {"role": "textbox", "name": "Shipping Address"}, "value": "42 Giza Rd"},
                    {"action": "type", "target": {"role": "textbox", "name": "Promo Code"}, "value": "SAVE10"},
                    {"action": "click", "target": {"role": "button", "name": "Place Order"}, "confirm": True},
                ],
                task_id="t5_checkout",
                source_run="run_001",
            )
            disk_raw = replay_path.read_text(encoding="utf-8")
            assert '"confirm": true' not in disk_raw.lower()
            assert '"confirmed": true' not in disk_raw.lower()
            assert entry["steps"][2]["requires_confirmation"] is True

            # Poison stored JSON with confirm=True as adversarial tamper check
            raw_obj = json.loads(disk_raw)
            raw_obj["entries"][0]["steps"][2]["confirm"] = True
            raw_obj["entries"][0]["steps"][2]["confirmed"] = True
            replay_path.write_text(json.dumps(raw_obj), encoding="utf-8")

            mgr = SessionManager(replay_store=store)
            try:
                await mgr.open_browser(url=f"{srv.base_url}/checkout", headless=True, auto_discover=True)
                res = await mgr.replay_workflow(workflow_key="checkout_flow", allow_replay=True)
                assert res["ok"] is False
                assert res["confirmation_required"] is True
                assert res["requires_confirmation"] is True
                assert res["completed"] == 2
                assert res["stopped_reason"] == "confirmation_required"
                assert "discovery" in res and "REV:" in res["discovery"]["line_map"]
                # Verify reversible steps logged replay=True and order was NOT placed
                obs = await mgr.find(None, "Shipping Address")
                assert obs["count"] >= 1
            finally:
                await mgr.close_all()

    asyncio.run(scenario())
    events = [json.loads(ln) for ln in audit_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    replay_steps = [e for e in events if e.get("replay") is True]
    assert len(replay_steps) >= 2
    assert any(e.get("action") == "replay_confirm_gate" for e in events)
    assert state.verify_audit_chain(audit_log, strict=True)["valid"] is True


def test_phase2_safe_replay_semantic_identity_and_drift_fallback_audit(monkeypatch, tmp_path):
    """Part B (3,4): Zero CSS/XPath stored; semantic drift aborts replay cleanly, bundles REV:N, and logs fallback."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    audit_log = tmp_path / "drift_audit.jsonl"
    monkeypatch.setenv("CUL_AUDIT_LOG_PATH", str(audit_log))
    _Phase2Handler.drift_mode = False

    from computer_use_lite import safe_replay

    replay_path = tmp_path / "drift_replay.json"
    store = safe_replay.ReplayStore(store_path=replay_path)
    async def scenario():
        with _Phase2Server() as srv:
            store.record_workflow(
                origin=srv.base_url,
                workflow_key="save_proj",
                steps=[
                    {"action": "type", "target": {"role": "textbox", "name": "Project Name"}, "value": "Orion", "css": "#name_in", "xpath": "//input"},
                    {"action": "click", "target": {"role": "button", "name": "Save Project"}, "selector": "#save_btn", "backend_node_id": 999},
                ],
                task_id="drift_task",
                source_run="run_drift_1",
            )
            disk_text = replay_path.read_text(encoding="utf-8")
            for forbidden in ("#name_in", "//input", "#save_btn", "backend_node_id", "xpath", '"css"'):
                assert forbidden not in disk_text, f"Forbidden raw selector token leaked to replay store: {forbidden}"

            _Phase2Handler.drift_mode = True
            mgr = SessionManager(replay_store=store)
            try:
                await mgr.open_browser(url=f"{srv.base_url}/drift", headless=True, auto_discover=True)
                res = await mgr.replay_workflow(workflow_key="save_proj", allow_replay=True)
                assert res["ok"] is False
                assert res["drift_detected"] is True
                assert res["fallback_to_live"] is True
                assert res["completed"] == 1
                assert res["failed_step_index"] == 1
                assert "Renamed Action" in res["discovery"]["line_map"]
            finally:
                _Phase2Handler.drift_mode = False
                await mgr.close_all()

    asyncio.run(scenario())
    events = [json.loads(ln) for ln in audit_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    fallbacks = [e for e in events if e.get("action") == "replay_fallback"]
    assert len(fallbacks) == 1
    assert fallbacks[0]["reason"] == "semantic_drift"
    assert state.verify_audit_chain(audit_log, strict=True)["valid"] is True


def test_phase2_safe_replay_origin_scoping_provenance_secrets_and_crud(monkeypatch, tmp_path):
    """Part B (5,6): Enforce origin A != B isolation, full provenance, secret non-storage, and list/delete commands."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    from computer_use_lite import safe_replay

    replay_path = tmp_path / "crud_replay.json"
    vault_path = tmp_path / "vault.json"
    sec_store = SecretStore(store_path=vault_path)
    sec_store.set_secret("app_pw", "TopSecretPassword!88")
    store = safe_replay.ReplayStore(store_path=replay_path)

    async def scenario():
        with _Phase2Server() as srv_a, _Phase2Server() as srv_b:
            entry = store.record_workflow(
                origin=srv_a.base_url,
                workflow_key="login_flow",
                steps=[
                    {"action": "type", "target": {"role": "textbox", "name": "Username"}, "value": "alice"},
                    {"action": "type", "target": {"role": "textbox", "name": "Password"}, "value": "TopSecretPassword!88", "is_secret": True},
                    {"action": "click", "target": {"role": "button", "name": "Sign In"}},
                ],
                task_id="t1_login",
                source_run="run_login_01",
            )
            disk_text = replay_path.read_text(encoding="utf-8")
            assert "TopSecretPassword!88" not in disk_text
            assert entry["origin"] == srv_a.base_url
            assert entry["provenance"]["task_id"] == "t1_login"
            assert entry["provenance"]["source_run"] == "run_login_01"
            assert entry["provenance"]["recorded_at"]

            # Origin B MUST refuse Origin A's replay entry
            mgr = SessionManager(replay_store=store, secret_store=sec_store)
            try:
                await mgr.open_browser(url=f"{srv_b.base_url}/login", headless=True, auto_discover=True)
                assert store.find_workflow(srv_b.base_url, "login_flow") is None
                blocked = await mgr.replay_workflow(workflow_key="login_flow", allow_replay=True)
                assert blocked["ok"] is False
                assert blocked["fallback_to_live"] is True
                assert blocked["completed"] == 0
            finally:
                await mgr.close_all()

            listed = store.list_entries()
            assert len(listed) == 1 and listed[0]["entry_id"] == entry["entry_id"]
            assert store.delete_entry(entry["entry_id"]) is True
            assert store.list_entries() == []

    asyncio.run(scenario())


def test_phase2_replay_opt_in_default_off_and_no_mid_session_tool_drift(monkeypatch, tmp_path):
    """Part B (7) & Part C (5): Replay is OFF by default; MCP tool list never mutates mid-session."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    monkeypatch.delenv("CUL_ENABLE_REPLAY", raising=False)

    srv_off, mgr_off = mcp_server.build_server()
    tools_before = sorted(t.name for t in srv_off._tool_manager.list_tools())
    assert "replay_memory" not in tools_before
    # Toggling env mid-session MUST NOT alter already-built server's tool roster (cache stability)
    monkeypatch.setenv("CUL_ENABLE_REPLAY", "1")
    tools_after = sorted(t.name for t in srv_off._tool_manager.list_tools())
    assert tools_before == tools_after

    async def _check_default_refusal():
        try:
            with pytest.raises(PermissionError, match="CUL_ENABLE_REPLAY"):
                await mgr_off.replay_workflow(workflow_key="any")
        finally:
            await mgr_off.close_all()

    asyncio.run(_check_default_refusal())

    # Opt-in at startup via CUL_ENABLE_REPLAY=1 exposes replay_memory CRUD/run cleanly
    replay_path = tmp_path / "mcp_replay.json"
    monkeypatch.setenv("CUL_REPLAY_STORE_PATH", str(replay_path))
    srv_on, mgr_on = mcp_server.build_server()
    assert "replay_memory" in {t.name for t in srv_on._tool_manager.list_tools()}

    async def _exercise_mcp_replay():
        try:
            empty = await srv_on.call_tool("replay_memory", {"action": "list"})
            assert not empty.isError and json.loads(empty.content[0].text)["count"] == 0
            with _Phase2Server() as srv:
                opened = await srv_on.call_tool("open_browser", {"url": f"{srv.base_url}/", "headless": True})
                lm = opened.content[0].text
                q_id = _find_eid(lm, "Search Box")
                sub_id = _find_eid(lm, "Apply")
                await srv_on.call_tool(
                    "act_batch",
                    {
                        "steps": [
                            {"element_id": q_id, "action": "type", "value": "phase2_mcp"},
                            {"element_id": sub_id, "action": "click"},
                        ]
                    },
                )
                saved = await srv_on.call_tool("replay_memory", {"action": "save", "workflow_key": "mcp_smoke"})
                assert not saved.isError
                saved_json = json.loads(saved.content[0].text)
                assert saved_json["ok"] is True and saved_json["step_count"] == 2
                listed = await srv_on.call_tool("replay_memory", {"action": "list"})
                assert json.loads(listed.content[0].text)["count"] == 1
                await srv_on.call_tool("navigate", {"action": "goto", "url": f"{srv.base_url}/"})
                replayed = await srv_on.call_tool("replay_memory", {"action": "replay", "workflow_key": "mcp_smoke"})
                assert not replayed.isError
                rep_json = json.loads(replayed.content[0].text)
                assert rep_json["ok"] is True and rep_json["completed"] == 2
                assert "REV:" in replayed.content[1].text
                deleted = await srv_on.call_tool("replay_memory", {"action": "delete", "entry_id": saved_json["entry_id"]})
                assert json.loads(deleted.content[0].text)["ok"] is True
                assert json.loads((await srv_on.call_tool("replay_memory", {"action": "list"})).content[0].text)["count"] == 0
        finally:
            await mgr_on.close_all()

    asyncio.run(_exercise_mcp_replay())


def test_phase2_observation_unified_hash_chain_tamper_and_preparser(monkeypatch):
    """Part C (1-4): Unified observation emits full catalog + sonar + integrity chain and preserves alerts/confirmations."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    from computer_use_lite import observation

    # 1. Conservative pre-parser prunes decorative noise but NEVER strips errors/confirmations/alerts
    noisy = "\n\n---\n\n===\nConfirm deletion of workspace? Total remaining: $12.00\n\nError: Payment failed\n\n   \n"
    cleaned = observation.prune_page_text(noisy)
    assert "Confirm deletion of workspace?" in cleaned
    assert "Total remaining: $12.00" in cleaned
    assert "Error: Payment failed" in cleaned
    assert "---" not in cleaned and "===" not in cleaned

    async def scenario():
        with _Phase2Server() as srv:
            mgr = SessionManager()
            try:
                o1 = await mgr.open_browser(url=f"{srv.base_url}/alerts", headless=True, auto_discover=True)
                lm1 = o1["discovery"]["line_map"]
                st1 = o1["discovery"]["stats"]
                assert "MODE:diff" not in lm1
                assert "Confirm Delete" in lm1
                assert "Hidden Ghost Button" not in lm1
                assert "SECRET_HIDDEN_DECORATION" not in lm1
                assert st1["integrity"]["obs_seq"] == 1
                assert st1["integrity"]["prev_obs_hash"] == "0" * 64
                assert len(st1["integrity"]["obs_hash"]) == 64
                assert st1["sonar"]["alerts"], "Expected role=alert / aria-live sonar capture"
                assert any("Payment gateway requires verification" in a for a in st1["sonar"]["alerts"])

                # Trigger click -> second full observation extends hash chain cleanly
                btn_id = _find_eid(lm1, "Confirm Delete")
                a2 = await mgr.act(None, btn_id, "click", confirm=True, intent="test second observation", auto_discover=True)
                st2 = a2["discovery"]["stats"]
                assert "MODE:diff" not in a2["discovery"]["line_map"]
                assert st2["integrity"]["obs_seq"] == 2
                assert st2["integrity"]["prev_obs_hash"] == st1["integrity"]["obs_hash"]
                assert st2["integrity"]["obs_hash"] != st1["integrity"]["obs_hash"]

                chain_check = observation.verify_observation_chain([st1["integrity"], st2["integrity"]])
                assert chain_check["valid"] is True and chain_check["entries"] == 2

                # Tamper detection on replaced/modified observation
                tampered = [dict(st1["integrity"]), {**st2["integrity"], "page_state_hash": "f" * 64}]
                bad_check = observation.verify_observation_chain(tampered)
                assert bad_check["valid"] is False and bad_check["broken_at"] == 2

                # Never leak page content into MCP server instructions
                srv_mcp, _ = mcp_server.build_server(mgr)
                assert "Payment gateway" not in srv_mcp.instructions
                assert "alerts" not in srv_mcp.instructions
            finally:
                await mgr.close_all()

    asyncio.run(scenario())


def test_phase2_lazy_win32_import_clean():
    """observation.py and safe_replay.py must never import desktop_uia or LoadLibrary user32 eagerly."""
    code = (
        "import sys; "
        "import computer_use_lite.observation, computer_use_lite.safe_replay; "
        "assert 'computer_use_lite.desktop_uia' not in sys.modules"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(Path(__file__).resolve().parents[1]),
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
