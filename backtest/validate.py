from optimize import *
i=I['CNPY'];h=i.h
P=dict(BASE,oca=True,tr=50,bk=0,rl=0,sl=2.5,ta=2.5,to=.3,tp=16.)
# 1) 사용자 엔진 교차검증: 시장가 진입 + 신호청산
bad=tot=0
for k in ['CNPY','HEMI','XPL','WIF']:
    j=I[k];d=j.h.copy();c=d.Close
    for a,b in [(9,21),(5,13),(20,50)]:
        f=E.calc_ema(c,a);g=E.calc_ema(c,b);u=E.detect_crossover(f,g);v=E.detect_crossunder(f,g)
        d['long_entry']=u;d['long_exit']=v;d['short_entry']=False;d['short_exit']=False
        r=E.run_backtest_long_short(d,E.BacktestConfig(commission_pct=.07,qty_type='percent_of_equity',start_date=str(d.index[0])))
        t=[x for x in r['trades'] if x.exit_date is not None]
        n_=len(d);z=np.zeros(n_);big=z+1e9
        T,_=sim(c.values.copy(),d.High.values.copy(),d.Low.values.copy(),N[k]['m'].copy(),N[k]['s'],u.values*2,z,np.zeros(n_,np.int64),z,big,big,z-1,z-1,v.values.copy(),np.zeros(n_,bool),10**9,1.,.0007,0.,0,n_)
        T=T[T[:,5]!=6];tot+=len(t);bad+=abs(len(t)-len(T))+sum(abs(x.entry_price-y[3])>1e-9 or abs(x.exit_price-y[4])>1e-9 or abs(x.pnl_pct/100-y[7])>1e-9 for x,y in zip(t,T))
print('엔진 교차검증 거래',tot,'불일치',bad)
# 2) 최종 KPI를 사용자 엔진 compute_kpis 로 계산
def kpi(p,slip,path=None,c0=0,c1=10**9):
    T,_=orun(i,p,path=path,slip=slip);T=T[(T[:,0]>=c0)&(T[:,0]<c1)];eq=1000.;tr=[];pk=1000.;dd=0
    for x in T:
        q=1.5*eq/x[3];ec=.0007*q*x[3];xc=.0007*q*x[4];pn=q*(x[4]-x[3])*x[2]-ec-xc;eq+=pn
        tr.append(E.Trade(h.index[int(x[0])],x[3],q,'long' if x[2]>0 else 'short',h.index[int(x[1])],x[4],pn,pn/(q*x[3])*100,ec,xc));pk=max(pk,eq);dd=min(dd,(eq/pk-1)*100)
    k=E.compute_kpis(tr,pd.DataFrame(dict(equity=[eq])),E.BacktestConfig(),0,dd)
    return {a:round(float(k[a]),2) for a in ['total_trades','net_profit_pct','win_rate','profit_factor','max_drawdown_pct','avg_trade_pct','max_consec_wins','max_consec_losses']},T
for nm,p in [('원본',BASE),('신규',P)]:
    print(nm,'1m+슬립',kpi(p,.0005)[0]);print(nm,'TV',kpi(p,0,N['CNPY'])[0])
    print(nm,'IS',kpi(p,.0005,None,0,CUT)[0]);print(nm,'OOS',kpi(p,.0005,None,CUT)[0]); T,e=orun(i,p);print(nm,'평가손 포함 DD',stats(T,e)['dd'])
T=kpi(P,.0005)[1]
for dd,l in ((1,'롱'),(-1,'숏')): x=T[T[:,2]==dd,7];print(l,len(x),round((x>0).mean()*100,1),round(x.mean()*100,2))
r=np.random.default_rng(0);x=T[:,7]*100;b=r.choice(x,(20000,len(x))).mean(1);print('평균 95%CI',np.percentile(b,[2.5,97.5]).round(2),'상위5건 제외 평균',np.sort(x)[:-5].mean().round(2))
bb=r.choice(T[:,6],(10000,len(T)));q=np.cumprod(1+bb,1);print('MC DD 중앙/95%',np.percentile((1-q/np.maximum.accumulate(q,1)).max(1),[50,95]).round(3))
m_=pd.Series(T[:,6],h.index[T[:,0].astype(int)]).groupby(lambda z:z.strftime('%Y-%m')).agg(['count',lambda v:((1+v).prod()-1)*100]).round(1);print(m_)
W={1:'TP',2:'SL',3:'TS'};print({W.get(int(w),w):(int((T[:,5]==w).sum()),round(T[T[:,5]==w,7].min()*100,2),round(T[T[:,5]==w,7].max()*100,2)) for w in np.unique(T[:,5])})
print('검증 시작',h.index[CUT],h.index[0],h.index[-1],'본전 비용',)
