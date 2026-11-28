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
# AI Modification Note: New TDD regression suite added for Part A first-observation
# and reconnect blind-image delivery vs repeat identical-observation suppression.
"""Regression tests separating runtime image cache from delivered-to-agent state."""
from __future__ import annotations

import asyncio
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import os
from pathlib import Path
import sys
import threading

import anyio
from mcp.server.lowlevel.server import request_ctx
from mcp.shared.memory import create_connected_server_and_client_session
from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from computer_use_lite import mcp_server  # noqa: E402
from computer_use_lite.session_manager import SessionManager  # noqa: E402

_CANVAS1_HTML = """<!doctype html><html><body style="margin:0;padding:12px">
  <canvas id="c" width="900" height="520" style="display:block;border:1px solid #333"></canvas>
  <button id="redraw" onclick="
    const g = document.getElementById('c').getContext('2d');
    g.fillStyle = '#073b4c';
    g.fillRect(0, 0, 900, 520);
    g.fillStyle = '#ef476f';
    g.fillRect(260, 140, 360, 220);
  ">RedrawCanvas</button>
  <script>
    const g = document.getElementById('c').getContext('2d');
    g.fillStyle = '#1b4965';
    g.fillRect(0, 0, 900, 520);
    g.fillStyle = '#ffd166';
    g.fillRect(100, 100, 200, 120);
  </script>
</body></html>"""

_CANVAS2_HTML = """<!doctype html><html><body style="margin:0;padding:12px">
  <canvas id="c2" width="900" height="520" style="display:block;border:1px solid #333"></canvas>
  <script>
    const g = document.getElementById('c2').getContext('2d');
    g.fillStyle = '#264653';
    g.fillRect(0, 0, 900, 520);
    g.fillStyle = '#2a9d8f';
    g.fillRect(80, 60, 420, 260);
  </script>
</body></html>"""


class _CanvasHttpServer:
    """Thread-backed HTTP fixture serving distinct blind canvas pages."""

    def __init__(self):
        routes = {
            "/canvas1": _CANVAS1_HTML.encode("utf-8"),
            "/canvas2": _CANVAS2_HTML.encode("utf-8"),
        }

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = routes.get(self.path.split("?", 1)[0])
                if body is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                return

        self._srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self):
        self._thread.start()
        self.base_url = f"http://127.0.0.1:{self._srv.server_address[1]}"
        return self

    def __exit__(self, *exc):
        self._srv.shutdown()
        self._srv.server_close()
        self._thread.join(timeout=2.0)


def _find_eid(text: str, needle: str) -> str:
    for line in text.splitlines():
        if line.startswith("e") and needle in line:
            return line.split("|", 1)[0].strip()
    raise AssertionError(f"Could not find {needle!r} in:\n{text}")


def _extract_texts_and_images(call_result) -> tuple[str, list[bytes]]:
    assert not call_result.isError, f"Unexpected tool error: {call_result.content}"
    texts = [c.text for c in call_result.content if c.type == "text"]
    images = [base64.b64decode(c.data) for c in call_result.content if c.type == "image"]
    return "\n".join(texts), images


