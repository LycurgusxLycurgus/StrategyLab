from engine import *
def trial(b,name,signal,hold,oracle=True):
    d=decide(b,signal,hold);e=d+b.delay;x=e+hold
    result=[];orders=[];m=len(d);traces=[]
    assert m<2 or np.all(d[1:]>=x[:-1])
    seed=int(hashlib.sha256((b.key+signal+str(hold)).encode()).hexdigest()[:8],16)
    for stress in (False,True):
        q,gross,fees,impact,div,net=b.prices(d,e,x,stress)
        totals=list(zip(d,e,x,q,gross,fees,impact,div,net))
        if oracle:
            expected=independent.replay(b.file,signal,hold,stress)
            assert len(expected)==m and np.allclose(totals,expected,atol=1e-6,rtol=0),(b.key,name,stress,len(expected),m)
        gap=b.gap[x]!=b.gap[d-64]
        for i,(a,j,k,u,g,f,imp,dv,p) in enumerate(totals):
            orders.append(dict(series=b.key,id=name,cost='stress' if stress else 'base',signal=a,entry=j,exit=k,bar_start=b.time[a],buy_time=b.time[j],sell_time=b.time[k],qty=u,buy=b.a['o'][j],sell=b.a['o'][k],price_pnl=g,fees=f,impact=imp,dividends=dv,net=p,gap=int(gap[i])))
        wins=net[net>0];loss=net[net<0]
        adv,dd,recover,sh,tail=equity(b,e,x,q,net,stress)
        l,h,place,pv,gp=uncertainty(b,d,net,hold,seed,stress)
        active=len(set(b.time[i][:7] for i in e))
        def avg(v):return v.mean() if len(v) else 0.
        net1=net[e<b.N//2].sum();net2=net[e>=b.N//2].sum()
        pf=wins.sum()/(-loss.sum()) if len(loss) else None
        facts=dict(series=b.key,shifts=b.shifts if m else 0,id=name,scenario='stress' if stress else 'base',seed=seed,trades=m,nonoverlap=m,months=active,hold=hold,capital=b.base,
                   gross=gross.sum()+div.sum(),distributions=div.sum(),fees=fees.sum(),impact=impact.sum(),net=net.sum(),return_pct=100*net.sum()/b.base,
                   expectancy=avg(net),per_bar=avg(net)/hold,win_pct=len(wins)*100/max(1,m),pf=pf,avg_win=avg(wins),avg_loss=avg(loss),best=max(net,default=0.),worst=min(net,default=0.),
                   turnover_x=np.sum(q*(b.a['o'][e]+b.a['o'][x]))/b.base,exposure_pct=100*(x-e).sum()/b.N,sharpe=sh,dd_pct=dd,adverse_dd_pct=adv,recovery_bars=recover,tail5_pct=tail,
                   gap_trades=gap.sum(),gap_free_pnl=net[~gap].sum(),ci_low=l,ci_high=h,placebo=place,gross_placebo=gp,timing_p=pv,first=net1,second=net2,minus_best=net.sum()-max(net,default=0.),
                   hash=hashlib.sha256(d.astype('<i8').tobytes()+str(hold).encode()).hexdigest(),reproduced=oracle)
        result.append(facts)
    return result,orders
def candidate(b,origin,a,oracle=True):
    code=origin+'_'+a['id'];hold=a['hold']
    r,t=trial(b,code,a['signal'],hold,oracle);v,u=trial(b,code+'_rival',a['rival'],hold,oracle)
    s,z=r
    assert not s['trades'] or s['hash']!=v[0]['hash'],code
    for row in r+v:row.update(lane=a['lane'],method=a['method'],arm=origin)
    for row,comp in zip(r,v):
        row.update(vs_rival=row['per_bar']-comp['per_bar'],vs_placebo=row['expectancy']-row['placebo'])
    for row in v:row.update(vs_rival=None,vs_placebo=row['expectancy']-row['placebo'])
    tests=dict(count=s['trades']>=20 and s['months']>=8,positive=s['net']>=250 and s['expectancy']>0,
               pf=(s['pf'] is None or s['pf']>=1.15),stress=z['net']>0,drawdown=s['adverse_dd_pct']<=8 and z['adverse_dd_pct']<=8,
               stable=min(s['first'],s['second'])>0,concentration=s['minus_best']>0,gaps=s['gap_free_pnl']>0,
               rival=s['vs_rival']>0 and v[0]['trades']>=20,placebo=s['vs_placebo']>0,uncertainty=s['ci_low']>0,timing=s['timing_p']<=.05)
    screen='INCONCLUSIVE'
    if tests['count']:
        if s['net']>0 and tests['placebo']:
            screen='SUPPORTED_SIGNAL' if tests['rival'] and tests['uncertainty'] and tests['timing'] else 'PROMISING_COMPONENT'
        elif s['ci_high']<0:screen='NO_USEFUL_NET_EFFECT'
    assessment={'id':code,'arm':origin,'lane':a['lane'],'method':a['method'],'signal':screen,'fails':[k for k,vv in tests.items() if not vv],
        'net':s['net'],'stress':z['net'],'N':s['trades'],'hash':s['hash'],'hold':hold,'gross_vs_schedule':(s['gross']/max(1,s['trades'])-s['gross_placebo'])/hold,
        'net_vs_rival':s['vs_rival'],'adversarial':min(z['first'],z['second'],z['minus_best'])/(max(1,s['trades'])*hold),
        'adaptive':min(s['expectancy'],z['expectancy'],s['vs_placebo'])/hold,'timing_p':s['timing_p']}
    return assessment,r+v,t+u
def passive(b):
    d=np.array([64]);e=d+b.delay;x=np.array([b.N-1])
    q,g,f,i,dv,n=b.prices(d,e,x)
    a,dd,rec,sh,tail=equity(b,e,x,q,n,False)
    return dict(symbol=b.symbol,series=b.key,shares=q[0],gross=g[0]+dv[0],net=n[0],return_pct=n[0]*.001,adverse_dd_pct=a,dd_pct=dd,sharpe=sh)
