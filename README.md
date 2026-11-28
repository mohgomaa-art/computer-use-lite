<p align="center">
  <img src="docs/assets/brand/logo.svg" alt="Computer Use Lite official logo" width="84" height="84" />
</p>

<h1 align="center">Computer Use Lite (CUL)</h1>

<p align="center">
  <strong>Semantic-first browser (CDP) and Windows desktop (UIA) interaction engine for AI agents — with targeted visual fallback only where structure is unavailable.</strong>
</p>

<p align="center">
  <strong>Version:</strong> <code>0.2.0a0</code> (Security, Reliability, Portability &amp; Cursor Hardening Edition; Historical Baseline: <a href="https://github.com/mohgomaa-art/computer-use-lite/releases/tag/v0.1.0a0"><code>v0.1.0a0</code> @ <code>0d19a9e</code></a>) ·
  <strong>License:</strong> <a href="LICENSE">Apache-2.0</a> ·
  <strong>Author:</strong> Mohamed Gomaa (<a href="https://github.com/mohgomaa-art/"><code>@mohgomaa-art</code></a>)
</p>

> [!NOTE]
> **Experimental Research Preview (`v0.2.0a0` + Architecture Hardening Waves 0–4):** Remediates `P0`–`P3`, Windows Desktop UIA, Linux portability, Cursor Overlay, and Wave 0–4 hardening findings against [`v0.1.0a0`](https://github.com/mohgomaa-art/computer-use-lite/releases/tag/v0.1.0a0) (`0d19a9e`), with a frozen **`180`-run live-LLM browser benchmark (`2026-11-28-hardened`)**, **`6/6` author-written empirical security self-checks** ([`benchmarks/empirical_validation.py`](benchmarks/empirical_validation.py)), **`32/32`** Track A checks, and **`18/18`** scripted Track B2 checks. **Honest tradeoffs first:** default hardened CUL (`1f3976f` `armC`) still consumes **`+47.80%`** more tokens (`+30.47%` wall time, `+1` step, `+1` API turn) than `@playwright/mcp@0.0.86` while cutting tokens **`-32.72%`** with `act_batch` guidance (`armE` vs same-session old `fdc92d9` `armB`) and eliminating **`46 -> 0`** bogus DOM PNGs. **Desktop live-LLM evaluation (`@oai/sky`) stays uncompleted (`NOT_RUN`), `exebox` OS hooks remain `NOT VERIFIED`, and Chromium socket-level DNS TOCTOU remains open ([SECURITY.md](SECURITY.md)).**

---

## 1. Overview & Status

**Computer Use Lite (`computer-use-lite`)** reduces repetitive per-step screenshot capture on structured UIs by discovering interactive elements directly from Chromium DevTools Protocol (`DOMSnapshot.captureSnapshot` + `Accessibility.getFullAXTree`) and scoped Windows UI Automation (`CUIAutomation8` COM MTA), binding actions to short `eN` identifiers validated against monotonic `REV:N` revisions and bounds stability checks before dispatching input, and invoking cropped PNG screenshots (`blindN`) only for unmapped `<canvas>` or sparse-UIA (`low_uia`) surfaces.

- **Latest Frozen Live Browser Benchmark (`180` Runs):** [benchmarks/results/2026-11-28-hardened/REPORT.md](benchmarks/results/2026-11-28-hardened/REPORT.md) · [analysis_summary.json](benchmarks/results/2026-11-28-hardened/analysis_summary.json) · [PROTOCOL.md](benchmarks/results/2026-11-28-hardened/PROTOCOL.md) · [REPRODUCE.md](benchmarks/results/2026-11-28-hardened/REPRODUCE.md)
- **Historical Post-Fix Dataset (`FIG-06`–`FIG-11`):** [research_archive/benchmark_publication/benchmark_data.json](research_archive/benchmark_publication/benchmark_data.json)
- **Visual Source Code (TSX/React):** [research_visuals/benchmark_report/](research_visuals/benchmark_report/) (isolated from Python dependencies)
- **Publication Documentation:** [docs/BENCHMARK_COMPARISON.md](docs/BENCHMARK_COMPARISON.md) · [docs/BENCHMARK_METHODOLOGY.md](docs/BENCHMARK_METHODOLOGY.md) · [docs/SECURITY_AND_LIMITATIONS.md](docs/SECURITY_AND_LIMITATIONS.md) · [docs/INDEX.md](docs/INDEX.md)

### Desktop GUI Demo — Building in Blender 5.2 (Real Clicks & Keystrokes, No `bpy`)

<p align="center">
  <a href="docs/assets/media/cul-blender-demo-720p.mp4">
    <img src="docs/assets/media/cul-blender-demo-poster.png" alt="Watch Computer Use Lite driving Blender 5.2 via Windows GUI (720p MP4, 1.5 MB)" width="840" />
  </a>
  <br />
  <sub>
    <a href="docs/assets/media/cul-blender-demo-720p.mp4"><strong>Watch / Download 720p MP4 (1.5 MB, 82s)</strong></a> ·
    Windows Desktop GUI automation (compressed from ~10 min of agent clicks and keystrokes; zero <code>bpy</code> scripting or macros; recorded separately from the browser MCP benchmark)
  </sub>
</p>

---

## 2. Architecture Overview (`FIG-08`)

![FIG-08 CUL Architecture](docs/assets/benchmarks/fig-08-architecture.svg)

*Source TSX: [`Fig08Architecture.tsx`](research_visuals/benchmark_report/src/figures/Fig08Architecture.tsx) · Deep Dive: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)*