def test_first_obs_after_pre_open_repeat_change_and_new_session_mcp(monkeypatch):
    """Verify over real MCP: pre-open first obs sends PNG, repeat suppresses, change sends, new session sends."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")

    async def scenario():
        with _CanvasHttpServer() as srv:
            mgr = SessionManager()
            try:
                # Simulate runner / daemon pre-opening session before MCP client connects.
                pre = await mgr.open_browser(
                    url=f"{srv.base_url}/canvas1",
                    headless=True,
                    auto_discover=True,
                )
                s1 = pre["session_id"]
                assert pre["discovery"]["blind_images"], "Pre-open should discover canvas image"

                srv_mcp, _ = mcp_server.build_server(mgr)
                async with create_connected_server_and_client_session(srv_mcp._mcp_server) as client:
                    # 1. First agent observation after pre-open MUST deliver blind PNG.
                    obs1 = await client.call_tool(
                        "navigate", {"session_id": s1, "action": "observe"}
                    )
                    txt1, imgs1 = _extract_texts_and_images(obs1)
                    assert len(imgs1) >= 1, (
                        f"Expected first agent obs after pre-open to deliver ImageContent, got none.\n{txt1}"
                    )
                    assert "IMAGES_UNCHANGED:true" not in txt1
                    im = Image.open(io.BytesIO(imgs1[0]))
                    assert im.width >= 300 and im.height >= 200

                    # 2. Repeat identical observation on same connected client MUST suppress image.
                    obs2 = await client.call_tool(
                        "navigate", {"session_id": s1, "action": "observe"}
                    )
                    txt2, imgs2 = _extract_texts_and_images(obs2)
                    assert imgs2 == [], f"Expected repeat identical obs to suppress image, got {len(imgs2)}"
                    assert "IMAGES_UNCHANGED:true" in txt2

                    # 3. Mutate canvas pixels without auto_discover, then observe -> MUST send new PNG.
                    redraw_id = _find_eid(txt1, "RedrawCanvas")
                    clk = await client.call_tool(
                        "act",
                        {
                            "session_id": s1,
                            "element_id": redraw_id,
                            "action": "click",
                            "auto_discover": False,
                        },
                    )
                    assert not clk.isError

                    obs3 = await client.call_tool(
                        "navigate", {"session_id": s1, "action": "observe"}
                    )
                    txt3, imgs3 = _extract_texts_and_images(obs3)
                    assert len(imgs3) >= 1, f"Expected obs after visual change to deliver image.\n{txt3}"
                    assert "IMAGES_UNCHANGED:true" not in txt3
                    assert imgs3[0] != imgs1[0]

                    # Repeat identical post-change obs -> suppressed again.
                    obs4 = await client.call_tool(
                        "navigate", {"session_id": s1, "action": "observe"}
                    )
                    txt4, imgs4 = _extract_texts_and_images(obs4)
                    assert imgs4 == []
                    assert "IMAGES_UNCHANGED:true" in txt4

                    # 4. Opening a brand-new session s2 must deliver s2's image without breaking s1.
                    pre2 = await mgr.open_browser(
                        url=f"{srv.base_url}/canvas2",
                        headless=True,
                        auto_discover=True,
                    )
                    s2 = pre2["session_id"]
                    obs_s2 = await client.call_tool(
                        "navigate", {"session_id": s2, "action": "observe"}
                    )
                    txt_s2, imgs_s2 = _extract_texts_and_images(obs_s2)
                    assert len(imgs_s2) >= 1, f"Expected new session s2 obs to deliver image.\n{txt_s2}"
                    assert "IMAGES_UNCHANGED:true" not in txt_s2

                    # s1 remains unchanged on disk/screen -> still suppressed on repeat obs.
                    obs_s1_again = await client.call_tool(
                        "navigate", {"session_id": s1, "action": "observe"}
                    )
                    txt_s1_again, imgs_s1_again = _extract_texts_and_images(obs_s1_again)
                    assert imgs_s1_again == []
                    assert "IMAGES_UNCHANGED:true" in txt_s1_again
            finally:
                await mgr.close_all()

    anyio.run(scenario)


def test_reconnect_delivers_first_obs_image_on_rebuilt_server_and_new_client_session(monkeypatch):
    """Verify agent reconnect (both new ServerSession token and rebuilt build_server) sends PNG again."""
    monkeypatch.setenv("CUL_MCP_ALLOW_PRIVATE_URLS", "1")

    async def scenario():
        with _CanvasHttpServer() as srv:
            mgr = SessionManager()
            try:
                srv1, _ = mcp_server.build_server(mgr)
                # Direct MCP open_browser(auto_discover=False) then first observe delivers PNG.
                opened = await srv1.call_tool(
                    "open_browser",
                    {"url": f"{srv.base_url}/canvas1", "headless": True, "auto_discover": False},
                )
                assert not opened.isError
                s1 = opened.content[0].text
                # Extract session_id from JSON returned by open_browser(auto_discover=False).
                import json

                sid = json.loads(s1)["session_id"]

                # Simulate ClientSession token #1 on srv1.
                class _DummyCtx:
                    def __init__(self, session):
                        self.session = session

                tok1 = object()
                tok2 = object()
                token = request_ctx.set(_DummyCtx(tok1))
                try:
                    c1_obs1 = await srv1.call_tool("navigate", {"session_id": sid, "action": "observe"})
                    txt_a, imgs_a = _extract_texts_and_images(c1_obs1)
                    assert len(imgs_a) >= 1, f"First obs on client 1 must send PNG.\n{txt_a}"

                    c1_obs2 = await srv1.call_tool("navigate", {"session_id": sid, "action": "observe"})
                    txt_b, imgs_b = _extract_texts_and_images(c1_obs2)
                    assert imgs_b == [] and "IMAGES_UNCHANGED:true" in txt_b
                finally:
                    request_ctx.reset(token)

                # Reconnect case A: new MCP ClientSession token (#2) on same FastMCP server/manager.
                token2 = request_ctx.set(_DummyCtx(tok2))
                try:
                    c2_obs1 = await srv1.call_tool("navigate", {"session_id": sid, "action": "observe"})
                    txt_c, imgs_c = _extract_texts_and_images(c2_obs1)
                    assert len(imgs_c) >= 1, (
                        f"Reconnected ClientSession #2 must receive blind PNG on first obs.\n{txt_c}"
                    )
                    assert "IMAGES_UNCHANGED:true" not in txt_c

                    c2_obs2 = await srv1.call_tool("navigate", {"session_id": sid, "action": "observe"})
                    txt_d, imgs_d = _extract_texts_and_images(c2_obs2)
                    assert imgs_d == [] and "IMAGES_UNCHANGED:true" in txt_d
                finally:
                    request_ctx.reset(token2)

                # Reconnect case B: new build_server(mgr) wired to a fresh wire ClientSession.
                srv2, _ = mcp_server.build_server(mgr)
                async with create_connected_server_and_client_session(srv2._mcp_server) as client2:
                    rec_obs = await client2.call_tool("navigate", {"session_id": sid, "action": "observe"})
                    txt_r, imgs_r = _extract_texts_and_images(rec_obs)
                    assert len(imgs_r) >= 1, (
                        f"Rebuilt MCP server connection must receive blind PNG on first obs.\n{txt_r}"
                    )
                    assert "IMAGES_UNCHANGED:true" not in txt_r
            finally:
                await mgr.close_all()

    anyio.run(scenario)


def test_discover_inside_worker_tracks_runtime_cache_separately_from_agent_delivery(tmp_path):
    """Internal runtime discovery with deliver_to_agent=False or include_blind_images=False must not suppress first agent obs."""
    img_path = tmp_path / "blind_0.png"
    img = Image.new("RGB", (64, 64), (20, 120, 220))
    img.save(img_path, format="PNG")

    mgr = SessionManager()

    class _FakeWorker:
        def __init__(self, sid: str):
            self.session_id = sid
            self.last_image_hashes = None

    class _FakeApi:
        def __init__(self):
            self.regions = [{"kind": "canvas", "box": [10, 20, 74, 84], "reason": "canvas", "crop": str(img_path)}]
            self.last_stats = {}

        def discover_interactables(self, **_kwargs):
            self.last_stats = {"elements": 1}
            return "REV:1\nblind0|canvas|canvas|10,20,74,84"

    worker = _FakeWorker("s1")
    api = _FakeApi()

    # Pre-open / internal probe where caller does not deliver images to an agent.
    r_pre = mgr._discover_inside_worker(api, worker=worker, deliver_to_agent=False)
    assert len(r_pre["blind_images"]) == 1
    assert worker.last_image_hashes is not None, "Runtime cache should record image hashes"

    # Non-image discovery also must not poison agent delivery tracking.
    r_no_img = mgr._discover_inside_worker(api, worker=worker, include_blind_images=False)
    assert r_no_img["blind_images"] == []

    # First agent-delivered call STILL sends blind_images because agent never received them!
    r_agent_1 = mgr._discover_inside_worker(api, worker=worker)
    assert len(r_agent_1["blind_images"]) == 1, "First agent-delivered discovery must still send image"
    assert r_agent_1["stats"].get("images_unchanged") is not True

    # Repeat identical agent-delivered call suppresses image.
    r_agent_2 = mgr._discover_inside_worker(api, worker=worker)
    assert r_agent_2["blind_images"] == []
    assert r_agent_2["stats"].get("images_unchanged") is True

    # New agent epoch / reconnect resets agent delivery while leaving runtime cache intact.
    mgr.reset_agent_delivery()
    assert worker.last_image_hashes is not None
    r_reconnect = mgr._discover_inside_worker(api, worker=worker)
    assert len(r_reconnect["blind_images"]) == 1
    assert r_reconnect["stats"].get("images_unchanged") is not True

    # Pixel change on runtime delivers updated PNG even after prior delivery.
    img2 = Image.new("RGB", (64, 64), (240, 60, 30))
    img2.save(img_path, format="PNG")
    r_changed = mgr._discover_inside_worker(api, worker=worker)
    assert len(r_changed["blind_images"]) == 1
    assert r_changed["blind_images"][0]["png_bytes"] != r_agent_1["blind_images"][0]["png_bytes"]
