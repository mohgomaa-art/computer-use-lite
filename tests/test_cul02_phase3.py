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
"""Phase 3 TDD invariant tests: passive_crawler.py and gated js_query / run_js."""
from __future__ import annotations

import asyncio
import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse
from pathlib import Path

import pytest

from computer_use_lite import mcp_server, safety_policy, state
from computer_use_lite.session_manager import SessionManager

PHASE2_DEFAULT_SCHEMA_SHA256 = "8e4994bbdf3e199a7328ddbf945f66df671f0c6cf66a41c84b9e2f8205b4ffbc"
PHASE2_VERBS_SCHEMA_SHA256 = "b9f804e0dcca97e66bc0a2715879ec2903ba125d9b08589fcf2fc1a58d68588a"


class _Phase3Handler(http.server.BaseHTTPRequestHandler):
    hits: list[dict] = []
    server_delay_s: float = 0.0

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        if _Phase3Handler.server_delay_s > 0:
            time.sleep(_Phase3Handler.server_delay_s)
        u = urlparse(self.path)
        _Phase3Handler.hits.append(
            {
                "path": u.path,
                "query": u.query,
                "cookie": self.headers.get("Cookie"),
                "auth": self.headers.get("Authorization"),
                "at": time.perf_counter(),
            }
        )
        status = 200
        headers: dict[str, str] = {"Content-Type": "text/html; charset=utf-8"}

        if u.path == "/hub":
            body = """<!doctype html><html><head><title>Docs Hub</title></head><body>
                <h1>Catalog Hub</h1>
                <a href="/docs/guide">Guide Page</a>
                <a href="/docs/faq">FAQ Page</a>
                <a href="/logout">Sign Out</a>
                <a href="/delete/42">Delete Item</a>
                <a href="/unsubscribe">Unsubscribe</a>
                <a href="/checkout">Checkout</a>
                <a href="/payment">Payment</a>
                <a href="/cart/add?id=1">Add To Cart</a>
                <a href="/docs/item?do=delete">Do Delete</a>
                <a href="/docs/item?action=mutate">Action Mutate</a>
                <a href="/dashboard">Dashboard</a>
                <a href="/spa_only">SPA Page</a>
                <a href="/set_cookie_page">Cookie Page</a>
                <a href="/private_cache">Private Page</a>
                <a href="https://evil.example/collect">External Link</a>
            </body></html>"""
        elif u.path == "/docs/guide":
            body = """<!doctype html><html><head><title>Guide Title</title></head><body>
                <h1>Guide Content</h1>
                <p>Structured guide explaining verified non-mutating workflows.</p>
                <a href="/docs/deep1">Deep One</a>
                <a href="/docs/deep2">Deep Two</a>
            </body></html>"""
        elif u.path == "/docs/faq":
            body = """<!doctype html><html><head><title>FAQ Title</title></head><body>
                <h1>Frequently Asked Questions</h1>
                <p>Answers without mutations or session cookies.</p>
            </body></html>"""
        elif u.path in ("/docs/deep1", "/docs/deep2", "/docs/extra1", "/docs/extra2", "/docs/extra3"):
            body = f"<!doctype html><html><head><title>Doc {u.path}</title></head><body><p>Detail for {u.path}</p></body></html>"
        elif u.path == "/spa_only":
            body = """<!doctype html><html><head><title>App Shell</title></head><body>
                <div id="root"></div>
                <noscript>Please enable JavaScript to view this app.</noscript>
                <script src="/bundle.js"></script>
            </body></html>"""
        elif u.path == "/set_cookie_page":
            headers["Set-Cookie"] = "sid=secret_session_cookie; HttpOnly"
            body = "<!doctype html><html><head><title>Auth Cookie</title></head><body><p>Private session data</p></body></html>"
        elif u.path == "/private_cache":
            headers["Cache-Control"] = "private, no-store"
            body = "<!doctype html><html><head><title>Private Cache</title></head><body><p>Account balance $500</p></body></html>"
        elif u.path == "/authed_gate":
            if "session=ok" not in (self.headers.get("Cookie") or ""):
                status = 401
                body = "<!doctype html><html><body>Unauthorized</body></html>"
            else:
                body = "<!doctype html><html><head><title>Secret Area</title></head><body><p>Authenticated view</p></body></html>"
        elif u.path == "/big_page":
            body = "<!doctype html><html><head><title>Big Page</title></head><body>" + ("A" * 200000) + "</body></html>"
        elif u.path == "/many_links":
            links = "\n".join(f'<a href="/docs/extra{i}">Extra {i}</a>' for i in range(1, 16))
            links += '\n<a href="/big_page">Big Page</a>'
            body = f"<!doctype html><html><head><title>Many Links</title></head><body>{links}</body></html>"
        elif u.path == "/js_lab":
            body = """<!doctype html><html><head><title>JS Lab</title></head><body>
                <h1 id="hdr">Interactive Lab</h1>
                <input id="sec" aria-label="API Key" type="password" value="SuperSecretToken99" />
                <div id="out">INITIAL</div>
                <button id="btn" onclick="document.getElementById('out').textContent='BTN_CLICKED'">Click Me</button>
            </body></html>"""
        else:
            status = 404
            body = "<html><body>Not Found</body></html>"

        raw = body.encode("utf-8")
        self.send_response(status)
        for hk, hv in headers.items():
            self.send_header(hk, hv)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class _Phase3Server:
    def __enter__(self):
        _Phase3Handler.hits = []
        _Phase3Handler.server_delay_s = 0.0

        class _TCP(socketserver.ThreadingMixIn, http.server.HTTPServer):
            allow_reuse_address = True

        self._srv = _TCP(("127.0.0.1", 0), _Phase3Handler)
        self._th = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._th.start()
        host, port = self._srv.server_address
        self.base_url = f"http://{host}:{port}"
        return self

    def __exit__(self, *_a):
        self._srv.shutdown()
        self._srv.server_close()
        self._th.join(timeout=2)