---

## 3. Hardened Browser Benchmark Comparison (`180` Runs, `FIG-01` – `FIG-04`)

Evaluated across **`180` randomized scored runs** (`12` local HTML fixtures `b01`–`b12` × `5` arms × `3` repetitions = **`36` runs per arm**; **`0` crashes, `0` retries**, plus `10/10` clean pilot runs prior) under frozen [`PROTOCOL.md`](benchmarks/results/2026-11-28-hardened/PROTOCOL.md) (`sha256: 1b8fe35ad3605b1efbe6fb25095555618581763f0faa166b33ac661862de37f9`, schedule `seed = 2040777688`), driving `codex-cli 0.166.0` + `gpt-6.1-sol` (`model_reasoning_effort = "high"`) via a **third-party OpenAI-compatible Responses API relay (not official OpenAI API)**. Scored API spend totaled **`$22.95` USD** (**`$25.83` USD** cumulative since baseline against a **`$35.00` USD** cap). **This is a semantic-vs-semantic browser MCP benchmark (`b01`–`b12`), NOT Native OpenAI Computer Use (`@oai/sky`) and NOT Windows Desktop.**

### Regressions First (vs `@playwright/mcp@0.0.86`, `armA`)

- **No task-success separation:** Every arm (`armA`–`armE`) scored **`36/36` (`100.00%`, 95% Wilson CI `[90.36%, 100.00%]`)**. Unlike the historical `2026-11-26` `gpt-6-luna` benchmark (`31/36`), `gpt-6.1-sol` driving `@playwright/mcp@0.0.86` passed `b08` and `b12` using **`browser_run_code_unsafe` (`12` calls)** and `browser_take_screenshot` (`5` calls).
- **Default hardened CUL (`armC`, `1f3976f` `mode="full"`) consumes more tokens and turns than `armA`:** **`+47.80%`** higher aggregate median tokens (`192,133.5` vs `130,000.0`; paired median diff `+53,838.50`, 95% bootstrap CI `[+33,066.0, +79,523.5]` separating cleanly; `7W/29L`), **`+1.0`** median step (`3.0` vs `2.5`, `+20.00%`, CI `[+1.0, +1.5]`), **`+1.0`** median API turn (`5.0` vs `4.0`, `+25.00%`, CI `[+1.0, +2.0]`; `200` vs `159` turns), and **`+30.47%`** median wall time (`42,952.63 ms` vs `32,922.08 ms`, CI `[+2,305.98, +18,564.44]`).
- **`mode="diff"` default (`armD`) and `act_batch` guidance (`armE`) vs `armA`:** `armD` stayed higher than `armA` on tokens (`+36.83%`, CI `[+12,509.0, +69,783.0]`), steps (`+1.0`), turns (`+1.0`), and wall time (`+51.09%`), and performed slightly worse than `armC` default on steps (`3.5` vs `3.0`), turns (`5.5` vs `5.0`), and worst-case outlier (`b03_scrolled_target_armD_3` at `576,842` tokens / `11` steps / `13` turns; all `armD` vs `armC` intervals crossed zero). `armE` narrowed the token gap vs `armA` (`+20.86%` aggregate median; paired 95% CI `[-2,470.0, +39,989.0]` crossed zero) but still required `+1.0` API turn (CI `[+1.0, +1.5]`) and `+36.18%` longer median wall time (CI `[+3,386.48, +18,138.99]`).
- **Why `armC` used more turns/tokens than `armA`:** (1) mandatory `list_sessions()` (`36/36` runs) + `discover()` bootstrapping (`+36` turns); (2) **`SafetyPolicy` intercepted unconfirmed `"Place Order"` clicks on all `9/9` `1f3976f` `b01_order_form` runs (`+1` turn each, `9/9` cleanly recovered with `confirm=True`)**; (3) `armA` executed arbitrary JS via `browser_run_code_unsafe` (`12` calls); and (4) the relay exhibited a bimodal Turn-1 context regime (`<25k` warm cache: `armA` `119,473.0` vs `armC` `141,974.0` [`+18.83%`]; `>=25k` cold: `armA` `164,427.0` vs `armC` `212,266.0` [`+29.09%`]).

