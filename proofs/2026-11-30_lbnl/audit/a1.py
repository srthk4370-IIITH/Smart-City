import json,collections as C,sys
W='ext/work/';R=W+'runs/lbnl/'
G={}
for s in 'BD':
    for l in open(W+'sets/%s.jsonl'%s): c=json.loads(l); G[c['id']]=c
recs=[json.loads(l) for l in open(R+'records.jsonl')]
F=[r for r in recs if G.get(r['id'],{}).get('set')=='B']
def go(r,a): return ((r['arms'].get(a) or {}).get('go') or {})
for a in ('full','cheap'):
    cm=C.Counter((G[r['id']]['gold']['label'],go(r,a).get('label')) for r in F)
    print(a,'LABEL',sorted(cm.items(),key=lambda x:-x[1])[:14])
    cs=C.Counter((G[r['id']]['gold']['severity'],go(r,a).get('severity')) for r in F)
    print(a,'SEV',sorted(cs.items(),key=lambda x:-x[1]))
# flagged keys / forced vs score
fl=C.Counter((G[r['id']]['family'],tuple(G[r['id']]['flagged']),G[r['id']]['forced_flag']) for r in F)
for k,v in sorted(fl.items()): print(v,k)
for ff in (True,False):
    xs=[r for r in F if G[r['id']]['forced_flag']==ff]
    print('forced',ff,len(xs),'sevOK',sum(go(r,'full').get('severity')==G[r['id']]['gold']['severity'] for r in xs),'notnormal',sum(go(r,'full').get('severity') not in (None,'normal') for r in xs))
