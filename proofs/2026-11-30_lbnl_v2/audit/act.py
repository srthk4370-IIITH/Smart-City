import csv,json,math,collections,sys,os
C='C:/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl/ext/csv/ORNL_RTU/'
W='C:/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl_v2/ext/work/sets/B.jsonl'
f2c=lambda f:(f-32)*5/9
def fv(x):
    try: v=float(x); return v if math.isfinite(v) else None
    except: return None
def stats(fn,h0,h1):
    a=collections.defaultdict(list)
    for r in csv.DictReader(open(C+fn)):
        h=int(r['Datetime'][11:13])
        if h0<=h<h1:
            for k in ('RTU_OA_TEMP','RTU_OA_DMPR_DM','RTU_MA_TEMP','RTU_SA_TEMP','RTU_RA_TEMP'):
                v=fv(r[k]); 
                if v is not None: a[k].append(v)
    m=lambda k:round(sum(a[k])/len(a[k]),1) if a[k] else None
    return dict(oat=round(f2c(m('RTU_OA_TEMP')),1) if m('RTU_OA_TEMP') is not None else None,dm=m('RTU_OA_DMPR_DM'),mat=round(f2c(m('RTU_MA_TEMP')),1) if m('RTU_MA_TEMP') else None,sat=round(f2c(m('RTU_SA_TEMP')),1) if m('RTU_SA_TEMP') else None)
seen=set()
for l in open(W):
    c=json.loads(l)
    if c['source']!='ornl': continue
    h=int(c.get('end_ist','x 14:00')[11:13]) if 'end_ist' in c else (c['end']+19800)//3600%24
    key=(c['scenario'],h)
    if key in seen: continue
    seen.add(key)
    s=stats(c['scenario']+'.csv',h-1,h); e=stats('ERTU_'+c['season']+'.csv',h-1,h)
    print(c['scenario'],h,c['fault_visible'],'F',s,'E',e)