### Measured Improvements vs Same-Session Old Build (`armB`, `fdc92d9`)

- **`act_batch` (`armE`) and `mode="diff"` (`armD`) cut total tokens vs `armB` (`233,517.5` med):** **`armE`** reduced median tokens by **`-32.72%`** (`157,116.5`, paired diff `-66,075.50`, 95% CI `[-90,632.0, -33,605.0]` **separates from zero**, `27W/9L`); **`armD`** reduced median tokens by **`-23.83%`** (`177,873.5`, paired diff `-40,997.50`, 95% CI `[-69,431.0, -28,022.0]` **separates from zero**, `27W/9L`). Default `armC` (`192,133.5`, `-17.72%`) crossed zero (`[-71,332.0, +2,567.0]`, NOT statistically separated).
- **Bogus DOM screenshot bug eliminated (`46 -> 0`):** Same-session old `fdc92d9` (`armB`) attached **`46` spurious `1280×720` DOM PNGs** across `b01`–`b11` (`52` total images, `753,056` base64 bytes, max `+23,181` token jump), whereas `1f3976f` (`armC`–`armE`) sent **`0` images across all `b01`–`b11` DOM runs** (`3`–`5` images on `b12_opaque_canvas_click` only).
- **Empirical safety self-checks (`benchmarks/empirical_validation.py`):** **`6/6` author-written self-checks passed** on `1f3976f` (`raw/empirical_validation.json`, unit self-checks — **not** independent third-party penetration testing), plus live **`9/9`** `b01` unconfirmed `"Place Order"` safety enforcement.

