# Reproducing `2026-11-28-hardened`

All commands run from `<repo>` (`cul-release-pr-worktree`, commit `1f3976f73080e566ead1c0501129b258f62d18d6`), with the historical baseline worktree `<old_worktree>` (`benchmark-worktree-20261126`, commit `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6`) placed beside `<repo>`.

## 1. Environment & Prerequisites

- **OS:** Windows 11 (`codex.exe` native binary resolved from `%APPDATA%/npm/node_modules/@openai/codex/...` or `PATH`)
- **Tool Versions:** `codex-cli 0.166.0`, Python `3.12.10`, Node `v24.21.0`, Playwright Python `1.64.0`, `@playwright/mcp@0.0.86`
- **Model Config (`<user_home>/.codex/config.toml`):**
  - `model_provider = "OpenAI"` (`wire_api = "responses"`, custom `base_url`)
  - `model = "gpt-6.1-sol"`, `model_reasoning_effort = "high"`
  - Note: API bearer token is read at runtime from `<user_home>/.codex/config.toml` into an isolated per-arm `CODEX_HOME` and redacted from all saved files.
- **Seed & Limits (frozen in `PROTOCOL.md`, `sha256: 1b8fe35ad3605b1efbe6fb25095555618581763f0faa166b33ac661862de37f9`):**
  - `SEED=2040777688` (stored in `SCHEDULE.json`)
  - `MAX_STEPS=30`
  - `TIMEOUT_S=180`
  - `SPEND_CAP_USD=35.0`
- **Wrapper Env Vars Passed Automatically by `runner.py` to `cul_stdio_wrapper.py`:**
  - `CUL_ARM`: one of `armB`, `armC`, `armD`, `armE`
  - `CUL_OLD_SRC`: `<old_worktree>/src` (used only by `armB`)
  - `CUL_CDP_URL`: `http://127.0.0.1:<free_port>` (fresh Playwright Chromium `--remote-debugging-port=<free_port>`)
  - `CUL_TASK_URL`: `http://127.0.0.1:<http_port>/<task_route>`
  - `CUL_MCP_ALLOW_PRIVATE_URLS=1`
  - `CUL_MCP_BROWSER_ONLY=1` (`armB` only)

## 2. Verify Protocol Freeze & Empirical Safety Suite

```powershell
# Verify frozen PROTOCOL.md SHA-256
(Get-FileHash benchmarks\results\2026-11-28-hardened\PROTOCOL.md -Algorithm SHA256).Hash.ToLower()
Get-Content benchmarks\results\2026-11-28-hardened\PROTOCOL_SHA256.txt

# Re-run Step 3 author self-checks (benchmarks/empirical_validation.py) without modifying benchmarks/results/ top-level files
python -c "import json, pathlib, sys; sys.path.insert(0, 'src'); sys.path.insert(0, 'benchmarks'); import empirical_validation as ev; val = ev.run_validation(out_dir=None); pathlib.Path('benchmarks/results/2026-11-28-hardened/raw/empirical_validation.json').write_text(json.dumps(val, indent=2) + '\n', encoding='utf-8'); print(json.dumps(val))"
```

## 3. Run Live Benchmark (Pilot + 180-Run Scored Schedule)

```powershell
# Stage 1: 10-run pilot + cost projection (writes pilot/, spend_baseline.json)
python -u benchmarks\results\2026-11-28-hardened\runner.py --mode pilot

# Stage 2: 180-run randomized schedule from SCHEDULE.json (writes raw/runs/*.json, raw/results.jsonl, raw/transcripts/*)
python -u benchmarks\results\2026-11-28-hardened\runner.py --mode scored
```

## 4. Regenerate All Tables and Summary JSON From Raw Logs

```powershell
python -u benchmarks\results\2026-11-28-hardened\analyze.py
```

Outputs `benchmarks/results/2026-11-28-hardened/analysis_summary.json` and prints all aggregate metrics, 95% Wilson score CIs, paired bootstrap CIs (`seed=2040777688`, `10,000` resamples), per-task medians, Turn-1 stratified clusters, and per-turn token/observation decompositions directly from `raw/runs/*.json`, `raw/empirical_validation.json`, `pilot/runs/*.json`, and historical `results.jsonl`.

## 5. Privacy & Scope Verification

```powershell
python -c "import os, pathlib, re; base = pathlib.Path('benchmarks/results/2026-11-28-hardened'); user = os.environ.get('USERNAME', ''); pat = re.compile(rf'(?i)({re.escape(user) + \"|\" if user else \"\"}[A-Z]:[/\\\\]Users|sk-[A-Za-z0-9]{{16,}}|Bearer\s+[A-Za-z0-9._-]{{12,}})'); leaks = [(str(p.relative_to(base)), m.group(0)) for p in base.rglob('*') if p.is_file() and p.suffix != '.py' for m in [pat.search(p.read_text(encoding='utf-8', errors='ignore'))] if m]; print('LEAKS:', leaks)"
git diff --stat
git status --short
```
