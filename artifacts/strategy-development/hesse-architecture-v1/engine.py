"""Hesse offline fixed-rule OHLC adapter. Does not register an engine or submit orders."""
import numpy as np, math, ast, operator as op, hashlib, datetime as dt, csv, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[2]))
from app.btc_liquidity import Candle, Execution
import independent
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f): return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def save(f,obj):
    b=(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=lambda n:n.item())+'\n').encode()
    immutable(f,b)
def immutable(f,b):
    f=Path(f)
    if f.exists():assert f.read_bytes()==b,str(f)+' changed'
    else:f.write_bytes(b)
def table(f,rows):
    import io
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    immutable(f,buf.getvalue().encode())
def check():
    for f,v in read(ROOT/'lock.json')['sha256'].items():assert sha(ROOT/f)==v,f
    for f in (ROOT/'inputs').glob('*.md'):
        if f.name.startswith('hesse'):continue
        g=ROOT.parents[2]/'agents/translation and generation'/('agents' if 'operator' in f.name else 'whitebox')/f.name
        assert sha(f)==sha(g),f.name
class Series:
    def __init__(self,s,part):
        self.symbol=s;self.key=s+'_'+part
        self.file=ROOT/'data'/(self.key+'.csv')
        m=read(ROOT/'data'/(s+'.json'))
        assert sha(self.file)==m['parts'][part]['sha256']
        self.crypto=m['crypto']
        self.delay=2 if self.crypto else 1
        self.cost=Execution(initial_capital=100000.,max_notional_fraction=.10,fee_bps=10 if self.crypto else 0,slip_bps=3 if self.crypto else 2,quantity_step=.001 if self.crypto else 1)
        with self.file.open() as f: rows=list(csv.reader(f))[1:]
        self.time=[r[0] for r in rows]; dates=[dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc) for t in self.time]
        self.bars=[Candle(int(t.timestamp()*1000),*map(float,r[1:6])) for t,r in zip(dates,rows)]
        self.N=len(rows)
        self.a={k:np.array([getattr(x,col) for x in self.bars]) for k,col in zip('ohlcv',['open','high','low','close','volume'])}
        for name,func in [('dow',lambda t:t.weekday()),('hour',lambda t:t.hour),('dom',lambda t:t.day)]:self.a[name]=np.array(list(map(func,dates)),float)
        if self.crypto:
            self.a['b']=np.array([float(r[7]) for r in rows]);self.a['n']=np.array([float(r[8]) for r in rows])
        self.dd=np.cumsum([float(r[6]) for r in rows])
        self.gap=np.cumsum(np.r_[False,np.diff([i.t for i in self.bars])>14400000]) if self.crypto else np.zeros(self.N)
        self.end_day=np.r_[np.array([a.date()!=b.date() for a,b in zip(dates,dates[1:])]),True]
        self.base=self.cost.initial_capital
        self.q=np.floor(self.base*.10/self.a['c']/self.cost.quantity_step)*self.cost.quantity_step
        self.opp={}
    def prices(self,d,e,x,stress=False):
        q=self.q[d];a=self.a['o'][e];b=self.a['o'][x]
        slip=self.cost.slip_bps*(3 if stress else 1)/1e4
        fee=(a*(1+slip)+b*(1-slip))*q*.001 if self.crypto else 2*np.maximum(1,.005*q)
        impact=q*(a+b)*slip; gross=q*(b-a);div=q*(self.dd[x]-self.dd[e])
        return q,gross,fee,impact,div,gross+div-fee-impact
    def all_net(self,hold,stress=False):
        if (hold,stress) not in self.opp:
            d=np.arange(64,self.N-32);e=d+self.delay
            q,g,f,i,dv,n=self.prices(d,e,e+hold,stress);self.opp[hold,stress]=(n,g+dv)
        return self.opp[hold,stress]
