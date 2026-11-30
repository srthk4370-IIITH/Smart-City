import board_run as B, json, time
V={("SR-AQ-KH03-03","temp"):40,("AQ-KN00-00","pm25"):250,("AQ-KN00-00","pm10"):450,("WM-WD-KH98-00","ph"):9.8,("EM-CR-SB00-00","pf"):0.55,
   ("WE-VN04-00","temp"):47,("WE-VN04-00","rh"):99,("WE-VN04-00","wind"):22,("SR-EM-KH04-01","power_kw"):18,("EM-CR-SB00-00","power_kw"):1900,
   ("WM-WF-KH98-40","flow"):38,("WM-WD-KH98-00","tds"):990}
t0=B.req("/api/rules")[1]["trigger"]
print(B.req("/api/rules",{"trigger":dict(t0,fast_cooldown=1,fast_readings=1,abnormal_of_window=2)})[0])
try:
    before=set(B.ids())
    for k in range(2):
        b=B.push_now(V); print(time.strftime("%X"),'pushed',k); B.wait_bucket(b); time.sleep(15)
    time.sleep(120)
    new=[x for x in B.ids() if x not in before]
    for x in new:
        d=B.req('/api/incidents/'+x)[1]
        print(x,d.get('state'),[ (s['node'],s['metric'],s.get('context')) for s in d.get('sensors') or []])
finally:
    print('restore',B.req("/api/rules",{"trigger":t0})[0])