def test_phase3_manifest_byte_identical_and_no_mid_session_tool_drift(monkeypatch):
    """Default 17-tool and verbs 22-tool manifests MUST remain byte-identical to Phase 2; JS tiers opt-in at startup only."""
    for flag in ("CUL_ENABLE_VERBS", "CUL_ENABLE_REPLAY", "CUL_ENABLE_CRAWLER", "CUL_ENABLE_JS_QUERY", "CUL_ENABLE_RUN_JS"):
        monkeypatch.delenv(flag, raising=False)

    srv_def, mgr_def = mcp_server.build_server()
    try:
        assert len(srv_def._tool_manager.list_tools()) == 17
        assert mcp_server.get_tool_schema_sha256(srv_def) == PHASE2_DEFAULT_SCHEMA_SHA256

        # Mid-session env flips MUST NOT add/remove/rename tools on already-built server
        monkeypatch.setenv("CUL_ENABLE_JS_QUERY", "1")
        monkeypatch.setenv("CUL_ENABLE_RUN_JS", "1")
        assert mcp_server.get_tool_schema_sha256(srv_def) == PHASE2_DEFAULT_SCHEMA_SHA256
    finally:
        asyncio.run(mgr_def.close_all())

    monkeypatch.delenv("CUL_ENABLE_JS_QUERY", raising=False)
    monkeypatch.delenv("CUL_ENABLE_RUN_JS", raising=False)
    monkeypatch.setenv("CUL_ENABLE_VERBS", "1")
    srv_verbs, mgr_verbs = mcp_server.build_server()
    try:
        tools_v = {t.name for t in srv_verbs._tool_manager.list_tools()}
        assert len(tools_v) == 22
        assert len(tools_v - {"list_desktop_windows", "open_desktop"}) == 20
        assert mcp_server.get_tool_schema_sha256(srv_verbs) == PHASE2_VERBS_SCHEMA_SHA256
    finally:
        asyncio.run(mgr_verbs.close_all())


