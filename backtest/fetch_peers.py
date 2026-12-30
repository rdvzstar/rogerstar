import os; os.makedirs('peers',exist_ok=True)
import urllib.request,io,zipfile,pandas as pd,concurrent.futures as cf
S="SUIUSDT ENAUSDT WIFUSDT PENGUUSDT TIAUSDT ARBUSDT KAITOUSDT FARTCOINUSDT PNUTUSDT AVNTUSDT LINEAUSDT 0GUSDT XPLUSDT HEMIUSDT SOMIUSDT DOGEUSDT SOLUSDT LINKUSDT".split()
M=[f"2026-{m:02d}" for m in range(3,12)]
def g(a):
    s,m=a
    u=f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/futures/um/monthly/klines/{s}/1m/{s}-1m-{m}.zip"
    try: z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u,timeout=60).read()))
    except Exception as e: return s,None
    d=pd.read_csv(z.open(z.namelist()[0]),header=None,low_memory=False)
    d=d[pd.to_numeric(d[0],errors='coerce').notna()].iloc[:,[0,1,2,3,4,7]].astype(float)
    d.columns='ts Open High Low Close Volume'.split(); d.ts=d.ts.astype('int64'); return s,d
R={s:[] for s in S}
with cf.ThreadPoolExecutor(8) as ex:
    for s,d in ex.map(g,[(s,m) for s in S for m in M]):
        if d is not None: R[s].append(d)
for s,l in R.items():
    if l:
        d=pd.concat(l).drop_duplicates('ts').sort_values('ts'); d.to_csv(f'peers/{s}.csv',index=False); print(s,len(l),len(d),d.Volume.tail(43200).sum()/30//1e6,'M/day',(d.ts.diff().dropna()!=60000).sum(),'gaps')
    else: print(s,'none')
