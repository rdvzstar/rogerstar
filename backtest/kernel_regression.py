from families import *
from optimize_streak import ms,mcl
from sim import _close
@njit(cache=True)
def simr(C,Hi,Lw,m,s,sg,tp,sl,ta,to,size,fee,slip):   # 신호 시 다음 시가 진입/반전
    n=len(C);st=np.zeros(12);st[10]=1;L=np.zeros(7);S=np.zeros(7);T=np.zeros((4*n+10,9));nt=0;eq=np.ones(n)
    for i in range(n):
        if L[0]!=0 or S[0]!=0 or st[0]!=0: nt=bar(i,m,s,st,L,S,fee,slip,False,T,nt,Hi[i],Lw[i])
        eq[i]=st[10]+(st[2]*(C[i]-st[1])*st[0] if st[0]!=0 else 0);L[0]=0;S[0]=0;c=C[i];q=max(0,eq[i])*size/c
        for O,d in ((L,1),(S,-1)):
            if sg[i]==d and st[0]!=d:
                O[0]=1;O[1]=0. if d>0 else 1e18;O[2]=c*(1-d*sl);O[3]=c*(1+d*tp);O[4]=ta*c;O[5]=to*c;O[6]=q
    if st[0]!=0: nt=_close(st,C[-1],n-1,6,fee,slip,T,nt)
    return T[:nt].copy(),eq
def nrp(c,bw=64):
    u=(np.arange(bw)**2/bw**2);w=.75*(1-u*u);return np.r_[np.full(bw-1,np.nan),np.convolve(c,w,'valid')/w.sum()]
def turn(y):
    d=np.sign(np.r_[np.nan,np.diff(y)]);p=np.r_[np.nan,d[:-1]];return np.where((d>0)&(p<=0),1,np.where((d<0)&(p>=0),-1,0))
def rp(c,bw=64):  # 양방향(리페인트) 회귀
    n=len(c);k=np.arange(-bw,bw+1)/bw;w=.75*(1-k*k);return np.convolve(c,w,'same')/np.convolve(np.ones(n),w,'same')
def go(d,sg,tp=.16,sl=.04,ta=.015,to=.003,slip=.0005,path=None,size=1.5):
    h=d['h'];x=path or d
    T,e=simr(*[h[k].values.copy() for k in('Close','High','Low')],x['m'].copy(),x['s'],sg,tp,sl,ta,to,size,.0007,slip)
    s=stats(T,e);return f"n{len(T):4d} 순익{float(s['net']):8.1f} 승률{float(s['wr']):5.1f} PF{float(s['pf']):5.2f} DD{float(s['dd']):5.1f} 연손{mcl(T[:,7])} 평균{float(s['avg']):.2f}"
if __name__=='__main__':
    D=cache()
    c1=D['CNPY']
    for hrs in (1,2,4):
        d=load('data/CNPY_1m.csv',hrs*3600000);c=d['h'].Close.values;g=turn(nrp(c))
        print('CNPY',hrs,'h | 1분봉',go(d,g));print('       TV화면',go(d,g,path=native(d),slip=.0002));print('       손절/트레일 없음',go(d,g,9,9,-1,-1));print('       SL4만',go(d,g,9,.04,-1,-1))
        print('       리페인트 신호로 과거 매매(허상)',go(d,turn(rp(c))))
    for k in SMALL: print(k,'4h',go(D[k],turn(nrp(D[k]['h'].Close.values))),'| 반전만',go(D[k],turn(nrp(D[k]['h'].Close.values)),9,9,-1,-1))