def test_phase3_crawler_safety_invariants_allowlist_mutations_auth_and_audit(monkeypatch, tmp_path):
    """Part A (1-5,7): Read-only GET only, blocks mutations/cross-origin/allowlist/auth/cookies, enforces SafetyPolicy + audit."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    monkeypatch.setenv("CUL_ENABLE_CRAWLER", "1")
    audit_log = tmp_path / "crawler_audit.jsonl"
    monkeypatch.setenv("CUL_AUDIT_LOG_PATH", str(audit_log))

    from computer_use_lite import passive_crawler

    assert passive_crawler.is_crawler_enabled() is True

    async def scenario():
        with _Phase3Server() as srv:
            mgr = SessionManager(enable_crawler=True)
            try:
                opened = await mgr.open_browser(url=f"{srv.base_url}/hub", headless=True, auto_discover=True)
                start_url = opened["url"]
                # Run explicit bounded passive crawl with allowlist restricted to /docs/
                crawler = passive_crawler.PassiveCrawler(
                    passive_crawler.CrawlerConfig(
                        max_depth=1,
                        max_requests_per_page=10,
                        max_requests_per_task=10,
                        min_interval_ms=0,
                        allowlist=(f"{srv.base_url}/docs/", "/spa_only", "/set_cookie_page", "/private_cache"),
                    )
                )
                candidates = [
                    f"{srv.base_url}/docs/guide",
                    f"{srv.base_url}/docs/faq",
                    f"{srv.base_url}/logout",
                    f"{srv.base_url}/delete/42",
                    f"{srv.base_url}/unsubscribe",
                    f"{srv.base_url}/checkout",
                    f"{srv.base_url}/payment",
                    f"{srv.base_url}/cart/add?id=1",
                    f"{srv.base_url}/docs/item?do=delete",
                    f"{srv.base_url}/docs/item?action=mutate",
                    f"{srv.base_url}/dashboard",
                    f"{srv.base_url}/spa_only",
                    f"{srv.base_url}/set_cookie_page",
                    f"{srv.base_url}/private_cache",
                    f"{srv.base_url}/not_allowlisted",
                    "https://evil.example/collect",
                ]
                res = crawler.prefetch_candidates(
                    base_url=start_url,
                    candidates=candidates,
                    audit_fn=lambda ev: state.append_audit_event(audit_log, ev),
                    revision=opened["discovery"]["stats"]["revision"],
                )
                crawler.close()
                fetched_paths = {h["path"] for h in _Phase3Handler.hits}
                for forbidden in ("/logout", "/delete/42", "/unsubscribe", "/checkout", "/payment", "/cart/add", "/docs/item", "/dashboard", "/not_allowlisted"):
                    assert forbidden not in fetched_paths, f"Forbidden URL reached server: {forbidden}"
                assert all(h["cookie"] is None and h["auth"] is None for h in _Phase3Handler.hits)

                cached_urls = set(res["prefetched"].keys())
                assert f"{srv.base_url}/docs/guide" in cached_urls
                assert f"{srv.base_url}/docs/faq" in cached_urls
                # JS-only SPA and authenticated/cookie/private pages must NOT enter usable cache
                assert f"{srv.base_url}/spa_only" not in cached_urls
                assert f"{srv.base_url}/set_cookie_page" not in cached_urls
                assert f"{srv.base_url}/private_cache" not in cached_urls
                assert all("evil.example" not in u for u in cached_urls)

                # Crawler output NEVER navigates the browser page itself
                tabs = (await mgr.navigate(action="list_tabs"))["tabs"]
                assert tabs[0]["url"].endswith("/hub")
            finally:
                await mgr.close_all()

    asyncio.run(scenario())
    events = [json.loads(ln) for ln in audit_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    prefetch_events = [e for e in events if e.get("action") == "passive_prefetch"]
    assert len(prefetch_events) >= 10
    assert any(e.get("outcome") == "prefetched" and e.get("policy_tier") == "read" for e in prefetch_events)
    assert any(e.get("outcome") == "skipped_js_render" for e in prefetch_events)
    assert any(e.get("outcome") == "skipped_authenticated" for e in prefetch_events)
    assert any(e.get("policy_decision") == "block" for e in prefetch_events)
    assert state.verify_audit_chain(audit_log, strict=True)["valid"] is True


def test_phase3_crawler_bounds_rate_limit_and_observation_integration(monkeypatch, tmp_path):
    """Part A (4,6,8): Enforce max_depth, max_requests, rate limit, byte cap, and non-navigating observation hints + hit rate."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    monkeypatch.setenv("CUL_ENABLE_CRAWLER", "1")
    monkeypatch.setenv("CUL_CRAWLER_MAX_PER_PAGE", "2")
    monkeypatch.setenv("CUL_CRAWLER_MAX_PER_TASK", "3")
    monkeypatch.setenv("CUL_CRAWLER_RATE_MS", "40")
    audit_log = tmp_path / "bounds_audit.jsonl"
    monkeypatch.setenv("CUL_AUDIT_LOG_PATH", str(audit_log))

    from computer_use_lite import passive_crawler

    with _Phase3Server() as srv:
        # 1. Direct bounds: per-page, per-task, rate limit, total bytes
        crawler = passive_crawler.PassiveCrawler(
            passive_crawler.CrawlerConfig(
                max_depth=1,
                max_requests_per_page=3,
                max_requests_per_task=4,
                min_interval_ms=35,
                concurrency=2,
                max_bytes_per_page=8192,
                max_total_bytes=12000,
            )
        )
        crawler2 = passive_crawler.PassiveCrawler(
            passive_crawler.CrawlerConfig(
                max_requests_per_page=2,
                max_requests_per_task=2,
                min_interval_ms=0,
                max_bytes_per_page=4096,
                max_total_bytes=4096,
            )
        )
        try:
            t0 = time.perf_counter()
            batch_res = crawler.prefetch_candidates(
                base_url=f"{srv.base_url}/many_links",
                candidates=[f"{srv.base_url}/docs/extra{i}" for i in range(1, 10)],
                audit_fn=lambda ev: state.append_audit_event(audit_log, ev),
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000
            assert len(batch_res["prefetched"]) <= 3
            assert elapsed_ms >= 60.0  # rate limiter enforced between requests

            # Byte cap check against /big_page
            b2 = crawler2.prefetch_candidates(
                base_url=f"{srv.base_url}/many_links",
                candidates=[f"{srv.base_url}/big_page", f"{srv.base_url}/docs/extra1"],
            )
            assert crawler2.total_bytes_fetched <= 4096
            assert len(b2["prefetched"]) <= 1
        finally:
            crawler.close()
            crawler2.close()

        # 2. Runtime integration via SessionManager: observation receives likely_next_pages + tracks hit rate; NEVER auto-navigates
        _Phase3Handler.hits.clear()

        async def runtime_flow():
            mgr = SessionManager()
            try:
                o1 = await mgr.open_browser(url=f"{srv.base_url}/docs/guide", headless=True, auto_discover=True)
                # Poll briefly for background crawl worker to populate hint cache without stalling open_browser
                deadline = time.perf_counter() + 2.0
                hints = []
                while time.perf_counter() < deadline:
                    obs = await mgr.navigate(action="observe")
                    pf = (obs["discovery"]["stats"].get("prefetch") or {})
                    hints = pf.get("likely_next_pages") or []
                    if hints:
                        break
                    await asyncio.sleep(0.05)
                assert hints, f"Expected observation prefetch likely_next_pages hints: {obs['discovery']['stats']}"
                # Browser stayed on /docs/guide until explicit navigate()
                assert (await mgr.navigate(action="list_tabs"))["tabs"][0]["url"].endswith("/docs/guide")
                nav = await mgr.navigate(action="goto", url=f"{srv.base_url}/docs/deep1")
                pf2 = nav["discovery"]["stats"].get("prefetch") or {}
                assert pf2["cache_hits"] >= 1
                assert pf2["hit_rate"] > 0.0
            finally:
                await mgr.close_all()

        asyncio.run(runtime_flow())


def test_phase3_js_query_tier1_static_and_runtime_guards_audit(monkeypatch, tmp_path):
    """Part B (1): CUL_ENABLE_JS_QUERY enforces static check + runtime backstop + SafetyPolicy + hash-chained audit."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    monkeypatch.delenv("CUL_ENABLE_JS_QUERY", raising=False)
    monkeypatch.delenv("CUL_ENABLE_RUN_JS", raising=False)
    audit_log = tmp_path / "js_query_audit.jsonl"
    monkeypatch.setenv("CUL_AUDIT_LOG_PATH", str(audit_log))

    # Default OFF refuses both MCP registration and direct SessionManager invocation
    mgr_off = SessionManager()
    srv_default, mgr_srv_default = mcp_server.build_server()
    try:
        tools_default = {t.name for t in srv_default._tool_manager.list_tools()}
        assert "js_query" not in tools_default and "run_js" not in tools_default
    finally:
        asyncio.run(mgr_srv_default.close_all())
    monkeypatch.setenv("CUL_ENABLE_JS_QUERY", "1")
    with pytest.raises(PermissionError, match="CUL_ENABLE_JS_QUERY"):
        asyncio.run(mgr_off.js_query(code="() => document.title"))
    asyncio.run(mgr_off.close_all())

    srv_q, mgr_q = mcp_server.build_server()
    tools_q = {t.name for t in srv_q._tool_manager.list_tools()}
    assert "js_query" in tools_q and "run_js" not in tools_q

    async def scenario():
        with _Phase3Server() as srv:
            try:
                opened = await srv_q.call_tool("open_browser", {"url": f"{srv.base_url}/js_lab", "headless": True})
                assert not opened.isError

                # Valid read-only DOM query succeeds cleanly without bumping UI elements
                ok_res = await srv_q.call_tool(
                    "js_query",
                    {"code": "() => ({ title: document.title, hdr: document.getElementById('hdr').textContent })", "intent": "read title and header"},
                )
                assert not ok_res.isError
                payload = json.loads(ok_res.content[0].text)
                assert payload["ok"] is True
                assert payload["result"]["title"] == "JS Lab"
                assert payload["result"]["hdr"] == "Interactive Lab"

                # Static guard blocks assignments, fetch, XHR, dispatchEvent, click/submit, DOM mutation, eval, navigation
                bad_snippets = [
                    "() => { document.getElementById('out').textContent = 'HACK'; }",
                    "() => fetch('/hub')",
                    "() => new XMLHttpRequest().open('GET', '/hub')",
                    "() => document.getElementById('btn').dispatchEvent(new MouseEvent('click'))",
                    "() => document.getElementById('btn').click()",
                    "() => { document.body.innerHTML = ''; }",
                    "() => { location.assign('/hub'); }",
                    "() => window['fetch']('/hub')",
                    "() => eval('1+1')",
                ]
                for bad in bad_snippets:
                    r_bad = await srv_q.call_tool("js_query", {"code": bad, "intent": "test reject"})
                    assert r_bad.isError, f"Expected static rejection for: {bad}"
                    err = json.loads(r_bad.content[0].text)
                    assert err["error_type"] == "PermissionDenied"

                # Runtime guard backstop: even bypassing static rejection cleanly aborts DOM/property mutations at runtime!
                from computer_use_lite import js_runner
                worker = mgr_q._resolve_worker(None, tool_name="test_backstop")
                def _hit_backstop(sess, _api):
                    return js_runner.execute_guarded_js_query(
                        sess,
                        "() => { const d = document; Object.defineProperty(d, 'x_test_tmp', { value: 1 }); const el = d.getElementById('out'); el.appendChild(d.createTextNode('X')); return 'mutated'; }",
                    )
                with pytest.raises(PermissionError, match="runtime guard|DOM|blocked"):
                    await worker.call(_hit_backstop, timeout=10.0)
                # Verify DOM stayed untouched on live page
                check_clean = await srv_q.call_tool("js_query", {"code": "() => document.getElementById('out').textContent"})
                assert json.loads(check_clean.content[0].text)["result"] == "INITIAL"
            finally:
                await mgr_q.close_all()

    asyncio.run(scenario())
    events = [json.loads(ln) for ln in audit_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    js_events = [e for e in events if e.get("action") in ("js_query", "js_query_blocked")]
    assert any(e.get("outcome") == "ok" and e.get("operation_id") and len(e.get("code_sha256", "")) == 64 for e in js_events)
    assert all("Interactive Lab" not in json.dumps(e) for e in js_events)
    assert state.verify_audit_chain(audit_log, strict=True)["valid"] is True


def test_phase3_run_js_tier2_confirm_gate_redaction_and_audit(monkeypatch, tmp_path):
    """Part B (2,4): CUL_ENABLE_RUN_JS confirm-gates unprovable snippets and redacts secrets/values in audit."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")
    monkeypatch.delenv("CUL_ENABLE_JS_QUERY", raising=False)
    monkeypatch.setenv("CUL_ENABLE_RUN_JS", "1")
    audit_log = tmp_path / "run_js_audit.jsonl"
    monkeypatch.setenv("CUL_AUDIT_LOG_PATH", str(audit_log))

    srv, mgr = mcp_server.build_server()
    assert "run_js" in {t.name for t in srv._tool_manager.list_tools()}

    async def scenario():
        with _Phase3Server() as http_srv:
            try:
                opened = await srv.call_tool("open_browser", {"url": f"{http_srv.base_url}/js_lab", "headless": True})
                assert not opened.isError

                # 1. Provably read-only snippet under run_js runs cleanly without needing confirm=True
                r_ro = await srv.call_tool(
                    "run_js",
                    {"code": "() => document.getElementById('hdr').textContent", "intent": "read heading"},
                )
                assert not r_ro.isError
                assert json.loads(r_ro.content[0].text)["result"] == "Interactive Lab"

                # 2. Mutating / unprovable snippet WITHOUT confirm=True MUST trigger confirm gate
                mut_code = "() => { document.getElementById('out').textContent = 'TOP_SECRET_MARKER_777'; return document.getElementById('sec').value; }"
                blocked = await srv.call_tool(
                    "run_js",
                    {"code": mut_code, "intent": "mutate output element"},
                )
                assert blocked.isError
                b_json = json.loads(blocked.content[0].text)
                assert b_json["error_type"] == "PermissionDenied"
                assert b_json["confirmation_required"] is True

                # 3. Same snippet WITH explicit confirm=True executes safely, redacts secret input value on password field
                allowed = await srv.call_tool(
                    "run_js",
                    {"code": mut_code, "confirm": True, "intent": "confirmed output update"},
                )
                assert not allowed.isError
                a_json = json.loads(allowed.content[0].text)
                assert a_json["ok"] is True
                assert "SuperSecretToken99" not in json.dumps(a_json)
            finally:
                await mgr.close_all()

    asyncio.run(scenario())
    audit_raw = audit_log.read_text(encoding="utf-8")
    assert "TOP_SECRET_MARKER_777" not in audit_raw
    assert "SuperSecretToken99" not in audit_raw
    events = [json.loads(ln) for ln in audit_raw.splitlines() if ln.strip()]
    run_events = [e for e in events if str(e.get("action", "")).startswith("run_js")]
    assert any(e.get("outcome") == "confirmation_required" for e in run_events)
    assert any(
        e.get("outcome") == "ok"
        and e.get("session_id")
        and e.get("operation_id")
        and len(e.get("code_sha256", "")) == 64
        and e.get("classification") == "unprovable_or_mutating"
        for e in run_events
    )
    assert state.verify_audit_chain(audit_log, strict=True)["valid"] is True


def test_phase3_lazy_win32_import_clean():
    """passive_crawler.py and js_runner.py must never import desktop_uia eagerly."""
    code = (
        "import sys; "
        "import computer_use_lite.passive_crawler, computer_use_lite.js_runner; "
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