def vector(expr,env):
    binary={ast.Add:op.add,ast.Sub:op.sub,ast.Mult:op.mul,ast.Div:op.truediv,ast.BitAnd:op.and_,ast.BitOr:op.or_}
    compare={ast.Gt:op.gt,ast.GtE:op.ge,ast.Lt:op.lt,ast.LtE:op.le,ast.Eq:op.eq,ast.NotEq:op.ne}
    funcs={'high':np.max,'low':np.min,'mean':np.mean,'std':np.std,'summ':np.sum}
    def visit(t):
        if isinstance(t,ast.Constant) and type(t.value) in (float,int):return float(t.value),0
        if isinstance(t,ast.Name):return env[t.id],0
        if isinstance(t,ast.UnaryOp):
            a,n=visit(t.operand);return {ast.USub:op.neg,ast.Invert:op.invert,ast.UAdd:op.pos}[type(t.op)](a),n
        if isinstance(t,ast.BinOp):
            a,j=visit(t.left);b,k=visit(t.right);return binary[type(t.op)](a,b),max(j,k)
        if isinstance(t,ast.Compare) and len(t.ops)==1:
            a,j=visit(t.left);b,k=visit(t.comparators[0]);return compare[type(t.ops[0])](a,b)&np.isfinite(a)&np.isfinite(b),max(j,k)
        if isinstance(t,ast.Call) and isinstance(t.func,ast.Name) and not t.keywords:
            a,j=visit(t.args[0]);name=t.func.id
            if name=='abs' and len(t.args)==1:return np.abs(a),j
            assert len(t.args)==2 and type(t.args[1].value)==int
            n=t.args[1].value;assert 0<n<=65
            if name=='lag':
                pad=np.zeros(n,dtype=bool) if a.dtype==bool else np.full(n,np.nan)
                return np.r_[pad,a[:-n]],j+n
            return np.r_[np.full(n-1,np.nan),funcs[name](np.lib.stride_tricks.sliding_window_view(a,n),axis=-1)],j+n-1
        raise ValueError(ast.dump(t))
    with np.errstate(all='ignore'):out,depth=visit(ast.parse(expr.strip(),mode='eval').body)
    assert depth<=64 and out.dtype==bool and out.shape==env['c'].shape,expr
    return out
def decide(b,expr,hold):
    assert 2<=hold<=(24 if b.crypto else 12)
    mask=vector(expr,b.a)
    for n in [b.N//3,b.N-39]:
        assert np.array_equal(mask[64:n],vector(expr,{k:v[:n] for k,v in b.a.items()})[64:]),'repaints'
    ready=64;ids=[]
    for i in np.flatnonzero(mask):
        if i>=b.N-32:break
        if i>=ready and b.q[i]>0:
            ids.append(i);ready=i+b.delay+hold
    return np.array(ids,dtype=int)
def uncertainty(b,d,net,hold,seed,stress):
    m=len(net)
    if m==0:return 0.,0.,0.,1.,0.
    rng=np.random.default_rng(seed);k=math.ceil(math.sqrt(m))
    a=rng.integers(m,size=(2000,math.ceil(m/k)))
    ind=((a[:,:,None]+np.arange(k))%m).reshape(2000,-1)[:,:m]
    lo,hi=np.quantile(net[ind].mean(axis=1),[.025,.975])
    curve,gross=b.all_net(hold,stress);step=42 if b.crypto else 5
    shifts=np.arange(step,len(curve),step)
    times=(d[None,:]-64+shifts[:,None])%len(curve)
    times=times[np.all(np.diff(np.sort(times,axis=1),axis=1)>=hold+b.delay,axis=1)]
    b.shifts=len(times)
    if not len(times):return lo,hi,net.mean(),1.,0.
    placebo=curve[times].mean(axis=1)
    return lo,hi,placebo.mean(),(1+sum(placebo>=net.mean()))/(len(times)+1),gross[times].mean()
def equity(b,e,x,q,net,stress):
    start=b.base;gains=np.zeros(b.N);gains[x]=net;cash=start+np.cumsum(gains);marked=cash.copy();worst=marked.copy()
    slip=b.cost.slip_bps*(3 if stress else 1)/1e4
    for i,j,u in zip(e,x,q):
        raw=b.a['o'][i]
        def mark(price,ids):
            fees=(raw*(1+slip)+price*(1-slip))*u*.001 if b.crypto else 2*max(1,.005*u)
            return cash[i]+u*(price*(1-slip)-raw*(1+slip)+b.dd[ids]-b.dd[i])-fees
        assert raw*u*(1+slip+.001)<cash[i]
        marked[i:j]=mark(b.a['c'][i:j],slice(i,j))
        worst[i:j]=mark(b.a['l'][i:j],slice(i,j))
    peaks=np.maximum.accumulate(np.r_[start,marked])
    adverse=np.max((peaks[:-1]-worst)/peaks[:-1])*100
    dd=(1-np.r_[start,marked]/peaks)*100
    i=int(dd.argmax());rec=np.flatnonzero(marked[i:]>=peaks[i])
    daily=np.r_[start,marked[b.end_day]];r=np.diff(daily)/daily[:-1]
    sh=r.mean()/r.std()*np.sqrt(365 if b.crypto else 252) if r.std() else 0.
    return adverse,dd.max(),(int(rec[0])+1 if rec.size else None) if i else 0, sh, np.mean(np.sort(r)[:math.ceil(len(r)*.05)])*100
