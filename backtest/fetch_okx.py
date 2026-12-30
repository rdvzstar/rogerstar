import os; os.makedirs('data',exist_ok=True)
import json,time,urllib.request,concurrent.futures as cf,pandas as pd,sys
inst='CNPY-USDT-SWAP'; t0=1788786000000; now=int(time.time()*1000)
def get(bar,after):
    u=f"https://www.okx.com/api/v5/market/history-candles?instId={inst}&bar={bar}&limit=100&after={after}"
    for k in range(12):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
            if d['code']=='0': return d['data']
        except Exception as e: err=e
        time.sleep(1+k*.5)
    raise SystemExit(f'fail {after}')
def run(bar,ms,fn):
    pts=list(range(t0-t0%ms+100*ms,now+100*ms,100*ms)); rows=[]
    with cf.ThreadPoolExecutor(4) as ex:
        def job(a):
            s=time.time(); r=get(bar,a); time.sleep(max(0,.48-(time.time()-s))); return r
        for r in ex.map(job,pts): rows+=r
    df=pd.DataFrame(rows,columns='ts Open High Low Close vol volCcy Volume confirm'.split()).astype(float)
    df=df[df.confirm==1].drop_duplicates('ts').sort_values('ts'); df['ts']=df.ts.astype('int64')
    df[['ts','Open','High','Low','Close','Volume']].to_csv(fn,index=False)
    print(bar,len(df),pd.to_datetime(df.ts.iloc[[0,-1]],unit='ms').tolist(),'gaps',(df.ts.diff().dropna()!=ms).sum())
run('4H',14400000,'data/CNPY_4h.csv'); run('1m',60000,'data/CNPY_1m.csv')
