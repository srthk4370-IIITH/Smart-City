import json,urllib.request,time,subprocess
A="C:/Users/hp/Desktop/qidk/Code/platform-tools/adb.exe"
def rq(p,b=None):
    d=json.dumps(b).encode() if b is not None else None
    r=urllib.request.Request("http://127.0.0.1:8000"+p,data=d,method="POST" if d else "GET",headers={"Content-Type":"application/json"} if d else {})
    try: return json.load(urllib.request.urlopen(r,timeout=30))
    except Exception as e: return str(e)
bd=int(subprocess.run([A,"shell","date +%s"],capture_output=True,text=True).stdout.strip()); off=int(subprocess.run([A,"shell","cat /data/local/tmp/smart_city_edge/state/clock_offset_s"],capture_output=True,text=True).stdout.strip())
now=bd+off; print("sim now",now, time.strftime("%F %T",time.gmtime(now+19800)), rq("/api/status")["sim_time"])
end=now//300*300
n0=len(rq("/api/incidents"))
rd=[]
for k in range(144):
    t=end-300*(143-k); v=450+ (k-100)*45 if k>100 else 450
    rd.append({"node":"SR-AQ-KH03-03","metric":"co2","value":float(v),"ts":t})
print(rq("/api/ingest",{"readings":rd}) if False else str(rq("/api/ingest",{"readings":rd}))[:300])
for i in range(12):
    time.sleep(5); l=rq("/api/incidents"); l=l if isinstance(l,list) else l["incidents"]; print(i,[ (x["id"],x["state"]) for x in l[:2]], rq("/api/status")["sim_time_ist"])
