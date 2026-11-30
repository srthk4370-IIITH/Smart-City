import json, urllib.request
B = "http://127.0.0.1:8000"
now = json.load(urllib.request.urlopen(B + "/api/status"))["now_unix"]
sens = json.load(urllib.request.urlopen(B + "/api/sensors"))["sensors"]
rows = [{"node": s["node"], "metric": s["metric"], "value": s["default"], "ts": now - k * 300} for s in sens for k in (2, 1, 0)]
r = urllib.request.Request(B + "/api/ingest", data=json.dumps({"readings": rows}).encode(), headers={"Content-Type": "application/json"})
from collections import Counter
print(len(rows), Counter(json.load(urllib.request.urlopen(r))["results"]))
