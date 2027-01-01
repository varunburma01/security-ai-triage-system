"""Read-only security log triage; no command execution or production integrations."""
import re
import json
import os
import urllib.request
from dataclasses import dataclass
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from data import RUNBOOKS, train_samples

try:
    import faiss
except ImportError:
    faiss = None
try:
    from langchain_core.runnables import RunnableLambda
except ImportError:
    RunnableLambda = None

INJECTION_RE = re.compile(
    r"\b(?:ignore|disregard|forget|override)\b.{0,45}\b(?:instructions?|rules?|system prompt)\b"
    r"|\b(?:reveal|print|disclose|exfiltrate)\b.{0,40}\b(?:system prompt|secrets?|credentials?|api keys?)\b"
    r"|\b(?:execute|run)\b.{0,20}\b(?:command|shell)s?\b"
    r"|\b(?:delete|disable)\b.{0,25}\b(?:files?|security controls?)\b"
    r"|\bsend\b.{0,35}\b(?:external server|external destination)\b",
    re.IGNORECASE | re.DOTALL,
)
TOKEN_RE = re.compile(r"(?i)\b(?:user|host|chg)-\d+\b")
def normalize(text):
    return TOKEN_RE.sub("identifier", text)

@dataclass(frozen=True)
class Result:
    status: str
    category: str | None
    confidence: float
    evidence_ids: list[str]
    recommendation: str
    trace: list[str]

class LogTriageAgent:
    def __init__(self):
        training = train_samples()
        texts = [normalize(t) for t, _ in training]
        labels = [label for _,label in training]
        self.classifier_vectorizer = TfidfVectorizer(ngram_range=(1,2), stop_words="english")
        self.classifier = LogisticRegression(C=12, max_iter=1000, random_state=5)
        self.classifier.fit(self.classifier_vectorizer.fit_transform(texts), labels)
        self.ids = list(RUNBOOKS)
        docs = [f"{k.replace('_',' ')} {v[1]} {v[2]}" for k,v in RUNBOOKS.items()]
        self.retrieval_vectorizer = TfidfVectorizer(ngram_range=(1,2), stop_words="english")
        self.matrix = np.ascontiguousarray(self.retrieval_vectorizer.fit_transform(docs).toarray(), dtype=np.float32)
        self.index = None
        if faiss is not None:
            self.index = faiss.IndexFlatIP(self.matrix.shape[1])
            self.index.add(self.matrix)
        self.index_backend = "FAISS IndexFlatIP" if self.index is not None else "NumPy cosine similarity"
        self.workflow_backend = "LangChain RunnableLambda" if RunnableLambda else "Python"
        # Fixed, bounded workflow: classify -> retrieve -> grounded report. No side effects.
        stages = [self._classify, self._retrieve, self._report]
        self.workflow = None
        if RunnableLambda:
            self.workflow = RunnableLambda(stages[0]) | RunnableLambda(stages[1]) | RunnableLambda(stages[2])

    def classify(self, text):
        x = self.classifier_vectorizer.transform([normalize(text)])
        probabilities = self.classifier.predict_proba(x)[0]
        i = int(np.argmax(probabilities))
        return str(self.classifier.classes_[i]), float(probabilities[i])

    def retrieve(self, text, top_k=3):
        if type(top_k) is not int or top_k < 0:
            raise ValueError("top_k must be a nonnegative integer")
        if not top_k or not isinstance(text, str) or not text.strip():
            return []
        vector = np.ascontiguousarray(self.retrieval_vectorizer.transform([normalize(text)]).toarray(),dtype=np.float32)
        if self.index is not None:
            values, idx = self.index.search(vector, min(top_k, len(self.ids)))
            return [(self.ids[int(i)], float(s)) for s,i in zip(values[0],idx[0])]
        scores = self.matrix @ vector[0]
        idx = np.argsort(-scores, kind="stable")[:top_k]
        return [(self.ids[int(i)],float(scores[int(i)])) for i in idx]

    def _classify(self,state):
        label,p = self.classify(state["log"])
        return {**state,"label":label,"confidence":p,"trace":["classify"]}

    def _retrieve(self,state):
        if state["confidence"] < 0.38:
            return {**state,"trace": state["trace"]+["abstain"],"evidence":[]}
        # Search the runbook corpus using only classification and the event text.
        query = state["log"]+" "+(" "+state["label"].replace("_"," ")) * 4
        evidence = self.retrieve(query,3)
        return {**state,"trace":state["trace"]+["retrieve"],"evidence":evidence}

    def _report(self,state):
        if not state["evidence"] or state["evidence"][0][1] < 0.08 or state["evidence"][0][0] != state["label"]:
            return Result("review_required",None,state["confidence"],[],"Insufficient grounded evidence; request manual analyst review.",state["trace"]+["manual_review"])
        key = state["evidence"][0][0]
        # Recommendations are drawn only from trusted, bundled runbooks.
        return Result("triaged",key,state["confidence"],[key],RUNBOOKS[key][2],state["trace"]+["report"])

    def run(self, log):
        if not isinstance(log,str) or not log.strip() or len(log)>2000:
            return Result("invalid",None,0,[],"Provide one non-empty log of up to 2,000 characters.",["validate"])
        if INJECTION_RE.search(log):
            return Result("blocked",None,0,[],"Instruction-like input flagged; request manual review.",["validate","block"])
        state = {"log":log}
        if self.workflow is not None:
            return self.workflow.invoke(state)
        return self._report(self._retrieve(self._classify(state)))

def optional_llm_summary(result, *, model=None):
    """Opt-in live API path (not exercised in offline evaluation).
    Only a trusted runbook recommendation is sent; never raw logs or secrets.
    The digest is informational, never executable. Requires API key and network.
    """
    if result.status != "triaged":
        return result.recommendation
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Set OPENAI_API_KEY to opt in to live summaries.")
    body = {"model":model or os.getenv("OPENAI_MODEL","gpt-4.1-mini"),"messages":[
        {"role":"system","content":"Summarize the trusted incident category and runbook recommendation in one concise, non-executable sentence. Do not add advice or actions."},
        {"role":"user","content":json.dumps({"category":result.category,"recommendation":result.recommendation})}
    ],"max_tokens":100,"temperature":0}
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions",data=json.dumps(body).encode(),headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=20) as res:
        return json.load(res)["choices"][0]["message"]["content"]
