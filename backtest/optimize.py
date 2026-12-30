from families import *
import multiprocessing as mp,time
D=cache(); D={k:D[k] for k in ['CNPY']+SMALL[:9]}; I={k:Ind(v) for k,v in D.items()}; N={k:native(v) for k,v in D.items()}
n=len(I['CNPY'].h); CUT=int(n*.65)
def orun(i,p,path=None,fee=.0007,slip=.0005,size=1.5,start=0):
    d=path or i.d;h=i.h;c=h.Close.values
    with np.errstate(invalid='ignore'):
        L=np.ones(len(c),bool);S=L.copy()
        if p['bk']: b=i.g('sma',20);s=i.g('sd',20)*p['bk'];L&=c>b-s;S&=c<b+s
        else: L[:19]=S[:19]=False
        if p['rl']: r=i.g('rsi',p['rl']);L&=r>=p['rb'];S&=r<=p['rs']
        if p['tr']: e=i.g('ema',p['tr']);L&=c>e;S&=c<e
        if p['adx']: a=i.g('adx',14)>=p['adx'];L&=a;S&=a
    if p['dir']==-1:L[:]=False
    if p['dir']==1:S[:]=False
    return sim_orig(c.copy(),h.High.values.copy(),h.Low.values.copy(),d['m'],d['s'],L,S,p['lb'],p['rb_'],p['tp']/100,p['sl']/100,p['ta']/100 if p['to']>0 else -1.,p['to']/100 if p['to']>0 else -1.,size,fee,slip,start,False,p.get('oca',True))
BASE=dict(lb=1,rb_=1,bk=3.2,rl=7,rb=20,rs=66,tr=0,adx=0,tp=8.,sl=2.,ta=2.5,to=.1,dir=0,oca=False)
G=dict(lb=(1,2,3,4),rb_=(1,2,3,5),bk=(0,2.,2.5,3.2),rl=(0,7,14),rb=(20,30,40,50),rs=(50,60,66,75),tr=(0,0,20,50),adx=(0,0,0,20),tp=(4.,6.,8.,10.,12.,16.,20.,30.),sl=(1.5,2.,2.5,3.,4.,5.,6.),ta=(1.5,2.,2.5,3.,4.,5.,6.,8.,10.),to=(0,.1,.3,.5,1.,1.5,2.,3.))
def m(T):
    x=T[:,7]*100;return (len(x),x.mean(),x.mean()/x.std()*len(x)**.5) if len(x)>4 else (len(x),0.,0.)
def job(seed):
    r=np.random.default_rng(seed);out=[];t=time.time()
    while time.time()-t<50:
        p={k:v[r.integers(len(v))] for k,v in G.items()};p.update(dir=0,oca=True)
        T,_=orun(I['CNPY'],p);
        a=m(T[T[:,0]<CUT]);b=m(T[T[:,0]>=CUT])
        q=[T[(T[:,0]>=n*j/4)&(T[:,0]<n*(j+1)/4),7].sum()*100 for j in range(4)]
        out.append(dict(p,n1=a[0],a1=a[1],t1=a[2],n2=b[0],a2=b[1],t2=b[2],q0=q[0],q1=q[1],q2=q[2],q3=q[3]))
    return out
if __name__=='__main__':
    for nm,k in [('CNPY','CNPY')]:
        for oca in (0,1):
            p=dict(BASE,oca=bool(oca));T,e=orun(I[k],p);print('원본 oca',oca,stats(T,e),'IS',m(T[T[:,0]<CUT]),'OOS',m(T[T[:,0]>=CUT]))
    for d in (1,-1): print('방향',d,stats(*orun(I['CNPY'],dict(BASE,dir=d))))
    with mp.Pool(4) as P: R=pd.DataFrame(sum(P.map(job,range(10,14)),[]))
    R.to_pickle('S.pkl');print(len(R)); print(R[['t1','a1','t2','a2']].corr('spearman').round(2))
    for k in G: print(R.groupby(k)[['a1','t1','a2','t2']].mean().round(2).T.to_string())
    print(R.sort_values('t1',ascending=False).head(12).round(2).to_string()); print('IS상위1% OOS평균',R[R.t1>R.t1.quantile(.99)][['a1','a2','t2']].mean().to_dict(),'전체',R[['a1','a2','t2']].mean().to_dict())
