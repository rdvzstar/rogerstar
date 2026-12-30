from sim import *
import pickle
SMALL='HEMI SOMI AVNT LINEA PNUT KAITO 0G XPL WIF PENGU FARTCOIN TIA ENA ARB SUI DOGE SOL LINK'.split()
def cache():
    if not os.path.exists('all.pkl'):
        D={'CNPY':load('data/CNPY_1m.csv')}
        for p in SMALL: D[p]=load(f'peers/{p}USDT.csv')
        pickle.dump(D,open('all.pkl','wb'))
    return pickle.load(open('all.pkl','rb'))
def adx(h,n=14):
    up=h.High.diff();dn=-h.Low.diff()
    p=pd.Series(np.where((up>dn)&(up>0),up,0.),h.index);q=pd.Series(np.where((dn>up)&(dn>0),dn,0.),h.index)
    p.iloc[0]=np.nan;q.iloc[0]=np.nan
    tr=pd.concat([h.High-h.Low,(h.High-h.Close.shift()).abs(),(h.Low-h.Close.shift()).abs()],axis=1).max(axis=1);tr.iloc[0]=np.nan
    r=E.calc_smma(tr,n);a=100*E.calc_smma(p,n)/r;b=100*E.calc_smma(q,n)/r
    return E.calc_smma(100*(a-b).abs()/(a+b).replace(0,1),n)
class Ind:   # 지표 캐시
    def __init__(s,d): s.d=d;s.h=d['h'];s.k={}
    def g(s,name,*a):
        k=(name,)+a
        if k not in s.k:
            h=s.h;c=h.Close
            f=dict(ema=lambda n:E.calc_ema(c,n).values,atr=lambda n:E.calc_atr(h,n).values,adx=lambda n:adx(h,n).values,rsi=lambda n:E.calc_rsi(c,n).values,
              hh=lambda n:h.High.rolling(n).max().values,ll=lambda n:h.Low.rolling(n).min().values,
              sma=lambda n:c.rolling(n).mean().values,sd=lambda n:c.rolling(n).std(ddof=0).values,
              ph=lambda l,r:s.piv(h.High.values,l,r),pl=lambda l,r:-s.piv(-h.Low.values,l,r))[name]
            s.k[k]=f(*a)
        return s.k[k]
    @staticmethod
    def piv(x,l,r):  # 왼쪽 l, 오른쪽 r 봉 피봇의 마지막 값
        n=len(x);o=np.full(n,np.nan);last=np.nan
        for i in range(l+r,n):
            p=x[i-r]
            if p==x[i-l-r:i+1].max() and p>x[i-r+1:i+1].max(initial=-1e300): last=p
            o[i]=last
        return o
def sigs(I,p):
    h=I.h;c=h.Close.values;n=len(c);pc=np.r_[np.nan,c[:-1]]
    with np.errstate(invalid='ignore'):
        atr=I.g('atr',14); L=np.ones(n,bool)&~np.isnan(atr);S=L.copy()
        if p['tr']: e=I.g('ema',p['tr']);L&=c>e;S&=c<e
        if p['adx']: a=I.g('adx',14)>=p['adx'];L&=a;S&=a
        t=1;pL=pS=c;xL=np.zeros(n,bool);xS=xL
        f=p['fam']
        if f=='pivot': pL=I.g('ph',p['l'],p['r']);pS=I.g('pl',p['l'],p['r']);L&=pL>c;S&=pS<c
        elif f=='donch': pL=I.g('hh',p['n']);pS=I.g('ll',p['n'])
        elif f=='bbrev':
            t=2;b=I.g('sma',p['n']);d=I.g('sd',p['n'])*p['k'];pb=np.r_[np.nan,b[:-1]];pd_=np.r_[np.nan,d[:-1]]
            L&=(pc<pb-pd_)&(c>=b-d);S&=(pc>pb+pd_)&(c<=b+d)
            if p['mid']: xL=c>b;xS=c<b
        elif f=='ema':
            t=2;e=I.g('ema',p['n']);pe=np.r_[np.nan,e[:-1]];L&=(pc<=pe)&(c>e);S&=(pc>=pe)&(c<e)
        elif f=='rsi':
            t=2;r=I.g('rsi',p['n']);q=np.r_[np.nan,r[:-1]];L&=(q<p['k'])&(r>=p['k']);S&=(q>100-p['k'])&(r<=100-p['k'])
        L&=~np.isnan(pL);S&=~np.isnan(pS)
    if p['dir']==1:S=S&False
    if p['dir']==-1:L=L&False
    a=np.nan_to_num(atr)
    lim=p.get('cap',1e9)/100*c
    sl=np.minimum(p['sl']*a,lim)
    return L*t,np.nan_to_num(pL),S*t,np.nan_to_num(pS),sl,p['tp']*a,(p['ta']*a if p['to']>0 else a*0-1),(p['to']*a if p['to']>0 else a*0-1),xL,xS
def run(I,p,a=0,b=None,path=None,fee=.0007,slip=.0005,size=1.5):
    d=path or I.d;x=sigs(I,p);n=len(I.h)
    return sim(I.h.Close.values.copy(),I.h.High.values.copy(),I.h.Low.values.copy(),d['m'],d['s'],x[0].astype(np.int64),x[1].copy(),x[2].astype(np.int64),x[3].copy(),x[4].copy(),x[5],x[6],x[7],x[8].copy(),x[9].copy(),p['mb'],size,fee,slip,a,b or n)
def rnd(r):
    c=lambda *a:a[r.integers(len(a))]
    f=c('pivot','pivot','donch','donch','bbrev','ema','rsi')
    p=dict(fam=f,tr=c(0,0,20,50,100),adx=c(0,0,20,25,30),sl=c(1.,1.5,2.,2.5,3.,4.),tp=c(1.,1.5,2.,3.,4.,6.,10.),mb=c(6,12,24,48,999),dir=0)
    if r.random()<.6: p.update(ta=c(.5,1.,1.5,2.,3.),to=c(.25,.5,1.,1.5,2.,3.))
    else: p.update(ta=0,to=0)
    if f=='pivot': p.update(l=c(1,2,3,5,8,10),r=c(1,2,3,5))
    if f=='donch': p.update(n=c(1,2,3,5,8,10,15,20,30,40,55))
    if f=='bbrev': p.update(n=c(14,20,30),k=c(1.5,2.,2.5),mid=c(0,1))
    if f=='ema': p.update(n=c(5,8,13,21,34,50))
    if f=='rsi': p.update(n=c(2,3,5,7,14),k=c(10,20,30,40,50))
    return p
