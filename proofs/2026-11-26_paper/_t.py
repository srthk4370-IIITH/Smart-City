import board_run as B, json, time, sys
over=json.loads(sys.argv[1]); rd=json.loads(sys.argv[2])
t0=B.req("/api/rules")[1]["trigger"]
print(B.req("/api/rules",{"trigger":dict(t0,**over)})[0])
try:
    t=B.wall()+1; before=set(B.ids())
    for r in rd: r["ts"]=t
    print(time.strftime("%X"),B.req("/api/ingest",{"readings":rd}))
    b=(t+299)//300*300
    while True:
        time.sleep(5); st=B.status(); new=[x for x in B.ids() if x not in before]
        if new or st.get('sim_time',0)>=b+40: break
    print('new',new,[B.req('/api/incidents/'+x)[1].get('sensors') for x in new])
finally:
    print('restore',B.req("/api/rules",{"trigger":t0})[0])
