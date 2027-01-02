# Enterprise Security Knowledge Retrieval & AI Triage

Security analysts need to understand an alert before deciding how to respond. This Python project classifies fictional events, retrieves relevant runbook entries and sends uncertain cases to manual review. It is a local demonstration, not a production security system.

## Architecture
`data.py` (synthetic train and held-out wording templates + runbooks) → TF-IDF and logistic regression → FAISS exact retrieval → fixed LangChain RunnableLambda classification/retrieval/report pipeline → FastAPI `/triage`, `/health`, and counters. Evidence IDs and confidence guide abstention. Optional summary adapter is mocked in tests; no live LLM was tested. Not an autonomous agent or production security system.

## Reproduce
Use Python 3.12 in a virtual environment. Install `python -m pip install -r requirements.txt`. Run:
```sh
python evaluate.py
python -m unittest -v test_agent test_api
python smoke_server.py
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/docs. No secrets or real logs; local-only service. `evaluate.py` writes fresh `results/`; recorded files keep earlier experiment outputs unchanged.

## Recorded full-backend experiment (December 2026)
| Metric | Result |
|---|---:|
| Training / holdout | 320 / 160 synthetic records |
| Independent holdout wording templates | 32 |
| Eight-class majority baseline | 12.5% |
| Classifier accuracy | 155/160 = 96.875% |
| Macro F1 | 0.9683 |
| Raw retrieval recall@3 | 160/160 = 100% |
| Grounded correct / wrong / manual review | 145 / 5 / 10 |
| Out-of-scope manual review | 18/20 |
| Automated software tests | 31/31 |

See `recorded_metrics.json`, `recorded_predictions.json`, `recorded_tests.txt`, `recorded_server_smoke.json`, `recorded_mlflow_receipt.json`. The earlier full experiment used LangChain and FAISS. The initial local environment lacked these dependencies; `current_fallback_evaluation.txt` and `current_fallback_tests.txt` document the fallback run. The January 2027 [CI run](https://github.com/varunburma01/security-ai-triage-system/actions/runs/53166984084) subsequently passed all 31 strict full-backend tests. The earlier smaller reconstruction remains distinct from this benchmark; see [legacy/](legacy/) and the source map in ENGINEERING.md. Four new retrieval edge-case checks passed locally in fallback mode; full-backend CI results are linked separately.

## Limitations
Repeated variants of authored synthetic templates are not independent real events. Confidence thresholds are not calibrated; eight small runbooks do not represent enterprise retrieval. Pattern filters are not comprehensive prompt-injection protection. No real LLM quality, private logs, authentication, cloud deployment, or production validation. In-memory counters are not distributed. Further work: calibrate confidence, expand runbook coverage and evaluate on independent event data.

## Current test environment
The first strict dependency-specific attempt failed two checks because FAISS and LangChain are absent; see `initial_strict_test_attempt.txt`. Backend-aware tests now assert the real active backend; use `REQUIRE_FULL_BACKEND=1 python -m unittest -v test_agent test_api` in a fully provisioned environment to require both integrations. Current fallback tests and metrics are separate evidence from the earlier full-backend run.

## Engineering guide
See [engineering and reproduction guide](ENGINEERING.md) for CI, container usage, and release gates.

## Development note
The initial implementation and evaluation were developed with AI assistance. The CI evidence records software behavior; independent developer reproduction remains a review step.

Personal reproduction and extension tasks: [contribution record](https://github.com/varunburma01/portfolio-project-roadmap/blob/main/CONTRIBUTIONS.md#security-triage).
