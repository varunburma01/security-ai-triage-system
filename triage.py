import json
import logging
import time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score
from fastapi import FastAPI
from pydantic import BaseModel, Field

GUIDANCE = {
    "authentication": ("login password identity account sign-in", "Review failed login events and verify identity."),
    "malware": ("malware quarantine endpoint antivirus", "Isolate the affected endpoint and escalate to security."),
    "phishing": ("email sender suspicious link attachment", "Report the suspicious message and verify sender."),
    "network": ("network firewall traffic connection", "Review unusual network traffic and firewall alerts."),
    "access": ("permission privilege role authorization", "Review access permissions and least privilege."),
    "data": ("file exposure sensitive storage", "Assess potential data exposure and notify the data owner."),
    "availability": ("service outage unavailable timeout", "Check service health and incident response."),
    "configuration": ("configuration patch policy setting", "Review configuration baseline and patch status."),
}

def dataset(seed=42):
    rng = np.random.default_rng(seed)
    rows, labels = [], []
    for label, (keywords, _) in GUIDANCE.items():
        terms = keywords.split()
        for _ in range(100):
            chosen = rng.choice(terms, size=2, replace=False)
            rows.append(f"{' '.join(chosen)} event severity {rng.integers(1,5)} host {rng.integers(1,40)}")
            labels.append(label)
    return train_test_split(rows, labels, test_size=160, stratify=labels, random_state=seed)

class Triage:
    def __init__(self):
        x_train, self.x_test, y_train, self.y_test = dataset()
        self.vectorizer = TfidfVectorizer(ngram_range=(1,2))
        self.model = LogisticRegression(max_iter=1000).fit(self.vectorizer.fit_transform(x_train), y_train)
        self.labels = list(GUIDANCE)
        self.docs = self.vectorizer.transform([GUIDANCE[k][0] for k in self.labels]).toarray().astype("float32")
    def retrieve(self, text, k=3):
        q = self.vectorizer.transform([text]).toarray().astype("float32")
        try:
            import faiss
            index = faiss.IndexFlatIP(self.docs.shape[1])
            index.add(self.docs)
            _, ids = index.search(q, k)
            ix = ids[0]
        except ImportError:
            ix = np.argsort(-(q @ self.docs.T)[0])[:k]
        return [{"category": self.labels[i], "guidance": GUIDANCE[self.labels[i]][1]} for i in ix]
    def classify(self, text):
        x = self.vectorizer.transform([text])
        return str(self.model.predict(x)[0])
    def evaluate(self):
        pred = self.model.predict(self.vectorizer.transform(self.x_test))
        recall = np.mean([label in [v["category"] for v in self.retrieve(text)] for text,label in zip(self.x_test,self.y_test)])
        return {"test_count":len(pred),"accuracy":float(accuracy_score(self.y_test,pred)),
                "macro_f1":float(f1_score(self.y_test,pred,average="macro")),"category_recall_at_3":float(recall)}

engine = Triage()
app = FastAPI(title="Defensive Security Triage Demo")
class Event(BaseModel):
    text: str = Field(min_length=3,max_length=1000)
@app.get("/health")
def health():
    return {"status":"ok"}
@app.post("/triage")
def triage(event:Event):
    start=time.perf_counter()
    result={"category":engine.classify(event.text),"guidance":engine.retrieve(event.text)}
    logging.getLogger(__name__).info("triage processed in %.3f ms",(time.perf_counter()-start)*1000)
    return result
if __name__=="__main__":
    print(json.dumps(engine.evaluate(), indent=2))