| Arm | Build / Mode (`N=36`, `gpt-6.1-sol`) | Success (`95%` Wilson CI) | Median Tokens (`Min – Max`) | vs `armA` / vs `armB` Tokens | Steps (Turns) | Median Wall (`ms`) | Cost Total (`Med`) |
|---|---|---|---|---|---:|---:|---:|
| `armA` | `@playwright/mcp@0.0.86` (25 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `130,000.0` (`101,215` – `218,096`) | Baseline (`armA`) | `2.5` (`4.0`) | `32,922.08` | `$4.1783` (`$0.1148`) |
| `armB` | CUL **old** `fdc92d9` (11 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `233,517.5` (`118,431` – `384,823`) | `+79.63%` vs `A` / Base `B` | `4.0` (`6.0`) | `46,032.97` | `$5.1552` (`$0.1288`) |
| `armC` | CUL **`1f3976f`** default `full` (18 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `192,133.5` (`128,546` – `258,662`) | **`+47.80%`** CI sep / `-17.72%` non-sep | `3.0` (`5.0`) | `42,952.63` | `$4.4924` (`$0.1241`) |
| `armD` | CUL **`1f3976f`** `mode="diff"` default | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `177,873.5` (`117,828` – `576,842`) | `+36.83%` CI sep / **`-23.83%`** CI sep | `3.5` (`5.5`) | `49,742.87` | `$4.6597` (`$0.1257`) |
| `armE` | CUL **`1f3976f`** `act_batch` guidance | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `157,116.5` (`116,667` – `257,418`) | `+20.86%` non-sep / **`-32.72%`** CI sep | `3.0` (`5.0`) | `44,834.12` | `$4.4605` (`$0.1263`) |

<p align="center">
  <img src="docs/assets/benchmarks/fig-01-browser-success.svg" alt="FIG-01 Browser Task Success Rate" width="900" />
</p>

*FIG-01 Source TSX: [`Fig01BrowserSuccess.tsx`](research_visuals/benchmark_report/src/figures/Fig01BrowserSuccess.tsx) · Full Report: [benchmarks/results/2026-11-28-hardened/REPORT.md](benchmarks/results/2026-11-28-hardened/REPORT.md)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-02-wall-time.svg" alt="FIG-02 Median End-to-End Task Wall Time" width="900" />
</p>

*FIG-02 Source TSX: [`Fig02WallTime.tsx`](research_visuals/benchmark_report/src/figures/Fig02WallTime.tsx) · Raw Data: [analysis_summary.json](benchmarks/results/2026-11-28-hardened/analysis_summary.json)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-03-token-estimates.svg" alt="FIG-03 Median Total Conversation Tokens" width="900" />
</p>

*FIG-03 Source TSX: [`Fig03TokenEstimates.tsx`](research_visuals/benchmark_report/src/figures/Fig03TokenEstimates.tsx) · Paired Breakdown: [REPORT.md §5–6](benchmarks/results/2026-11-28-hardened/REPORT.md)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-04-interaction-steps.svg" alt="FIG-04 Median Agent Tool Steps and API Turns" width="900" />
</p>

*FIG-04 Source TSX: [`Fig04InteractionSteps.tsx`](research_visuals/benchmark_report/src/figures/Fig04InteractionSteps.tsx) · Reproduction: [REPRODUCE.md](benchmarks/results/2026-11-28-hardened/REPRODUCE.md)*

> [!NOTE]
> **Disclosed Confounds & Limits:** (1) Synthetic localhost HTML fixtures (`b01`–`b12`) are smaller and cleaner than real production sites; (2) shared `b11_dense_90_grid_filter` task wording exposes CUL's `filter_query` parameter name to both arms for parity with the `2026-11-26` baseline (`armA` still hit 1 `PlaywrightToolError` before passing); (3) `armA` invoked Playwright's arbitrary-JS `browser_run_code_unsafe` `12` times; (4) historical `2026-11-26` (`gpt-6-luna`) `api_turns`, `reasoning_output_tokens`, and `provider_cost_usd` are `UNMEASURABLE` (`--ephemeral`); (5) `seed = 2040777688` fixes schedule order only, not LLM sampling or relay routing.

---

## 4. Observation Images & False DOM PNG Elimination (`FIG-05`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-05-observation-size.svg" alt="FIG-05 Observation Images Sent and False DOM PNG Elimination" width="900" />
</p>

*FIG-05 Source TSX: [`Fig05ObservationSize.tsx`](research_visuals/benchmark_report/src/figures/Fig05ObservationSize.tsx) · Empirical Safety & Perf Suite: [REPORT.md §7](benchmarks/results/2026-11-28-hardened/REPORT.md#7-safety--regression-suite-benchmarksempirical_validationpy)*

> [!CAUTION]
> **Observation Images Are Not Total Conversation Cost:** Fixing `[data-cul-overlay]` filtering eliminated **`46 -> 0`** bogus `1280×720` DOM screenshots on `b01`–`b11` (`armB` `52` total images / `753,056` base64 bytes vs `0` DOM + `3`–`5` canvas images in `armC`–`armE`) and eliminated `+23,181`-token single-turn image spikes. Even with `0` bogus images, default `armC` (`1f3976f`) stayed `+47.80%` above `armA` (`FIG-03`) because mandatory `list_sessions` (`36/36`), `SafetyPolicy` confirmations (`9/9` on `b01`), and `200` vs `159` API turns replayed ~`28k–34k`-token system/tool prompts more times. Author-written `empirical_validation.py` checks (`full_vs_diff`: `435.0 -> 24.5` est. tokens; `batch_throughput`: `14.7 -> 7.58 ms`; `som_grounding`: `0.0009`) are synthetic unit benchmarks, not provider billing.

---

## 5. Cross-Platform & Automated Test Coverage (`FIG-06`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-06-windows-tests.svg" alt="FIG-06 Cross-Platform and Automated Test Suite Execution" width="900" />
</p>

*FIG-06 Source TSX: [`Fig06WindowsTests.tsx`](research_visuals/benchmark_report/src/figures/Fig06WindowsTests.tsx) · Provenance: [benchmark_sources.json](research_archive/benchmark_publication/benchmark_sources.json)*

Measured on Windows 11 Pro (`10.0.26200`) at commit `a33a8f2`: **`95 passed, 0 failed, 0 skipped` in `106.93s`** (`79 passed, 16 deselected` in `87.20s` with `CUL_SKIP_DESKTOP=1 -m "not windows_desktop"`) plus clean import on real **WSL2 `kali-linux` (`Python 3.14.7`)** (`0d19a9e` baseline passed `70/70` in `197.50s`). This validates deterministic software invariants, not AI-agent success.

---

## 6. Post-Fix Comparative Evaluation & Engine Latency (`FIG-10` & `FIG-11`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-10-post-fix-regression-mcp.svg" alt="FIG-10 Post-Fix Verification and MCP Replay" width="900" />
</p>

*FIG-10 Source TSX: [`Fig10PostFixRegressionAndMcp.tsx`](research_visuals/benchmark_report/src/figures/Fig10PostFixRegressionAndMcp.tsx) · Report: [`post-fix-v1/REPORT.md`](research/benchmarks/post-fix-v1/REPORT.md)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-11-post-fix-engine-perf.svg" alt="FIG-11 Engine Latency and Transport Tradeoff" width="900" />
</p>

*FIG-11 Source TSX: [`Fig11PostFixEnginePerf.tsx`](research_visuals/benchmark_report/src/figures/Fig11PostFixEnginePerf.tsx) · Full Analysis: [`post-fix-v1/analysis_summary.json`](research/benchmarks/post-fix-v1/analysis_summary.json)*

| Track (`0d19a9e` vs `v0.2.0a0`) | Baseline `0d19a9e` | Fixed `v0.2.0a0` (`a33a8f2`) | Disclosure / Notes |
|---|---:|---:|---|
| **Track A paired checks (`n=32`)** | `2/32` (`6.25%`) | **`32/32` (`100.0%`)** | `+30` fixed wins, `0` losses, `2` pass ties |
| **Track B1 live LLM (`codex-cli` / `@oai/sky`)** | `—` | **`NOT_RUN`** | Codex quota exhausted (`Dec 26, 2026`); `@oai/sky` absent |
| **Track B2 scripted stdio MCP (`n=18`)** | `12/18` (`66.67%`) | **`18/18` (`100.0%`)** | Pipe default; baseline failed `s01`–`s06` |
| **`hover_adaptive` settle (`p50`)** | `387.39 ms` | **`90.83 ms`** | **4.3x faster** adaptive polling |
| **`dense_2500` discover (`p50`)** | `163.45 ms` (DirectWS) | `367.09 ms` (Pipe) / **`152.43 ms`** (Opt-in DirectWS) | Pipe default eliminates unauthenticated localhost CDP port |
| **Cursor busy cycles & nav `eval`** | `6` rebuilds / `48,234 B` | **`1` rebuild / `0 B`** | `16.7 ms` `rAF` p50 preserved (`addScriptToEvaluateOnNewDocument`) |

---

## 7. Historical Desktop Pilot Status (`FIG-07`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-07-desktop-pilot-status.svg" alt="FIG-07 Desktop Pilot Status Board" width="900" />
</p>

*FIG-07 Source TSX: [`Fig07DesktopPilotStatus.tsx`](research_visuals/benchmark_report/src/figures/Fig07DesktopPilotStatus.tsx) · Details: [docs/BENCHMARK_COMPARISON.md](docs/BENCHMARK_COMPARISON.md#4-historical-desktop-pilot-status-fig-07)*

Historical supervised desktop benchmarking (`0d19a9e` pilot) remains **incomplete**: `CUL T1` passed `2/2` runs with SHA-256 fixture checks, **`CUL T2` remained incomplete**, and **Native (`@oai/sky`) vs CUL desktop comparison was never completed**.

---

## 8. Verified Security & Reliability Remediation Board (`FIG-09`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-09-security-findings.svg" alt="FIG-09 Security and Reliability Findings Status Board" width="900" />
</p>

*FIG-09 Source TSX: [`Fig09SecurityFindings.tsx`](research_visuals/benchmark_report/src/figures/Fig09SecurityFindings.tsx) · Full Security Dossier & Lifecycle: [docs/SECURITY_AND_LIMITATIONS.md](docs/SECURITY_AND_LIMITATIONS.md) · [docs/releases/v0.2.0a0/ENGINEERING_CHANGE_HISTORY.md](docs/releases/v0.2.0a0/ENGINEERING_CHANGE_HISTORY.md)*

Runtime findings `F-01`–`F-03` & `F-05`–`F-08` from `0d19a9e` are **`FIXED & VERIFIED`**, `F-04` is **`MITIGATED & BOUNDED`** (fail-closed `gaierror` + IP drift resolved in Python; Chromium internal socket DNS TOCTOU remains documented), and `F-REF` was **`REFUTED`** (`16`-line `importlib` aliases in `src/engine/`).

---

## 9. Installation & Quick Start

**Requirements:** Python `>=3.10`. Browser MCP runs cross-platform (Windows 10/11 and Linux, verified on **WSL2 `kali-linux` Python `3.14.7`**); native desktop `DesktopSession` automation (`uiautomation`/`comtypes`) requires Windows 10/11.

### Option A — Guided Windows MCP Setup (`Codex`, `Antigravity`, `Claude Code`)

For one-step setup using an isolated repository-local `.venv`, installing `.[setup]` (`tomlkit`), and safely merging the `computer_use_lite` stdio entry into **Codex**, **Antigravity**, and **Claude Code** configs with automatic timestamped backups, see **[docs/WINDOWS_MCP_SETUP.md](docs/WINDOWS_MCP_SETUP.md)** or run from the repository root:

```bat
scripts\setup_mcp_windows.bat
```

### Option B — Editable Developer & Benchmark Install

```powershell
git clone https://github.com/mohgomaa-art/computer-use-lite.git
cd computer-use-lite

python -m pip install -e ".[dev,benchmarks]"
python -m playwright install chromium
```

> Note: `.[dev]` now includes `psutil>=6.0` (pinned dependencies in [`requirements-lock.txt`](requirements-lock.txt)). Add `".[benchmarks]"` for benchmark scripts or `".[setup]"` when running [`scripts/configure_mcp.py`](scripts/configure_mcp.py).

### Python API (Browser) & MCP Server (`stdio`)

```python
from pathlib import Path
from computer_use_lite import Api, BrowserSession, __version__

print("computer-use-lite:", __version__)
with BrowserSession(url="https://example.com", headless=True, viewport=(1280, 720)) as session:
    api = Api(session, state_path=Path("./runtime/task_state.json"), crops_dir=Path("./runtime/crops"))
    print(api.discover_interactables(max_elements=60))
    print(api.execute_action("e1", "click", revision=1))
```

Launch the MCP server (`stdio`) — reload-supervised (`18` core tools + `cul_reload` = `19` tools, recommended for agent-driven development) or direct (`18` core tools):

```powershell
# Supervised (supports mid-session `cul_reload` without client restart):
computer-use-lite-mcp-supervised
# or:
python -u -m computer_use_lite.supervisor

# Direct unsupervised server (`18` tools):
computer-use-lite-mcp
# or:
python -u -m computer_use_lite.mcp_server
```

Run tests (`CUL_SKIP_DESKTOP=1` matches CI; omit only on an interactive unlocked Windows desktop):

```powershell
$env:CUL_SKIP_DESKTOP = "1"
pytest -v -rs --strict-markers -W error::pytest.PytestReturnNotNoneWarning
```

Reproduce TSX/SVG chart generation independently (requires Node `>=20`, zero Python runtime impact):

```powershell
cd research_visuals/benchmark_report
npm install
npm run build
npm run export
```

---

## 10. Documentation, Version History & Citation

- **Latest Hardened Benchmark (`180` Runs):** [benchmarks/results/2026-11-28-hardened/REPORT.md](benchmarks/results/2026-11-28-hardened/REPORT.md) · [analysis_summary.json](benchmarks/results/2026-11-28-hardened/analysis_summary.json) · [PROTOCOL.md](benchmarks/results/2026-11-28-hardened/PROTOCOL.md) · [REPRODUCE.md](benchmarks/results/2026-11-28-hardened/REPRODUCE.md)
- **Engineering Change History (`v0.2.0a0`):** [docs/releases/v0.2.0a0/ENGINEERING_CHANGE_HISTORY.md](docs/releases/v0.2.0a0/ENGINEERING_CHANGE_HISTORY.md) · **Independent Post-Fix Audit:** [research/audits/post-fix-v0.2.0a0/POST_FIX_AUDIT_REPORT.md](research/audits/post-fix-v0.2.0a0/POST_FIX_AUDIT_REPORT.md)
- **Documentation Hub:** [docs/INDEX.md](docs/INDEX.md)
- **Research Publication Docs:** [docs/BENCHMARK_COMPARISON.md](docs/BENCHMARK_COMPARISON.md) · [docs/BENCHMARK_METHODOLOGY.md](docs/BENCHMARK_METHODOLOGY.md) · [docs/SECURITY_AND_LIMITATIONS.md](docs/SECURITY_AND_LIMITATIONS.md)
- **Historical & Audit Archive:** [research_archive/INDEX.md](research_archive/INDEX.md) · [research_archive/benchmark_publication/benchmark_data.json](research_archive/benchmark_publication/benchmark_data.json)
- **Version History:** See [CHANGELOG.md](CHANGELOG.md) (`v0.2.0a0` Security/Reliability/Portability/Cursor Edition, `v0.1.0a2` / `v0.1.0a1` Benchmark Research Editions, and immutable historical release [`v0.1.0a0`](https://github.com/mohgomaa-art/computer-use-lite/releases/tag/v0.1.0a0) at `0d19a9e`).
- **Citation:** See [CITATION.cff](CITATION.cff) (`version: "0.2.0a0"`), [AUTHORS.md](AUTHORS.md), [LICENSE](LICENSE), and [NOTICE](NOTICE).
