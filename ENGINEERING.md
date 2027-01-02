# Security triage: engineering and reproduction

## Design and scope

The prototype separates event classification from evidence retrieval so each stage can be measured independently. The classifier uses TF-IDF and logistic regression across eight categories; FAISS retrieves relevant runbook entries. A fixed LangChain workflow combines the classification, retrieval and evidence report. Uncertain events are routed to manual review rather than triggering a security action.

```mermaid
flowchart LR
  A[Event text] --> B[TF-IDF classifier]
  B --> C[FAISS runbook retrieval]
  C --> D[Evidence and confidence check]
  D --> E[Report or manual review]
  E --> F[FastAPI response]
```

## Reproduce the full pipeline

Use Python 3.12 in a fresh virtual environment. The input corpus is synthetic; do not send real security logs.

```sh
python -m pip install -r requirements.txt
REQUIRE_FULL_BACKEND=1 python -m unittest -v test_agent test_api
python evaluate.py
python smoke_server.py
```

The strict environment flag requires both FAISS and LangChain, rather than treating a fallback implementation as equivalent. Compare new outputs in `results/` with the archived evidence only after examining the actual backend and dataset configuration.

## Evidence map

| Evidence | Meaning |
| --- | --- |
| `recorded_metrics.json`, `recorded_predictions.json` | December 2026 full-pipeline synthetic evaluation; 155/160 classifications correct, retrieval recall@3 160/160 |
| `recorded_tests.txt`, `recorded_server_smoke.json` | Historical automated tests and local server check |
| `current_fallback_evaluation.txt`, `current_fallback_tests.txt` | Separate fallback implementation results |
| `triage.py`, `test_triage.py`, `evaluation.json`, `PROJECT.md`, `TEST_RESULTS.txt` | Earlier smaller reconstruction, preserved in [legacy/](legacy/); not the full-pipeline benchmark |

The [January 2027 strict CI run](https://github.com/varunburma01/security-ai-triage-system/actions/runs/53166984084) is cited separately from the archived metrics in the README. Check Actions for the latest commit before interpreting any test as current.

## Container demo

```sh
docker build -t security-triage-demo .
docker run --rm -p 127.0.0.1:8000:8000 security-triage-demo
```

Open http://localhost:8000/docs. Keep the demo local: authentication, distributed counters and production security controls are out of scope.

## Validation and next experiments

- Compare the classifier with the eight-class majority baseline (12.5% on the recorded balanced holdout). Inspect the confusion matrix, not only overall accuracy.
- Test independent event wording, ambiguous cases and out-of-scope inputs. Report abstention and incorrect grounded responses separately.
- Expand the runbook set and measure recall@3 before changing retrieval thresholds.
- Calibrate confidence on a validation split distinct from the final holdout.
- Treat external event datasets, live LLM evaluation and production deployment as uncompleted until reproducible evidence exists.
- Review dependencies and history for secrets before sharing any future data or releases.

## Development context

Archived and CI results demonstrate prototype behavior, not real-world security effectiveness. See [project context](README.md#development-note) for development provenance.
