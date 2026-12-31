from families import *
import multiprocessing as mp,time
D=cache(); D={k:D[k] for k in ['CNPY']+SMALL[:9]}; I={k:Ind(v) for k,v in D.items()}; N={k:native(v) for k,v in D.items()}
n=len(I['CNPY'].h); CUT=int(n*.65)
def mcl(x):
    c=b=0
    for v in x:
        c=c+1 if v<0 else 0; b=max(b,c)
    return b
def r3(i,p,path=None,fee=.0007,slip=.0005,size=1.5):
    d=path or i.d;h=i.h;c=h.Close.values
    with np.errstate(invalid='ignore'):
        e=i.g('ema',p['tr']);L=c>e;S=c<e;a=i.g('atr',14)
        if p['fast']: f=i.g('ema',p['fast']);L&=f>e;S&=f<e
        if p['slope']: q=np.r_[np.full(p['slope'],np.nan),e[:-p['slope']]];L&=e>q;S&=e<q
        if p['dist']: x=np.abs(c-e)<=p['dist']*a;L&=x;S&=x
        if p['adx']: x=i.g('adx',14)>=p['adx'];L&=x;S&=x
        if p['atrmin']: x=a/c*100>=p['atrmin'];L&=x;S&=x
        if p['atrmax']: x=a/c*100<=p['atrmax'];L&=x;S&=x
        if p['rs']: r=i.g('rsi',14);L&=(r>=100-p['rs'])&(r<=p['rx']);S&=(r<=p['rs'])&(r>=100-p['rx'])
        if p['vol']:
            v=h.Volume;x=(v>=p['vol']*v.rolling(20).mean()).values;L&=x;S&=x
        if p['body']: o=h.Open.values;L&=c>o;S&=c<o
    return sim_orig(c.copy(),h.High.values.copy(),h.Low.values.copy(),d['m'],d['s'],L,S,p['lb'],p['rb_'],p['tp']/100,p['sl']/100,p['ta']/100,p['to']/100,size,fee,slip,0,False,True,p['cool'],p['cut'],p['cool2'])
B0=dict(tr=50,fast=0,slope=0,dist=0,adx=0,atrmin=0,atrmax=0,rs=0,rx=100,vol=0,body=0,lb=1,rb_=1,tp=16.,sl=2.5,ta=2.5,to=.3,cool=0,cut=1.,cool2=0)
G=dict(tr=(30,40,50,60,75),fast=(0,0,10,20),slope=(0,0,3,6),dist=(0,0,2.,3.,4.),adx=(0,0,0,15,20),atrmin=(0,0,3.,4.),atrmax=(0,0,6.,8.),rs=(0,0,45,50),rx=(100,100,75,80),vol=(0,0,0,.7,1.),body=(0,0,1),lb=(1,1,2),rb_=(1,1,2),sl=(2.,2.5,3.,4.,5.),ta=(1.,1.25,1.5,2.,2.5,3.),to=(.2,.3,.5),cool=(0,0,3,6,12,18))
def ms(T):
    x=T[:,7]
    return (len(x),(x>0).mean()*100,x.mean()*100,mcl(x),x.mean()/x.std()*len(x)**.5) if len(x)>2 else (len(x),0,0,99,0)
def job(seed):
    r=np.random.default_rng(seed);out=[];t=time.time()
    while time.time()-t<50:
        p=dict(B0);p.update({k:v[r.integers(len(v))] for k,v in G.items()})
        T,_=r3(I['CNPY'],p);a=ms(T[T[:,0]<CUT]);b=ms(T[T[:,0]>=CUT])
        if a[0]<15:continue
        out.append(dict(p,**{f'{k}{j}':v for j,z in((1,a),(2,b)) for k,v in zip(('n','w','a','c','t'),z)}))
    return out
if __name__=='__main__':
    print('현재',ms(r3(I['CNPY'],B0)[0]))
    with mp.Pool(4) as P:R=pd.DataFrame(sum(P.map(job,range(20,24)),[]))
    R.to_pickle('S3.pkl');print(len(R));print(R[['w1','a1','c1','t1','w2','a2','c2','t2']].corr('spearman').round(2).to_string())
    for k in G: print(R.groupby(k)[['n1','w1','a1','c1','t1','w2','a2','c2','t2']].mean().round(2).T.to_string())
    q=R[(R.n1>=25)]
    for nm,z in (('c1<=1',q[q.c1<=1]),('c1<=2 & t1>3',q[(q.c1<=2)&(q.t1>3)]),('all',q)): print(nm,len(z),z[['n1','w1','a1','n2','w2','a2','c2']].mean().round(2).to_dict(),'OOS연속손절분포',z.c2.value_counts(normalize=True).round(2).head(5).to_dict())
    print(q[q.c1<=2].sort_values('t1',ascending=False).drop(columns=['tp','cut','cool2']).head(20).round(2).to_string())
