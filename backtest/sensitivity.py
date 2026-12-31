from optimize_streak import *
i=I['CNPY'];P=dict(B0,atrmax=6.,vol=.7,sl=4.,ta=1.5,to=.3)
def full(p,**k):
    T,e=r3(i,p,**k);s=stats(T,e);a=ms(T[T[:,0]<CUT]);b=ms(T[T[:,0]>=CUT]);
    return f"n{len(T):3d} 순익{float(s['net']):7.1f} 승률{float(s['wr']):5.1f} PF{float(s['pf']):5.2f} DD{float(s['dd']):5.1f} 연손{mcl(T[:,7])} | IS n{a[0]} w{a[1]:.0f} a{a[2]:.2f} c{a[3]} | OOS n{b[0]} w{b[1]:.0f} a{b[2]:.2f} c{b[3]}"
if __name__=='__main__':
    print('현재',full(B0));print('현재TV',full(B0,path=N['CNPY'],slip=0));print('신규',full(P));print('신규TV',full(P,path=N['CNPY'],slip=0))
    for k,v in dict(tr=(30,40,50,60,75),atrmax=(4.5,5,5.5,6,6.5,7,8,0),vol=(0,.5,.6,.7,.8,.9,1.),sl=(2,2.5,3,3.5,4,4.5,5,6),ta=(1,1.25,1.5,1.75,2,2.5),to=(.1,.2,.3,.5),cool=(0,3,6,12,18),rs=(0,45,50),body=(0,1),rx=(75,80,100),cut=(1.,.5),lb=(1,2),rb_=(1,2),tp=(4.,6,10,16)).items():
        print(k)
        for x in v: print('  ',x,full(dict(P,**{k:x})))
    # 거래량 단위(코인 수량) 민감도
    v=i.h.Volume.copy();i.h['Volume']=v/i.h.Close;print('코인수량 거래량',full(P));i.h['Volume']=v
    for z in (0,.001,.002,.003):print('슬립',z,full(P,slip=z))
    for z in (.5,1,1.5,2,3):print('노출',z,full(P,size=z))
    for k in SMALL[:9]:
        a=ms(r3(I[k],P)[0]);b=ms(r3(I[k],B0)[0]);print(k,'신규 n%d w%.0f a%.2f c%d t%.1f'%a,'| 이전 n%d w%.0f a%.2f c%d t%.1f'%b)
    print('제외된 거래 성과: vol/atr 각각'); print(full(dict(B0,atrmax=6.)));print(full(dict(B0,vol=.7)));print(full(dict(B0,vol=.7,atrmax=6.)));print(full(dict(B0,sl=4.,ta=1.5)))
