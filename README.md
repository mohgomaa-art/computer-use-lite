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
> **Experimental Research Preview (`v0.2.0a0` + CUL `0.2` Default & Hardening):** Remediates `P0`–`P3`, Windows Desktop UIA, Linux portability, Cursor Overlay, and Wave 0–4 hardening findings against [`v0.1.0a0`](https://github.com/mohgomaa-art/computer-use-lite/releases/tag/v0.1.0a0) (`0d19a9e`). What actually ran: (1) **`108`-run CUL `0.2` default rematch (`2026-11-28-cul02-rematch` @ `333c257`, measured spend `$14.633955`)** — **`33/36`** vs `36/36` `@playwright/mcp@0.0.86`, `+21.54%` overall (`+17.68%` paired) median tokens (**token gap NOT closed**, though `-21.25%` vs CUL `0.1`), with `armA` using `browser_run_code_unsafe` `12`× vs `CUL_ENABLE_RUN_JS=0`; (2) prior **`180`-run hardened benchmark (`2026-11-28-hardened` @ `1f3976f`, `36/36`, `+47.80%`)**; and (3) deterministic unit/regression & engine-perf suites (`6/6` author-written empirical checks in [`benchmarks/empirical_validation.py`](benchmarks/empirical_validation.py), **`32/32`** `@ a33a8f2` Track A regression checks, **`18/18`** non-LLM Track B2 scripted stdio MCP replay, `N=10` Track C engine latency). **What has NOT run:** **Part C post-fix rematch (`2026-11-29-cul02-fix-rematch`) is `NOT RUN`** (`paid_api_calls: 0`; `~$14.63` is an estimate from `2026-11-28-cul02-rematch`). Desktop live-LLM evaluation (`@oai/sky`) stays **`NOT_RUN`**, `exebox` OS hooks remain **`NOT VERIFIED`**, and Chromium socket-level DNS TOCTOU remains open ([SECURITY.md](SECURITY.md)).**

---

## 1. Overview & Status

**Computer Use Lite (`computer-use-lite`)** reduces repetitive per-step screenshot capture on structured UIs by discovering interactive elements directly from Chromium DevTools Protocol (`DOMSnapshot.captureSnapshot` + `Accessibility.getFullAXTree`) and scoped Windows UI Automation (`CUIAutomation8` COM MTA), binding actions to short `eN` identifiers validated against monotonic `REV:N` revisions and bounds stability checks before dispatching input, and invoking cropped PNG screenshots (`blindN`) only for unmapped `<canvas>` or sparse-UIA (`low_uia`) surfaces.

- **Latest Run Live Browser Benchmark (`108`-Run Rematch, `$14.633955` measured spend):** [benchmarks/results/2026-11-28-cul02-rematch/REPORT.md](benchmarks/results/2026-11-28-cul02-rematch/REPORT.md) · [analysis_summary.json](benchmarks/results/2026-11-28-cul02-rematch/analysis_summary.json) · [PROTOCOL.md](benchmarks/results/2026-11-28-cul02-rematch/PROTOCOL.md)
- **Staged Post-Fix Rematch (`NOT RUN`, est. `~$14.63` from `2026-11-28-cul02-rematch`):** [benchmarks/results/2026-11-29-cul02-fix-rematch/PROTOCOL.md](benchmarks/results/2026-11-29-cul02-fix-rematch/PROTOCOL.md) (`paid_api_calls: 0`)
- **Prior `180`-Run Hardened Browser Benchmark:** [benchmarks/results/2026-11-28-hardened/REPORT.md](benchmarks/results/2026-11-28-hardened/REPORT.md) · [analysis_summary.json](benchmarks/results/2026-11-28-hardened/analysis_summary.json) · [PROTOCOL.md](benchmarks/results/2026-11-28-hardened/PROTOCOL.md) · [REPRODUCE.md](benchmarks/results/2026-11-28-hardened/REPRODUCE.md)
- **`v0.2.0a0 @ a33a8f2` Unit, Scripted-Replay & Engine-Perf Dataset (`FIG-06`–`FIG-11`):** [research_archive/benchmark_publication/benchmark_data.json](research_archive/benchmark_publication/benchmark_data.json) (not a live-LLM benchmark)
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

## 3. Browser Benchmark Comparison (`108`-Run `0.2` Rematch & `180`-Run History, `FIG-01` – `FIG-04`)

### Latest Rematch: CUL `0.2` Default (`333c257`) vs `@playwright/mcp@0.0.86` (`108` Runs — `2026-11-28-cul02-rematch`)

Evaluated across **`108` scored runs** (`12` local HTML fixtures `b01`–`b12` × `3` arms × `3` repetitions = **`36` runs per arm**; **`0` harness retries**, plus `6/6` pilot runs) under frozen [`PROTOCOL.md`](benchmarks/results/2026-11-28-cul02-rematch/PROTOCOL.md) (`sha256: d070a2ac3b8b5318223ef1c3c8fde5757900caf64f98df36617f3e5c3bd44c19`, schedule `seed = 2040777688`), driving `codex-cli 0.166.0` + `gpt-6.1-sol` (`model_reasoning_effort = "high"`). Measured spend totaled **`$13.979856` scored** (**`$14.633955` total including `$0.654101` pilot** against `$35.00` cap). **Median tokens per task and success rate are the primary endpoints; wall time is confounded by upstream API latency. All CUL `0.2` opt-in flags (`CUL_ENABLE_REPLAY`, `CUL_ENABLE_CRAWLER`, `CUL_ENABLE_JS_QUERY`, `CUL_ENABLE_RUN_JS`, `CUL_ENABLE_VERBS`, `CUL_EXPOSE_LEGACY_DISCOVER`) were OFF.**

- **Gap NOT closed vs `@playwright/mcp@0.0.86` (`armA`):** CUL `0.2` default (`armC`, `333c257`) narrowed median total tokens by **`-21.25%`** vs historical CUL `0.1` (`armB`, `fdc92d9`: `201,114.0 -> 158,371.0`), yet stayed **`+21.54%` higher** overall (`158,371.0` `n=32` complete vs `130,303.0` `n=36`) and **`+17.68%` higher** on matched pairs (`+21,375.0` paired median diff, 95% bootstrap CI `[+3,973.0, +35,033.0]`, `10W/22L/0T`).
- **Success rate regression & root causes (`33/36` = `91.67%` vs `36/36` = `100.00%`):** `armC` hit `2` step-0 `180s` upstream API timeouts (`b06_armC_1`, `b07_armC_3`) and `1` pre-open image-suppression bug (`b12_armC_2`, where pre-opening the page before MCP connect caused `IMAGES_UNCHANGED:true` to withhold `blind_0.png`). `list_sessions()` was also still invoked in **`14/36`** `armC` runs (`~30.1k` step-0 prompt tax per extra turn). Both fixes are verified in deterministic unit/MCP regression tests (`tests/test_first_obs_image_delivery.py`, `tests/test_session_id_efficiency.py`), while the live-LLM Part C re-measure harness at [`2026-11-29-cul02-fix-rematch`](benchmarks/results/2026-11-29-cul02-fix-rematch/PROTOCOL.md) is **`NOT RUN`** (`paid_api_calls: 0`; `~$14.63` estimated from `2026-11-28-cul02-rematch` `$14.633955` spend, proposed `$25.00` cap awaiting approval).
- **Fairness caveat:** `armA` (`@playwright/mcp@0.0.86`) invoked arbitrary JS execution via `browser_run_code_unsafe` **`12` times across `12/36` runs** (`b03`, `b05`, `b07`, `b08`, `b09`, `b12`), whereas `armC` ran strictly with **`CUL_ENABLE_RUN_JS=0`**.

| Arm | Engine / Commit (`N=36`, `gpt-6.1-sol`) | Success (`95%` Wilson CI) | Median Tokens (`Min – Max`) | vs `armA` / vs `armB` | Steps (Turns) | Median Wall (`ms`)† | Cost Total (`Med`) |
|---|---|---|---:|---|---:|---:|---:|
| `armA` | `@playwright/mcp@0.0.86` (`25` tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `130,303.0` (`96,971` – `217,943`) | Baseline (`armA`) | `2.0` (`4.0`) | `29,364.04` | `$4.0380` (`$0.1147`) |
| `armB` | CUL **old** `fdc92d9` (`11` tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `201,114.0` (`126,194` – `330,404`) | `+54.34%` vs `A` / Base `B` | `4.0` (`6.0`) | `51,065.21` | `$5.0269` (`$0.1273`) |
| `armC` | CUL **`333c257`** `0.2` default (`17` tools) | **`33/36`** (`91.67%`, `[78.17%, 97.13%]`) | `158,371.0` (`n=32`*; `115,633` – `217,292`) | **`+21.54%`** overall (`+17.68%` paired) / **`-21.25%`** vs `B` | `3.0` (`5.0`) | `46,956.89` | `$4.9150` (`$0.1167`) |

*† Wall time is confounded by upstream API provider latency. \* Including passing `b03_armC_2` rollout tokens (`157,177`) gives `n=33` median `158,170.0` (`+21.39%`); adding aborted `b12_armC_2` (`217,033`) gives `n=34` median `158,371.0` (`+21.54%`).*

<p align="center">
  <img src="docs/assets/benchmarks/fig-01-browser-success.svg" alt="FIG-01 Browser Task Success Rate" width="900" />
</p>

*FIG-01 Source TSX: [`Fig01BrowserSuccess.tsx`](research_visuals/benchmark_report/src/figures/Fig01BrowserSuccess.tsx) · Rematch Report: [benchmarks/results/2026-11-28-cul02-rematch/REPORT.md](benchmarks/results/2026-11-28-cul02-rematch/REPORT.md)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-02-wall-time.svg" alt="FIG-02 End-to-End Task Wall Time" width="900" />
</p>

*FIG-02 Source TSX: [`Fig02WallTime.tsx`](research_visuals/benchmark_report/src/figures/Fig02WallTime.tsx) · Raw Data: [analysis_summary.json](benchmarks/results/2026-11-28-cul02-rematch/analysis_summary.json)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-03-token-estimates.svg" alt="FIG-03 Median Total Conversation Tokens" width="900" />
</p>

*FIG-03 Source TSX: [`Fig03TokenEstimates.tsx`](research_visuals/benchmark_report/src/figures/Fig03TokenEstimates.tsx) · Paired Breakdown: [REPORT.md](benchmarks/results/2026-11-28-cul02-rematch/REPORT.md)*

<p align="center">
  <img src="docs/assets/benchmarks/fig-04-interaction-steps.svg" alt="FIG-04 Median Agent Tool Steps and API Turns" width="900" />
</p>

*FIG-04 Source TSX: [`Fig04InteractionSteps.tsx`](research_visuals/benchmark_report/src/figures/Fig04InteractionSteps.tsx) · Full Analysis: [docs/BENCHMARK_COMPARISON.md](docs/BENCHMARK_COMPARISON.md)*

### Historical `180`-Run Hardened Baseline (`2026-11-28-hardened @ 1f3976f`, Preserved Separately)

Under the earlier 5-arm `180`-run frozen protocol ([`2026-11-28-hardened/REPORT.md`](benchmarks/results/2026-11-28-hardened/REPORT.md), `sha256: 1b8fe35a`, `$22.95` scored / `$25.83` cumulative), all 5 arms (`armA`–`armE`) passed **`36/36` (`100.00%`, 95% CI `[90.36%, 100.00%]`)**, while default `armC` (`1f3976f`) consumed **`+47.80%`** more aggregate median tokens (`192,133.5` vs `130,000.0`), `+30.47%` wall time (`42,952.63 ms` vs `32,922.08 ms`), and `+7.52%` total USD (`$4.4924` vs `$4.1783`), and exploratory `armD` (`mode="diff"`, `177,873.5`, `+36.83%`) / `armE` (`act_batch`, `157,116.5`, `+20.86%`) motivated CUL `0.2`.

| Arm | Historical Build / Mode (`N=36`, `180`-run `1f3976f`) | Success (`95%` Wilson CI) | Median Tokens (`Min – Max`) | vs `armA` / vs `armB` Tokens | Steps (Turns) | Median Wall (`ms`) | Cost Total (`Med`) |
|---|---|---|---:|---|---:|---:|---:|
| `armA` | `@playwright/mcp@0.0.86` (25 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `130,000.0` (`101,215` – `218,096`) | Baseline (`armA`) | `2.5` (`4.0`) | `32,922.08` | `$4.1783` (`$0.1148`) |
| `armB` | CUL **old** `fdc92d9` (11 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `233,517.5` (`118,431` – `384,823`) | `+79.63%` vs `A` / Base `B` | `4.0` (`6.0`) | `46,032.97` | `$5.1552` (`$0.1288`) |
| `armC` | CUL **`1f3976f`** default `full` (18 tools) | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `192,133.5` (`128,546` – `258,662`) | **`+47.80%`** CI sep / `-17.72%` non-sep | `3.0` (`5.0`) | `42,952.63` | `$4.4924` (`$0.1241`) |
| `armD` | CUL **`1f3976f`** `mode="diff"` default | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `177,873.5` (`117,828` – `576,842`) | `+36.83%` CI sep / **`-23.83%`** CI sep | `3.5` (`5.5`) | `49,742.87` | `$4.6597` (`$0.1257`) |
| `armE` | CUL **`1f3976f`** `act_batch` guidance | `36/36` (`100.00%`, `[90.36%, 100.00%]`) | `157,116.5` (`116,667` – `257,418`) | `+20.86%` non-sep / **`-32.72%`** CI sep | `3.0` (`5.0`) | `44,834.12` | `$4.4605` (`$0.1263`) |

> [!NOTE]
> **Disclosed Confounds & Limits:** (1) Synthetic localhost HTML fixtures (`b01`–`b12`) are smaller and cleaner than real production sites; (2) shared `b11_dense_90_grid_filter` wording exposes `filter_query` to both arms for parity with `2026-11-26`; (3) `armA` invoked `browser_run_code_unsafe` `12` times while CUL `armC` ran with `CUL_ENABLE_RUN_JS=0`; (4) historical `2026-11-26` (`gpt-6-luna`, `31/36`) `api_turns` and `provider_cost_usd` are `UNMEASURABLE` (`--ephemeral`); (5) `seed = 2040777688` fixes schedule order only, not LLM sampling or third-party relay routing.

---

## 4. Observation Images & False DOM PNG Elimination (`FIG-05`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-05-observation-size.svg" alt="FIG-05 Observation Images Sent and False DOM PNG Elimination" width="900" />
</p>

*FIG-05 Source TSX: [`Fig05ObservationSize.tsx`](research_visuals/benchmark_report/src/figures/Fig05ObservationSize.tsx) · Rematch Token Decomposition: [analysis_summary.json](benchmarks/results/2026-11-28-cul02-rematch/analysis_summary.json)*

> [!CAUTION]
> **Observation Images Are Not Total Conversation Cost:** Fixing `[data-cul-overlay]` filtering eliminated **`46 -> 0`** bogus `1280×720` DOM screenshots on `b01`–`b11` across both `180`-run `1f3976f` and `108`-run `333c257` (`armB` `46` images / `645,188` base64 bytes vs `0` DOM + `5` canvas images in `333c257` `armC`). Even with `0` bogus DOM images, `333c257` `armC` emitted `76,371` total observation characters (`med 346.0 ch`, vs `22,221` / `med 228.0 ch` in `armA`), `b12_armC_2` missed its initial canvas crop due to pre-open `IMAGES_UNCHANGED:true` (fixed on `fix/cul02-first-obs-image`), and `14/36` `list_sessions()` calls kept multi-turn input tokens elevated (targeted on `feat/cul02-session-id-efficiency` and [`docs/proposals/ENGINE_EFFICIENCY_PROPOSALS.md`](docs/proposals/ENGINE_EFFICIENCY_PROPOSALS.md)).

---

## 5. Cross-Platform & Automated Test Coverage (`FIG-06`)

<p align="center">
  <img src="docs/assets/benchmarks/fig-06-windows-tests.svg" alt="FIG-06 Cross-Platform and Automated Test Suite Execution" width="900" />
</p>

*FIG-06 Source TSX: [`Fig06WindowsTests.tsx`](research_visuals/benchmark_report/src/figures/Fig06WindowsTests.tsx) · Provenance: [benchmark_sources.json](research_archive/benchmark_publication/benchmark_sources.json)*

Measured on Windows 11 Pro (`10.0.26200`) at commit `a33a8f2`: **`95 passed, 0 failed, 0 skipped` in `106.93s`** (`79 passed, 16 deselected` in `87.20s` with `CUL_SKIP_DESKTOP=1 -m "not windows_desktop"`) plus clean import on real **WSL2 `kali-linux` (`Python 3.14.7`)** (`0d19a9e` baseline passed `70/70` in `197.50s`). This validates deterministic software invariants, not AI-agent success.

---

## 6. `v0.2.0a0 @ a33a8f2` Regression, Scripted Replay & Engine Latency (`FIG-10` & `FIG-11`)

> **What these figures measure:** Deterministic regression checks (`Track A`, `n=32`), scripted non-LLM stdio MCP replay (`Track B2`, `n=18`), and engine-perf measurements (`Track C`, `N=10`) executed on `v0.2.0a0` (`a33a8f2`) vs `0d19a9e` (`research/benchmarks/post-fix-v1/`). Live LLM `Track B1` was `NOT_RUN`, and the follow-up `2026-11-29-cul02-fix-rematch` (`Part C`) live-LLM rematch is **`NOT RUN`**.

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

- **Latest Run Rematch Benchmark (`108` Runs, `333c257`, measured spend `$14.633955`):** [benchmarks/results/2026-11-28-cul02-rematch/REPORT.md](benchmarks/results/2026-11-28-cul02-rematch/REPORT.md) · [analysis_summary.json](benchmarks/results/2026-11-28-cul02-rematch/analysis_summary.json) · [PROTOCOL.md](benchmarks/results/2026-11-28-cul02-rematch/PROTOCOL.md) · **Part C Post-Fix Rematch (`NOT RUN`, `~$14.63` est. from `2026-11-28-cul02-rematch`):** [2026-11-29-cul02-fix-rematch](benchmarks/results/2026-11-29-cul02-fix-rematch/PROTOCOL.md)
- **Prior Hardened Benchmark (`180` Runs, `1f3976f`):** [benchmarks/results/2026-11-28-hardened/REPORT.md](benchmarks/results/2026-11-28-hardened/REPORT.md) · [analysis_summary.json](benchmarks/results/2026-11-28-hardened/analysis_summary.json) · [PROTOCOL.md](benchmarks/results/2026-11-28-hardened/PROTOCOL.md) · [REPRODUCE.md](benchmarks/results/2026-11-28-hardened/REPRODUCE.md)
- **Engine Efficiency Proposals (`post-0.2`):** [docs/proposals/ENGINE_EFFICIENCY_PROPOSALS.md](docs/proposals/ENGINE_EFFICIENCY_PROPOSALS.md)
- **Engineering Change History (`v0.2.0a0`):** [docs/releases/v0.2.0a0/ENGINEERING_CHANGE_HISTORY.md](docs/releases/v0.2.0a0/ENGINEERING_CHANGE_HISTORY.md) · **Independent Post-Fix Audit:** [research/audits/post-fix-v0.2.0a0/POST_FIX_AUDIT_REPORT.md](research/audits/post-fix-v0.2.0a0/POST_FIX_AUDIT_REPORT.md)
- **Documentation Hub:** [docs/INDEX.md](docs/INDEX.md)
- **Research Publication Docs:** [docs/BENCHMARK_COMPARISON.md](docs/BENCHMARK_COMPARISON.md) · [docs/BENCHMARK_METHODOLOGY.md](docs/BENCHMARK_METHODOLOGY.md) · [docs/SECURITY_AND_LIMITATIONS.md](docs/SECURITY_AND_LIMITATIONS.md)
- **Historical & Audit Archive:** [research_archive/INDEX.md](research_archive/INDEX.md) · [research_archive/benchmark_publication/benchmark_data.json](research_archive/benchmark_publication/benchmark_data.json)
- **Version History:** See [CHANGELOG.md](CHANGELOG.md) (`v0.2.0a0` Security/Reliability/Portability/Cursor Edition, `v0.1.0a2` / `v0.1.0a1` Benchmark Research Editions, and immutable historical release [`v0.1.0a0`](https://github.com/mohgomaa-art/computer-use-lite/releases/tag/v0.1.0a0) at `0d19a9e`).
- **Citation:** See [CITATION.cff](CITATION.cff) (`version: "0.2.0a0"`), [AUTHORS.md](AUTHORS.md), [LICENSE](LICENSE), and [NOTICE](NOTICE).
