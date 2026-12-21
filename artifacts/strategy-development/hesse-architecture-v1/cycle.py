from extension import *
groups=dict(stock='QCOM AMZN ORCL TXN BAC GS AXP USB NKE LOW TGT COST MRK PFE ABT BMY BA HON DE UPS COP SLB OXY VLO')
markets=' '.join(groups.values()).split()
def group(s):return next(k for k,t in groups.items() if s in t.split())
def fixed(s,i):
    if i==1:return [dict(a,peer='beta',parent='NI') for a in rules('NI')]
    if i==2:return [dict(list(rules(k))[j],peer=('second' if j==1 else 'SELF'),parent='C') for j,k in enumerate(['HI','BH','HI'])]
    if i==5:return read("research/"+["tech","consumer","industry"][markets.index(s)//8]+"5.json")["candidates"]
    return read('research/'+group(s)+str(i)+'.json')['candidates']
def batch(s,p,i):
    doc=fixed(s,i);assert len(doc)==3
    data=[];ms=[];tr=[];cache={}
    for a in doc:
        name=a['peer']
        if name not in cache:
            peer=name
            if name=='SELF':peer=s
            elif name=='second':peer=source(s)[1]
            elif name=='beta':
                z=discover(s);peer=z['peer']
            b=join(s,p,peer)
            if name=='beta':
                for col in ['ref','rop']:b.a[col]=b.a[col]**z['beta']
                with open(b.file) as f:rr=list(csv.DictReader(f))
                for j,r in enumerate(rr):
                    for col in ['ref','rop']:r[col]=b.a[col][j]
                b.file=Path('joined')/f'{s}_{p}_new.csv';table(b.file,rr)
            cache[name]=b,peer
        b,peer=cache[name]
        t,m,ts=candidate(b,str(i),dict(a,lane=name,method=str(i)))
        v,u,r,_=m
        cap=max([x['qty']/b.a['v'][x[k]] for x in ts if x['id']==t['id'] and x['cost']=='base' for k in ('entry','exit')]+[0])
        viable=v['trades']>=30 and v['months']>=12 and r['trades']>=20 and cap<=.01 and v['shifts']>0
        tests=dict(coverage=viable,mean=v['expectancy']>2,stress=u['net']>0,pf=v['pf']==None or v['pf']>=1.10,top=v['minus_best']>0,risk=max(v['adverse_dd_pct'],u['adverse_dd_pct'])<=8,clock=v['vs_placebo']>0,rival=v['vs_rival']>0)
        t.update(symbol=s,cycle=i,part=p,peer=peer,cap=cap,avg=v['expectancy'],rivalN=r['trades'],gross=v['gross'],dd=v['adverse_dd_pct'],pf=v['pf'],lo=v['ci_low'],hi=v['ci_high'],sharpe=v['sharpe'],viable=bool(viable),devpass=bool(viable and v['net']>0 and v['vs_placebo']>0),score=u['per_bar'],blocked=[k for k,g in tests.items() if not g])
        data.append(t);ms+=m;tr+=ts
    assert len({q['id'] for q in data})==3
    tag='results/'+s+'_'+p+str(i)
    save(tag+'.json',data);table(tag+'_metrics.csv',ms)
    if tr:table(tag+'_fills.csv',tr)
    if p=='dev':
        save('research/'+s+str(i)+'.json',[dict(rule=a,**t) for a,t in zip(doc,data)])
def logs(s,p):return {q['id']:q for i in range(1,5) for q in read('results/'+s+'_'+p+str(i)+'.json')}
def select(s):
    d=logs(s,'dev');v=logs(s,'val')
    ok=[k for k in d if d[k]['devpass'] and not v[k]['blocked']]
    score=lambda k:min(d[k]['score'],v[k]['score'])
    def pick(keys):return max(keys,key=score,default=None)
    winners={str(i):pick([k for k in ok if d[k]['cycle']==i]) for i in range(1,5)}
    for i in range(2,5):winners['first'+str(i)]=next((winners[str(j)] for j in range(1,i+1) if winners[str(j)]),None)
    winners['rank']=pick(ok)
    winners['safe']=pick([k for k in ok if d[k]['stress']>0 and v[k]['lo']>0])
    winners['PF_shadow']=max(v,key=lambda k:v[k]['pf'] if v[k]['pf'] is not None else 0)
    return winners
def seal():
    a={s:select(s) for s in markets}
    return dict(picks=a,hashes={str(f):sha(f) for f in [*Path('research').glob('*.json'),*Path('results').glob('*_val?.json'),*Path('results').glob('*_dev?.json'),*Path('data').glob('*.json'),Path('cycle.py'),Path('plan.txt')]})
if __name__=='__main__':
    mode=sys.argv[1]
    for f,h in read('lock.json').items():assert sha(f)==h
    if mode=='seal':
        z=seal();save('seal.json',z);print([(s,q['rank']) for s,q in z['picks'].items()])
    if mode=='confirm':assert seal()==read('seal.json')
    for s in sys.argv[2:]:
        for i in ([1,2] if mode=='start' else [int(mode)] if mode.isdigit() else range(1,5)):batch(s,'dev' if mode=='start' or mode.isdigit() else mode,i)
        print(s,flush=True)