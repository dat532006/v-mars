export PYTHONUTF8=1
export HF_HUB_OFFLINE=1
export HF_HOME=D:/hf-cache
export AIC_OFFICIAL_MANIFEST=runs/a1_rehearsal/query_manifest.jsonl
export AIC_EXPECTED_QUERIES=81
date -u +%Y-%m-%dT%H:%M:%SZ > runs/cli_pinned/t0_startup.txt
exec ./.venv/Scripts/python.exe -m uvicorn backend.aic_app:app --port 8011
