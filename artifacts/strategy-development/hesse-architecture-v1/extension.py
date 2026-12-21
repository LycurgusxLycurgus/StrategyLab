from economics import *
from statistics import median
import os
os.chdir(ROOT)
build='XLK XLF XLY XLP EWJ EWG IEF LQD'.split()
reserve='XLU XLV EWA EWC'.split()
refs='SPY RSP EFA EEM SHY AGG'.split()
cells=['HH','IH','HI','II','BH','BI']
policies=['HH','IH','HI','II','A08','D','R','C']
def source(s):
    def r(sym):return np.diff(np.log(Series(sym,'dev').a['c'][:500]))
    z=r(s)
    scores={a:float(np.corrcoef(z,r(a))[0,1]) for a in refs}
    save('results/'+s+'_sources.json',scores)
    return sorted(refs,key=lambda k:-scores[k])[:2]
def join(s,p,r):
    b=Series(s,p);x=Series(r,p);assert b.time==x.time
    i=500 if p=='dev' else 0
    with open(b.file) as f:rows=list(csv.DictReader(f))[i:]
    for j,y in enumerate(rows,i):
        y.update(ref=x.a['c'][j],rop=x.a['o'][j])
    b.file=Path('joined')/f'{s}_{p}_{r}.csv';table(b.file,rows)
    b.a.update(ref=x.a['c'],rop=x.a['o'])
    for k in b.a:b.a[k]=b.a[k][i:]
    b.time=b.time[i:];b.N-=i
    for k in ('gap','q','end_day','dd'):setattr(b,k,getattr(b,k)[i:])
    return b
def rules(cell):
    c,o=('c','o') if cell[0]=='H' else ('(c/ref)','(o/rop)')
    daily=f'({c}/lag({c},1)-1)'
    session=f'({c}/{o}-1)'
    gap=f'({o}/lag({c},1)-1)'
    drop=f'({daily} < -lag(std({daily},20),1))'
    up=f'({c}>lag(high({c},20),1))'
    busy='(v>lag(mean(v,20),1))'
    pairs=[
     (drop,f'({daily}<0) & ~{drop}',3),
     (up,f'({daily}>0) & ~{up}',5),
     (f'({daily}<0) & {busy}',f'({daily}<0) & ~{busy}',2)]
    if cell[1]=='I':
        pairs=[
        (f'{drop} & ({session}<{gap})',f'{drop} & ({session}>={gap})',3),
        (f'{up} & ({session}>0)',f'{up} & ({session}<=0)',5),
        (f'({daily}<0) & {busy} & ({session}>0)',f'({daily}<0) & {busy} & ({session}<=0)',2)]
    for j,(sig,rival,hold) in enumerate(pairs):
        yield dict(id=str(j),signal=sig,rival=rival,hold=hold,lane=cell[0],method=cell[1])
fresh="XLB XLI XLE EWH EWS EWU TIP VNQ".split()
def discover(s):
    def profile(k):return np.diff(np.log(Series(k,'dev').a['c'][:500]))
    y=profile(s);ss=[]
    for k in refs+build+reserve:
        x=profile(k)
        beta=np.cov(y[:249],x[:249])[0,1]/np.var(x[:249],ddof=1)
        err=np.std(y[250:]-beta*x[250:])
        ss.append(dict(s=s,peer=k,beta=beta,error=err,unhedged=np.std(y[250:])))
    table('results/'+s+'_research.csv',ss)
    return min(ss,key=lambda a:a['error'])
