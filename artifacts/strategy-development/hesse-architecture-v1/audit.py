from decision import *
for x in ('baseline.json','locked.json'):check(x)
for f,h in read('seal.json')['files'].items():assert sha(f)==h
picks=read('shortlist.json')['picks']
methods=['only1','only2','only3','only4','only5','rank2','rank3','first','stop','rank5']
selected={(s,t[m]) for s,t in picks.items() for m in methods if t[m]}
stats=[]; detail=[]; raw=[]
for j,s in enumerate(markets):
    t=picks[s];assert pre(s)=={k:v for k,v in t.items() if k!='stop'}
    d,v,c=[panel(s,p) for p in ('dev','val','confirm')]
    for k,q in c.items():
        passed=not q['blocked']
        raw.append(dict(s=s,id=k,cycle=q['cycle'],dev=d[k]['devpass'],admitted=k in t['eligible'],confirmed=passed,both=k in t['eligible'] and passed,net=q['net'],stress=q['stress'],blocks=' '.join(q['blocked'])))
        if (s,k) not in selected and k not in t['veto']:continue
        with open(f"results/{s}_confirm{q['cycle']}_fills.csv") as f:
            ts=[r for r in csv.DictReader(f) if r['id']==k and r['cost']=='base']
        assert len(ts)==q['N']
        H=q['hold'];curve=Series(s,'confirm').all_net(H)[0]
        dates=np.array([int(r['signal']) for r in ts],int)
        a=(dates[None,:]-64+np.arange(1,len(curve))[:,None])%len(curve)
        b=a[np.all(np.diff(np.sort(a,axis=1),axis=1)>=H+1,axis=1)]
        p=(1+int((curve[b].mean(axis=1)>=q['avg']).sum()))/(1+len(b)) if len(ts) else 1
        detail.append(dict(s=s,id=k,stop=t['stop']==k,veto=k in t['veto'],N=q['N'],net=q['net'],stress=q['stress'],pf=q['pf'],dd=q['dd'],lo=q['lo'],p=p,places=len(b)+1,strong=passed and q['lo']>0 and p<=.05/len(selected) and k not in t['veto'],blocks=' '.join(q['blocked'])))
    for m in methods:
        q=c.get(t[m],{})
        stats.append(dict(s=s,group=int(j>=16),method=m,k=t[m],hit=int(q.get('blocked')==[]),net=q.get('net',0),stress=q.get('stress',0),dd=q.get('dd',0)))
for file,rows in [('detail',detail),('raw',raw),('comparison',stats)]:table(file+'.csv',rows)
print('family',len(selected),'strong',sum(r['strong'] for r in detail))
for m in methods:
    print(m,end=' ')
    for g in [0,1,2]:
        u=[r for r in stats if r['method']==m and (g==2 or r['group']==g)]
        print(sum(bool(r['k']) for r in u),sum(r['hit'] for r in u),*(round(np.mean([r[k] for r in u])) for k in ['net','stress']),round(max(r['dd'] for r in u),2),end=' | ')
    print()
for i in range(1,6):print(i,*[sum(x[k] for x in raw if x['cycle']==i) for k in ['dev','admitted','confirmed','both']])
for r in detail:
    if r['stop'] or r['veto']:print(r['s'],r['id'],'x' if r['veto'] else '+',r['N'],round(r['net']),round(r['stress']),round(r['dd'],2),round(r['p'],4),r['blocks'])