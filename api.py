"""Local enterprise triage API demonstration, no real data or external tool actions."""
from threading import Lock
from collections import Counter
from dataclasses import asdict
from uuid import uuid4
from time import perf_counter
import logging, json
from fastapi import FastAPI, Request
from pydantic import BaseModel, Field
from agent import LogTriageAgent

logger=logging.getLogger("triage")
app=FastAPI(title="Read-only Security Knowledge API",version="0.1")
engine=LogTriageAgent()
counts=Counter()
lock=Lock()
class TriageRequest(BaseModel):
    log:str=Field(min_length=1,max_length=2000)

@app.get("/health")
def health():
    return {"status":"ready","retrieval":engine.index_backend,"workflow":engine.workflow_backend}

@app.post("/triage")
def triage(event:TriageRequest):
    request_id=str(uuid4())
    started=perf_counter()
    result=engine.run(event.log)
    elapsed=(perf_counter()-started)*1000
    with lock:
        counts[result.status]+=1
        counts["requests"]+=1
    # Raw logs are intentionally not in telemetry; request_id is not a user identifier.
    logger.info(json.dumps({"request_id":request_id,"status":result.status,"elapsed_ms":elapsed,"steps":result.trace}))
    return {"request_id":request_id,**asdict(result),"elapsed_ms":elapsed}

@app.get("/metrics")
def metrics():
    with lock:
        return {"total":counts["requests"],"outcomes":{k:counts[k] for k in ["triaged","review_required","blocked","invalid"]}}
