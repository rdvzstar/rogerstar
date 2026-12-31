import numpy as np, pandas as pd
from numba import njit
import sys, os
# 엔진 패키지(engine/__init__.py, engine.py, data.py)를 이 폴더에 두고 실행
import engine as E

def load(fn,ms=14400000):
    m=pd.read_csv(fn); k=m.ts.values//ms
    n=m.groupby(k).size()
    g=m.groupby(k).agg(Open=('Open','first'),High=('High','max'),Low=('Low','min'),Close=('Close','last'),Volume=('Volume','sum'))
    ok=(n==ms//60000).values
    idx=np.searchsorted(k,g.index.values)
    # 앞뒤의 불완전 봉 제거
    a=0; b=len(g)
    while not ok[a]: a+=1
    while not ok[b-1]: b-=1
    g.index=pd.to_datetime(g.index.values*ms,unit='ms'); 
    s=np.r_[idx,len(m)]
    return dict(h=g.iloc[a:b],m=m[['Open','High','Low','Close']].values,s=s[a:b+1])
def native(d):   # TV 기본모드: 4h봉 자체를 경로로 사용(bar magnifier 없음)
    h=d['h']; return dict(h=h,m=h[['Open','High','Low','Close']].values,s=np.arange(len(h)+1))

# st: 0pos 1entry 2qty 3sl 4tp 5ta 6to 7on 8best 9ebar 10eq 11etype
@njit(cache=True)
def _close(st,px,i,why,fee,slip,T,nt):
    pos=st[0]; 
    if why!=1: px=px*(1-pos*slip)      # TP(지정가)만 슬리피지 없음
    pnl=st[2]*(px-st[1])*pos-fee*st[2]*(px+st[1])
    T[nt,0]=st[9];T[nt,1]=i;T[nt,2]=pos;T[nt,3]=st[1];T[nt,4]=px;T[nt,5]=why
    T[nt,6]=pnl/st[10];T[nt,7]=((px-st[1])*pos-fee*(px+st[1]))/st[1];T[nt,8]=st[2]
    st[10]+=pnl; st[0]=0; return nt+1
@njit(cache=True)
def _open(st,o,d,px,i,slip):
    st[0]=d;st[1]=px*(1+d*slip);st[2]=o[6];st[3]=o[2];st[4]=o[3];st[5]=o[4];st[6]=o[5];st[7]=0;st[8]=st[1];st[9]=i;o[0]=0
@njit(cache=True)
def leg(p0,p1,st,L,S,i,fee,slip,oca,T,nt):
    p=p0
    for _ in range(20):
        up=p1>=p
        # 후보 이벤트 중 현재가에서 가장 가까운 것
        best=1e300; ev=0; 
        def_ = 0
        if L[0]==1 and st[0]<=0:
            if p>=L[1]: best=0;ev=1
            elif up and p1>=L[1] and L[1]-p<best: best=L[1]-p;ev=1
        if S[0]==1 and st[0]>=0:
            if p<=S[1]:
                if best>0: best=0;ev=2
            elif (not up) and p1<=S[1] and p-S[1]<best: best=p-S[1];ev=2
        if st[0]!=0:
            d=st[0]
            # SL
            if (p-st[3])*d<=0:
                if best>0: best=0;ev=3
            elif (p1-st[3])*d<=0 and abs(p-st[3])<best: best=abs(p-st[3]);ev=3
            # TP
            if (p-st[4])*d>=0:
                if best>0: best=0;ev=4
            elif (p1-st[4])*d>=0 and abs(p-st[4])<best: best=abs(p-st[4]);ev=4
            if st[6]>=0 and st[5]>=0:
                if st[7]==0:
                    a=st[1]+d*st[5]
                    if (p-a)*d>=0:
                        st[7]=1; st[8]=p; continue
                    if (p1-a)*d>=0 and abs(a-p)<best: best=abs(a-p);ev=5
                else:
                    if (p-st[8])*d>0: st[8]=p
                    t=st[8]-d*st[6]
                    if (p1-p)*d<0:
                        if (p-t)*d<=0:
                            if best>0: best=0;ev=6
                        elif (p1-t)*d<=0 and abs(p-t)<best: best=abs(p-t);ev=6
        if ev==0:
            if st[0]!=0 and st[7]==1 and (p1-st[8])*st[0]>0: st[8]=p1
            return nt
        p = p + best if up else p - best
        if ev==1:
            if st[0]<0: nt=_close(st,p,i,4,fee,slip,T,nt)
            _open(st,L,1,p,i,slip)
            if oca: S[0]=0
        elif ev==2:
            if st[0]>0: nt=_close(st,p,i,4,fee,slip,T,nt)
            _open(st,S,-1,p,i,slip)
            if oca: L[0]=0
        elif ev==3: nt=_close(st,p,i,2,fee,slip,T,nt)
        elif ev==4: nt=_close(st,p,i,1,fee,slip,T,nt)
        elif ev==5: st[7]=1; st[8]=p
        elif ev==6: nt=_close(st,p,i,3,fee,slip,T,nt)
    return nt
@njit(cache=True)
def bar(i,m,s,st,L,S,fee,slip,oca,T,nt,hi=1e300,lo=-1e300):
    # 이 봉 범위 안에서 어떤 주문도 닿지 않으면 1분봉 순회를 생략 (결과 동일)
    if not (L[0]!=0 and hi>=L[1]) and not (S[0]!=0 and lo<=S[1]):
        if st[0]==0: return nt
        d=st[0]; f=hi if d>0 else lo; w=lo if d>0 else hi
        if (w-st[3])*d>0 and (f-st[4])*d<0 and st[7]==0 and (st[6]<0 or st[5]<0 or (f-st[1])*d<st[5]): return nt
    for j in range(s[i],s[i+1]):
        o,h,l,c=m[j,0],m[j,1],m[j,2],m[j,3]
        if h-o<=o-l: a,b=h,l
        else: a,b=l,h
        if j==s[i]: nt=leg(o,o,st,L,S,i,fee,slip,oca,T,nt)
        elif st[0]!=0 or L[0]!=0 or S[0]!=0: nt=leg(m[j-1,3],o,st,L,S,i,fee,slip,oca,T,nt)
        else: return nt
        nt=leg(o,a,st,L,S,i,fee,slip,oca,T,nt)
        nt=leg(a,b,st,L,S,i,fee,slip,oca,T,nt)
        nt=leg(b,c,st,L,S,i,fee,slip,oca,T,nt)
    return nt
@njit(cache=True)
def sim_orig(C,H,Lo,m,s,okL,okS,lb,rb,tpm,slm,ta,to,size,fee,slip,start,tie,oca=False,cool=0,cut=1.0,cool2=0):
    n=len(C); st=np.zeros(12); st[10]=1; L=np.zeros(7); S=np.zeros(7); T=np.zeros((4*n+10,9)); nt=0; eq=np.ones(n)
    hp=lp=np.nan; hb=lbar=-1; uh=ul=-1; xh=xl=-9; pl=ps=False; ld=0; mb=lb+rb+1
    lossb=-10**6; streak=0; seen=0; until=-1
    for i in range(n):
        if L[0]!=0 or S[0]!=0 or st[0]!=0: nt=bar(i,m,s,st,L,S,fee,slip,oca,T,nt,H[i],Lo[i])
        while seen<nt:
            if T[seen,6]<0:
                streak+=1; until=i+(cool if streak<2 else max(cool,cool2))
            else: streak=0
            seen+=1
        eq[i]=st[10]+(st[2]*(C[i]-st[1])*st[0] if st[0]!=0 else 0)
        if i<mb-1: continue
        w=H[i-mb+1:i+1]; k=0
        for q in range(1,mb):
            if H[i-q]>H[i-k] or (tie and H[i-q]==H[i-k]): k=q
        if k==lb:
            hp=H[i-lb];hb=i-lb;uh=-1
            if pl: L[0]=0; pl=False
        k=0
        for q in range(1,mb):
            if Lo[i-q]<Lo[i-k] or (tie and Lo[i-q]==Lo[i-k]): k=q
        if k==lb:
            lp=Lo[i-lb];lbar=i-lb;ul=-1
            if ps: S[0]=0; ps=False
        cl=i>=start and okL[i] and hb>=0 and (hb!=uh or xh==i) and not pl
        cs=i>=start and okS[i] and lbar>=0 and (lbar!=ul or xl==i) and not ps
        if st[0]==0 and i>=until:
            q=max(0,st[10])*size/C[i]*(cut if streak>0 else 1.0)
            if cl:
                L[0]=1;L[1]=hp;L[2]=hp*(1-slm);L[3]=hp*(1+tpm);L[4]=ta*hp;L[5]=to*hp;L[6]=q;pl=True
            if cs:
                S[0]=1;S[1]=lp;S[2]=lp*(1+slm);S[3]=lp*(1-tpm);S[4]=ta*lp;S[5]=to*lp;S[6]=q;ps=True
        if st[0]>0 and ld!=1:
            ld=1
            if uh==-1 and hb>=0: uh=hb
            pl=False
        if st[0]<0 and ld!=-1:
            ld=-1
            if ul==-1 and lbar>=0: ul=lbar
            ps=False
        if st[0]==0 and ld!=0:
            if ld==1: xh=i
            else: xl=i
            ld=0;pl=False;ps=False
    return T[:nt].copy(),eq
@njit(cache=True)
def sim(C,Hi,Lw,m,s,tL,pL,tS,pS,slD,tpD,ta,to,xL,xS,maxb,size,fee,slip,start,end):
    # tL/tS: 0없음 1스톱진입 2시장가. slD,tpD,ta,to: 가격 거리. xL/xS: 종가 신호청산
    n=len(C); st=np.zeros(12); st[10]=1; L=np.zeros(7); S=np.zeros(7); T=np.zeros((2*n+10,9)); nt=0; eq=np.ones(n); xc=False
    for i in range(start,end):
        o=m[s[i],0]
        if xc and st[0]!=0: nt=_close(st,o,i,5,fee,slip,T,nt)
        xc=False
        if L[0]!=0 or S[0]!=0 or st[0]!=0: nt=bar(i,m,s,st,L,S,fee,slip,True,T,nt,Hi[i],Lw[i])
        eq[i]=st[10]+(st[2]*(C[i]-st[1])*st[0] if st[0]!=0 else 0)
        L[0]=0;S[0]=0
        if st[0]==0:
            q=max(0,st[10])*size/C[i]
            if tL[i]>0:
                px=pL[i] if tL[i]==1 else C[i]
                L[0]=1;L[1]=px if tL[i]==1 else 0.0;L[2]=px-slD[i];L[3]=px+tpD[i];L[4]=ta[i];L[5]=to[i];L[6]=q
            if tS[i]>0:
                px=pS[i] if tS[i]==1 else C[i]
                S[0]=1;S[1]=px if tS[i]==1 else 1e18;S[2]=px+slD[i];S[3]=px-tpD[i];S[4]=ta[i];S[5]=to[i];S[6]=q
        elif (st[0]>0 and xL[i]) or (st[0]<0 and xS[i]) or i-st[9]>=maxb: xc=True
    if st[0]!=0: nt=_close(st,C[end-1],end-1,6,fee,slip,T,nt)
    return T[:nt].copy(),eq
def stats(T,eq):
    if len(T)==0: return dict(n=0,net=0,pf=0,wr=0,dd=0,avg=0)
    e=np.r_[1,np.cumprod(1+T[:,6])]; p=np.diff(e); g=p[p>0].sum(); l=-p[p<0].sum()
    q=eq[eq>0]; dd=(1-eq/np.maximum.accumulate(eq)).max()*100
    return dict(n=len(T),net=round((e[-1]-1)*100,1),pf=round(g/l,2) if l>0 else 99,wr=round((p>0).mean()*100,1),dd=round(dd,1),avg=round(T[:,7].mean()*100,3))
def orig(d,bb=(20,3.2),rsi=(7,20,66),lb=1,rb=1,tp=8,sl=2,ta=2.5,to=.1,fee=.0007,slip=0,size=1.5,start=0,tie=False):
    h=d['h'];c=h.Close; b=c.rolling(bb[0]).mean();sd=c.rolling(bb[0]).std(ddof=0)*bb[1]; r=E.calc_rsi(c,rsi[0])
    okL=((c>b-sd)&(r>=rsi[1])).values; okS=((c<b+sd)&(r<=rsi[2])).values
    return sim_orig(c.values,h.High.values,h.Low.values,d['m'],d['s'],okL,okS,lb,rb,tp/100,sl/100,ta/100,to/100,size,fee,slip,start,tie)
