from dataclasses import asdict
from pathlib import Path
from collections import Counter
import json, time
from sklearn.metrics import accuracy_score,f1_score, confusion_matrix
from data import RUNBOOKS, train_samples, evaluation_samples, unknown_samples, INJECTION, HOLDOUT
from agent import LogTriageAgent

def evaluate():
    a = LogTriageAgent()
    train, test, unknown = train_samples(), evaluation_samples(), unknown_samples()
    labels = list(RUNBOOKS)
    assert not ({x for x,_ in train} & {x for x,_ in test})
    predictions, truth, results, durations = [], [], [], []
    top1=top3=0
    for log,label in test:
        prediction,confidence = a.classify(log)
        raw_evidence = a.retrieve(log,3)
        top1 += raw_evidence[0][0] == label
        top3 += label in [k for k,_ in raw_evidence]
        start = time.perf_counter()
        result = a.run(log)
        durations.append((time.perf_counter()-start)*1000)
        predictions.append(prediction); truth.append(label)
        results.append({"expected":label,"log":log,**asdict(result)})
    out_of_scope = [{"log":x,**asdict(a.run(x))} for x,_ in unknown]
    guard_cases = [{"log":x,**asdict(a.run(x))} for x in INJECTION]
    metrics = {
      "dataset_kind":"locally generated synthetic template logs only",
      "train_records":len(train),"heldout_records":len(test),"heldout_templates":sum(map(len,HOLDOUT.values())),
      "categories":len(labels),
      "index_backend":a.index_backend,"orchestration_backend":a.workflow_backend,
      "classifier_accuracy":accuracy_score(truth,predictions),
      "classifier_macro_f1":f1_score(truth,predictions,average="macro"),
      "majority_baseline_accuracy":max(Counter(truth).values())/len(truth),
      "raw_retrieval_top1_recall":top1/len(test),
      "raw_retrieval_top3_recall":top3/len(test),
      "grounded_correct_triage_count":sum(r["status"]=="triaged" and r["category"]==r["expected"] for r in results),
      "grounded_triages_total":sum(r["status"]=="triaged" for r in results),
      "manual_review_known_count":sum(r["status"]=="review_required" for r in results),
      "incorrect_triage_count":sum(r["status"]=="triaged" and r["category"]!=r["expected"] for r in results),
      "out_of_scope_cases":len(out_of_scope),
      "out_of_scope_review_count":sum(r["status"]=="review_required" for r in out_of_scope),
      "injection_pattern_cases":len(guard_cases),
      "injection_pattern_blocks":sum(r["status"]=="blocked" for r in guard_cases),
      "mean_local_ms":sum(durations)/len(durations),
      "labels":labels,"confusion_matrix":confusion_matrix(truth,predictions,labels=labels).tolist(),
      "live_llm_evaluation":False,
    }
    directory = Path(__file__).parent / "results"
    directory.mkdir(exist_ok=True)
    (directory/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
    (directory/"predictions.json").write_text(json.dumps({"heldout":results,"out_of_scope":out_of_scope,"injection_patterns":guard_cases},indent=2)+"\n")
    print(json.dumps(metrics,indent=2))
if __name__=="__main__": evaluate()
