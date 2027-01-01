# Enterprise Security Knowledge Retrieval and AI Triage System

**Status:** New, AI-assisted reconstruction for review; not the original coursework or prior benchmark source. No historical metric is implied.

A local demonstrator for categorizing fictional security events and retrieving defensive response guidance.
Eight classes, balanced synthetic data, seeded train/test split (160 held-out events).

## Run
```sh
python -m pip install -r requirements.txt
python triage.py
python -m unittest test_triage.py
uvicorn triage:app --reload
```
Visit /docs to test POST /triage. Data is synthetic; no attack execution or real logs.
TF-IDF and logistic regression are the baseline. Optional FAISS uses an exact inner-product index;
optional LangChain packages are not required or implemented in this baseline. Recall@3 here is
category-document retrieval, not production relevance. Results describe this reconstruction only.
