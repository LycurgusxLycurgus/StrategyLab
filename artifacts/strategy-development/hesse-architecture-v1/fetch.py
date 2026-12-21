import urllib.request as u,datetime as dt,csv,json,time,os,hashlib,concurrent.futures as cf,zipfile,io,sys,math
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
def sha(data):return hashlib.sha256(data).hexdigest()
def day(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
def fetch(url,name):
    path=ROOT/'source'/name
    if not path.exists():
        for i in range(4):
            try:
                with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=18) as r:
                    body=r.read(10000000)
                assert body[:1] not in (b'<',b'') and len(body)<10000000
                path.write_bytes(body);break
            except Exception:
                if i==3:raise
                time.sleep(1+i*2)
    body=path.read_bytes()
    return body,dict(name=name,url=url,sha256=sha(body),retrieved_utc=dt.datetime.fromtimestamp(path.stat().st_mtime,dt.timezone.utc).isoformat())
def month(job):
    s,y,m=job
    name=f'{s}-4h-{y}-{m:02d}.zip'
    url=f'https://data.binance.vision/data/spot/monthly/klines/{s}/4h/'+name
    raw,meta=fetch(url,name)
    c,cm=fetch(url+'.CHECKSUM',name+'.CHECKSUM')
    assert sha(raw)==c.decode().split()[0],name
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        rows=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
    return [[int(r[0])//(10**6 if y>=2025 else 1000),*map(float,r[1:6]),0.,float(r[9]),int(r[8])] for r in rows],[meta,cm]
def load(s):
    crypto=s.endswith('USDT');sources=[];events={}
    if crypto:
        with cf.ThreadPoolExecutor(7) as pool:
            batches=list(pool.map(month,[(s,y,m) for y in range(2019,2026) for m in range(1,13)]))
        rows=[r for a,_ in batches for r in a];sources=[v for _,m in batches for v in m];cuts=[2022,2024,2026]
    else:
        url=f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1104537600&period2=1767225600&interval=1d&events=div%2Csplits'
        raw,meta=fetch(url,s+'.json');sources=[meta]
        j=json.loads(raw)['chart']['result'][0];a=j['indicators']['quote'][0];events=j.get('events',{})
        div={day(x['date'])[:10]:x['amount'] for x in events.get('dividends',{}).values() if 1104537600<=x['date']<1767225600}
        assert j['meta']['symbol']==s and j['meta']['currency']=='USD'
        rows=[[t,*[float(a[k][i]) for k in ['open','high','low','close','volume']],div.get(day(t)[:10],0),0,0] for i,t in enumerate(j['timestamp']) if t<1767225600]
        cuts=[2015,2020,2026]
        assert set(div)<=set(day(r[0])[:10] for r in rows)
    gaps=[];bad=[]
    for i,r in enumerate(rows):
        t,o,h,l,c,v,d,b,n=r
        if not (0<l<=min(o,c)<=max(o,c)<=h and v>=0 and 0<=b<=v and d>=0 and n>=0):bad.append([i,r])
        if i:
            delta=t-rows[i-1][0]
            assert delta>0
            if (crypto and delta!=14400) or (not crypto and delta>4.1*86400):gaps.append([day(t),delta])
    assert not bad,bad[:3]
    assert rows and day(rows[0][0])[:4]==('2019' if crypto else '2005') and day(rows[-1][0]).startswith('2025-12')
    d=Path('data');counts={};liq=[]
    for low,high,part in zip([0]+cuts,cuts,['dev','val','confirm']):
        subset=[r for r in rows if low<=int(day(r[0])[:4])<high];file=d/f'{s}_{part}.csv'
        buff=io.StringIO();out=csv.writer(buff,lineterminator='\n');out.writerow('utc open high low close volume dividend taker_base trades'.split())
        for t,*f in subset:out.writerow([day(t),*f])
        if file.exists():assert file.read_bytes()==buff.getvalue().encode()
        else:file.write_bytes(buff.getvalue().encode())
        counts[part]=dict(rows=len(subset),start=day(subset[0][0]),end=day(subset[-1][0]),sha256=sha(file.read_bytes()))
        if part=='dev':liq=[r[4]*r[5] for r in subset]
    data=dict(symbol=s,crypto=crypto,sources=sources,parts=counts,dividends=0 if crypto else len(div),splits=events.get('splits',{}),gaps=gaps,zero_volume=sum(r[5]==0 for r in rows),median_dev_notional=median(liq))
    meta=d/f'{s}.json'
    if meta.exists():assert json.loads(meta.read_text())==data
    else:meta.write_text(json.dumps(data,indent=2))
    print(s,[v['rows'] for v in counts.values()],len(gaps),gaps[:3],data['dividends'],data['splits'],data['zero_volume'],round(median(liq)),flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:
        try:load(s)
        except Exception as e:print('ERROR',s,repr(e),flush=True);raise