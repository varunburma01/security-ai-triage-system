# Engineering and reproduction guide

## Architecture

data → TF-IDF classifier → FAISS retrieval → evidence report → FastAPI.

## Reproduce

Use Python 3.12. All examples use educational data; no credentials or real personal data are required.

```sh
python -m pip install -r requirements.txt
REQUIRE_FULL_BACKEND=1 python -m unittest -v test_agent test_api
python evaluate.py
python smoke_server.py
```

## Container demo

```sh
docker build -t portfolio-demo .
docker run --rm -p 127.0.0.1:8000:8000 portfolio-demo
```
Open http://localhost:8000/docs. Bind only to localhost for review; not a public service.

## Release gates

- The workflow runs actual tests and builds the container; check Actions for run status. A checked-in workflow does not establish a passing result.
- Review dependencies and scan for secrets before publishing.
- Keep private until the repository owner approves public visibility.
- This AI-assisted demo is not a production deployment or evidence of independent candidate implementation.
