from cycle import *
import sys
def panel(s,p):
    return {q['id']:q for i in range(1,6) for q in read(f'results/{s}_{p}{i}.json')}
def metric(s,p,q):
    with open(f"results/{s}_{p}{q['cycle']}_metrics.csv") as f:
        return next(r for r in csv.DictReader(f) if r['id']==q['id'] and r['scenario']=='base')
def near(q):
    return (q['blocked']==['mean'] and 1.5<=q['avg']<=2 or
            q['blocked']==['pf'] and 1.07<=q['pf']<1.1 or
            q['blocked']==['rival'] and -1<=q['net_vs_rival']<=0 and q['net']>0)
def pre(s):
    d,v=panel(s,'dev'),panel(s,'val')
    assert len(d)==len(v)==15
    review=[];eligible=[];reserve=[]
    for k,q in v.items():
        if not d[k]['devpass'] or q['blocked'] and not near(q):continue
        r=metric(s,'val',q)
        if float(r['best'])>q['net']*.5:review.append(k)
        elif q['blocked']:reserve.append(k)
        else:eligible.append(k)
    def best(ks):return max(ks,key=lambda k:min(d[k]['score'],v[k]['score']),default=None)
    a={}
    for i in range(1,6):
        a['only'+str(i)]=best([k for k in eligible if v[k]['cycle']==i])
        a['rank'+str(i)]=best([k for k in eligible if v[k]['cycle']<=i])
    a['first']=next((a['only'+str(i)] for i in range(1,6) if a['only'+str(i)]),None)
    return dict(a,veto=review,review=reserve,eligible=eligible)
def check(file):
    for f,h in read(file).items():assert sha(f)==h,f
if __name__=='__main__':
    check('baseline.json')
    if sys.argv[1]=='plan':
        save('locked.json',{str(f):sha(f) for f in [Path('baseline.json'),Path('decision.py'),Path('research/feedback.csv'),*sorted(Path('research').glob('*5.json'))]})
    else:
        check('locked.json')
        a={s:pre(s) for s in markets}
        counts=[sum(bool(a[s]['rank'+str(i)]) for s in markets[:16]) for i in range(1,6)]
        stop=next((i for i,n in enumerate(counts,1) if n>=.6*16),5)
        for s,t in a.items():
            t['stop']=t['rank'+str(stop)]
            print(s,t['first'],t['stop'],t['rank5'],t['veto'],t['review'])
        save('shortlist.json',dict(stop=stop,counts=counts,picks=a))
        print(stop,counts)