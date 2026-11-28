# Reproducing `2026-11-28-cul02-rematch`

All commands run from `<repo>` (`cul-release-pr-worktree`, commit `333c25785669bddf9624e9bb45a84b9783784be4`), with `<old_worktree>` (`benchmark-worktree-20261126`, commit `fdc92d9ae6af00ebc38d3574501331bcfe90c2b6`) placed beside `<repo>`.

## 1. Prerequisites & Protocol Verification

```powershell
# Verify frozen PROTOCOL.md SHA-256
(Get-FileHash benchmarks\results\2026-11-28-cul02-rematch\PROTOCOL.md -Algorithm SHA256).Hash.ToLower()
Get-Content benchmarks\results\2026-11-28-cul02-rematch\PROTOCOL_SHA256.txt

# Author self-checks (benchmarks/empirical_validation.py)
python -c "import json, pathlib, sys; sys.path.insert(0, 'src'); sys.path.insert(0, 'benchmarks'); import empirical_validation as ev; val = ev.run_validation(out_dir=None); pathlib.Path('benchmarks/results/2026-11-28-cul02-rematch/raw/empirical_validation.json').write_text(json.dumps(val, indent=2) + '\n', encoding='utf-8')"
```

## 2. Live Benchmark Execution (`6`-Run Pilot + `108`-Run Scored)

```powershell
python -u benchmarks\results\2026-11-28-cul02-rematch\runner.py --mode pilot
python -u benchmarks\results\2026-11-28-cul02-rematch\runner.py --mode scored
```

All `armC` opt-in/legacy flags (`CUL_ENABLE_REPLAY`, `CUL_ENABLE_CRAWLER`, `CUL_ENABLE_JS_QUERY`, `CUL_ENABLE_RUN_JS`, `CUL_ENABLE_VERBS`, `CUL_EXPOSE_LEGACY_DISCOVER`) are stripped automatically in `runner.py` and `cul_stdio_wrapper.py`.

## 3. Regenerate Summary & Check Privacy Leaks

```powershell
python -u benchmarks\results\2026-11-28-cul02-rematch\analyze.py
```