def run(s,p):
    r=source(s);bs=[join(s,p,t) for t in r]
    data={};metrics=[];orders=[]
    z=discover(s);peer=z['peer'];custom=join(s,p,z['peer'])
    for name in ('ref','rop'):custom.a[name]=custom.a[name]**z['beta']
    with custom.file.open() as f:rows=list(csv.DictReader(f))
    custom.file=Path('joined')/f'{s}_{p}_new.csv'
    for i,row in enumerate(rows):
        for name in ('ref','rop'):row[name]=custom.a[name][i]
    table(custom.file,rows)
    for cell in cells+['NH','NI']:
        b=custom if cell.startswith('N') else bs[int(cell[0]=='B')]
        for rule in rules(cell):
            a,mm,t=candidate(b,cell,rule)
            v,z,rv,_=mm;tr=[y for y in t if y['id']==a['id'] and y['cost']=='stress']
            capacity=max([y['qty']/b.a['v'][y[k]] for y in tr for k in ('entry','exit')]+[0])
            if capacity>.01:a['fails'].append('capacity')
            halves=[[y['net'] for y in tr if (y['entry']<b.N//2)==flag] for flag in [True,False]]
            risk=min([sum(q)/len(q) if q else -1e6 for q in halves]+[z['minus_best']/max(1,len(tr)),v['vs_rival']*rule['hold']])/rule['hold']
            viable=v['trades']>=20 and rv['trades']>=20 and v['months']>=8 and capacity<=.01 and v['shifts']>0
            a.update(cell=cell,symbol=s,period=p,ref=peer if cell[0]=='N' else s if cell[0]=='H' else r[int(cell[0]=='B')],dd=v['adverse_dd_pct'],pf=v['pf'],sharpe=v['sharpe'],rivalN=rv['trades'],viable=bool(viable),gross=v['gross'],avg=v['expectancy'],cap=capacity,robust=risk,ci=v['ci_low'])
            data[a['id']]=a;metrics+=mm;orders+=t
    tag='results/'+s+'_'+p
    table(tag+'_fills.csv',orders);table(tag+'_metrics.csv',metrics);save(tag+'.json',data)
    print(s,p,'complete',flush=True)
def get(s,p):return read('results/'+s+'_'+p+'.json')
def local(s):
    d=get(s,'dev');out={p:[] for p in policies[:-1]};paths=[]
    for j in range(3):
        z={x:d[x+'_'+str(j)] for x in cells}
        for k in cells[:4]:out[k].append(z[k]['id'])
        def best(key,choices):
            return max(choices,key=lambda c:(z[c]['viable'],z[c][key]))
        out['A08'].append(z[best('adaptive',cells[:4])]['id'])
        out['R'].append(z[best('robust',cells)]['id'])
        h=z['HH'];failure=not h['viable'] or h['gross_vs_schedule']<=0
        order=['HH']+(['HI','IH'] if failure else ['IH','HI'])+['II','BH','BI']
        picked='HH';path=[]
        for c in order:
            a=z[c];prev=z[picked];path.append(c)
            if a['viable'] and (not prev['viable'] or (a['stress']>prev['stress'] and a['avg']>prev['avg'])):picked=c
            if len(path)>=3 and z[picked]['robust']>0 and z[picked]['stress']>0:break
        out['D'].append(z[picked]['id'])
        paths.append(dict(s=s,family=j,reason='support_or_effect' if failure else 'isolate_source',path='>'.join(path),picked=picked,screened=len(path)))
    return out,paths
def choose(s):
    out,t=local(s);out['C']=[]
    peers=[x for x in build if x!=s]
    docs={x:get(x,'dev') for x in peers}
    for j in range(3):
        def score(c):
            rr=[docs[x][c+'_'+str(j)] for x in peers]
            return median([q['adaptive'] if q['viable'] else -1e6 for q in rr])
        out['C'].append(max(cells,key=score)+'_'+str(j))
    save('results/'+s+'_pick.json',out);table('results/'+s+'_path.csv',t)
def pass2(d,v):
    return d['viable'] and d['signal'] in ('SUPPORTED_SIGNAL','PROMISING_COMPONENT') and not v['fails']
def assess(lst):
    pool={k:[] for k in policies};ids=set()
    for s in lst:
        d,v=get(s,'dev'),get(s,'val')
        for k,choices in read('results/'+s+'_pick.json').items():
            for key in choices:
                ok=pass2(d[key],v[key]);pool[k].append((ok,v[key]['stress']))
                if ok:ids.add(s+':'+v[key]['hash'])
    scores={k:[sum(q[0] for q in vals),median([q[1] for q in vals])] for k,vals in pool.items()}
    return dict(scores=scores,leader=max(policies,key=lambda k:scores[k]),tests=sorted(ids))

def gate(s):
    choose(s)
    q=read('results/'+s+'_pick.json');d=get(s,'dev');paths=[]
    for name in ['K','Kplus','NH','NI']:
        picks=[]
        for j in range(3):
            def score(c):return d[c+'_'+str(j)]
            now='HH'
            if name in ['NH','NI']:now=name
            else:
                order=['IH','HI'] if j==1 else ['HI','IH']
                if name=='Kplus':order+=['NH']
                for nxt in order+(['NI'] if name=='Kplus' and now=='NH' else []):
                    if now!='HH':break
                    a=score(now);b=score(nxt)
                    accept=b['viable'] and b['stress']>a['stress'] and b['avg']>a['avg'] and b['robust']>a['robust']
                    paths.append(dict(market=s,family=j,policy=name,parent=now,test=nxt,accepted=accept,increment=b['stress']-a['stress']))
                    if accept:now=nxt
                if now!='HH':
                    nxt={'HI':'II','IH':'II','NH':'NI'}[now];a=score(now);b=score(nxt)
                    accept=b['viable'] and b['stress']>a['stress'] and b['avg']>a['avg'] and b['robust']>a['robust']
                    paths.append(dict(market=s,family=j,policy=name,parent=now,test=nxt,accepted=accept,increment=b['stress']-a['stress']))
                    if accept:now=nxt
            picks.append(now+'_'+str(j))
        q[name]=picks
    save('results/'+s+'_final.json',q);table('results/'+s+'_decisions.csv',paths)
def shortlist():
    result=[]
    for s in fresh:
        d=get(s,'dev');v=get(s,'val')
        for k in sorted(set(sum(read('results/'+s+'_final.json').values(),[]))):
            if pass2(d[k],v[k]):result.append(s+':'+k)
    save('extension_seal.json',dict(eligible=result))
    print(result)
if __name__=='__main__':
    for f,h in read('extension_lock.json').items():assert sha(f)==h
    if sys.argv[1]=='seal':shortlist()
    for s in sys.argv[2:]:
        if sys.argv[1]=='next':run(s,'dev');gate(s);run(s,'val')
        else:assert Path('extension_seal.json').exists();run(s,'confirm')