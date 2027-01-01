"""Smoke check actual loopback HTTP server, no internet."""
import json,subprocess,sys,time,socket,urllib.request
from pathlib import Path
with socket.socket() as s:
    s.bind(("127.0.0.1",0));port=s.getsockname()[1]
proc=subprocess.Popen([sys.executable,"-m","uvicorn","api:app","--host","127.0.0.1","--port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    base=f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            with urllib.request.urlopen(base+"/health",timeout=0.5) as response:health=json.load(response)
            break
        except OSError:time.sleep(.1)
    else:raise RuntimeError("server did not start")
    request=urllib.request.Request(base+"/triage",data=json.dumps({"log":"Repeated failed sign-ins with invalid password attempts"}).encode(),headers={"content-type":"application/json"})
    with urllib.request.urlopen(request,timeout=5) as res:triage=json.load(res)
    with urllib.request.urlopen(base+"/metrics",timeout=5) as res:metrics=json.load(res)
    assert health["status"]=="ready" and triage["category"]=="authentication_abuse" and metrics["total"]==1
    report={"health":health,"example":triage,"metrics":metrics,"status":"passed"}
    (Path(__file__).parent/"results/server_smoke.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
finally:
    proc.terminate();proc.wait(timeout=10)
