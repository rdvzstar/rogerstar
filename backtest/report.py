from sensitivity import *
F=dict(B0,atrmax=6.5,vol=.5,rs=45,cool=6,cool2=42,cut=.5,sl=4.,ta=1.5,to=.3)
W={1:'TP',2:'SL',3:'트레일링'}
if __name__=='__main__':
    print('신규',full(F));print('신규TV',full(F,path=N['CNPY'],slip=.0002));print('이전TV',full(B0,path=N['CNPY'],slip=.0002)); print('cut1',full(dict(F,cut=1.)))
    for z in (.001,.002,.003):print('슬립',z,full(F,slip=z))
    for k in SMALL[:9]: print(k,'n%d w%.0f a%.2f c%d t%.1f'%ms(r3(I[k],F)[0]),end=' | ')
    print(); T,e=r3(i,F);x=T[:,7];ix=i.h.index
    for d,l in((1,'롱'),(-1,'숏')):y=x[T[:,2]==d];print(l,len(y),(y>0).mean(),y.mean()*100)
    print('평균익',x[x>0].mean()*100,'평균손',x[x<0].mean()*100,'최악 계좌손실',T[:,6].min()*100,'95CI',np.percentile(np.random.default_rng(0).choice(x*100,(20000,len(x))).mean(1),[2.5,97.5]))
    R=np.random.default_rng(1)
    for q in ((x<0).mean(),.15,.2):
        c=[mcl(-(R.random(len(x))<q).astype(float)) for _ in range(5000)];print('손절률',round(q,3),'향후',len(x),'회 2연속이상 확률',np.mean(np.array(c)>=2),'3연속+',np.mean(np.array(c)>=3))
    B=r3(i,B0)[0]
    def mon(T):
        s=pd.Series(T[:,6],ix[T[:,0].astype(int)].strftime('%Y-%m'));g=s.groupby(level=0);return pd.DataFrame({'매매':g.size(),'손절':g.apply(lambda v:(v<0).sum()),'수익률%':g.apply(lambda v:((1+v).prod()-1)*100).round(1)})
    ma,mb=mon(B),mon(T);print(ma);print(mb)
    out=['# CNPYUSDT.P 4h 백테스트 보고서','','2026-09-07 ~ 2026-12-30, 1분봉 체결 재생, 편도 수수료 0.07% + 슬리피지 0.05%, 레버리지 5배 × 자본 30%','','## 월별','','| 월 | 이전 매매/손절/수익률 | 신규 매매/손절/수익률 |','|---|---|---|']
    for m in ma.index: out.append(f"| {m} | "+' | '.join(f"{int(q.loc[m,'매매'])} / {int(q.loc[m,'손절'])} / {q.loc[m,'수익률%']:+.1f}%" if m in q.index else '0' for q in (ma,mb))+' |')
    out+=['','## 신규 전략 전체 매매 (UTC)','','| # | 방향 | 진입 봉 | 진입가 | 청산 봉 | 청산가 | 청산 | 가격 수익률 | 계좌 수익률 | 누적 |','|---|---|---|---|---|---|---|---|---|---|']
    eq=1
    for j,t in enumerate(T,1):
        eq*=1+t[6];lab=('L' if t[2]>0 else 'S')+('TP' if t[5]!=2 else 'SL') if t[2]>0 else ('SSL' if t[5]==2 else 'STP')
        out.append(f"| {j} | {'롱' if t[2]>0 else '숏'} | {ix[int(t[0])]:%m-%d %H:%M} | {t[3]:.5f} | {ix[int(t[1])]:%m-%d %H:%M} | {t[4]:.5f} | {lab} | {t[7]*100:+.2f}% | {t[6]*100:+.2f}% | {(eq-1)*100:+.1f}% |")
    open('../BACKTEST_REPORT.md','w').write('\n'.join(out)+'\n');print('\n'.join(out[13:20]))
