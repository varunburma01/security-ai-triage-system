from dataclasses import asdict
import argparse,json
from agent import LogTriageAgent, optional_llm_summary
p=argparse.ArgumentParser(description="Offline read-only log triage prototype")
p.add_argument("log")
p.add_argument("--live-summary",action="store_true",help="Opt in to an external LLM call with trusted runbook text only")
args=p.parse_args()
result=LogTriageAgent().run(args.log)
data=asdict(result)
if args.live_summary:
    data["llm_summary"]=optional_llm_summary(result)
print(json.dumps(data,indent=2))
