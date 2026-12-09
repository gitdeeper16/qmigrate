from sim import *
def A_path(Z=96,ymul=1,cap=3,tgt="C1",d=4):
    s0,e0,Y=run(Z=Z,ymul=ymul,cap=cap)
    X={t[0]:t[2] for t in T};R={t[0]:t[3] for t in T};P={t[0]:t[4] for t in T}
    X[tgt]+=d
    order=sorted(X,key=lambda i:(s0[i],i))
    s={};e={}
    for i in order:
        st=s0[i]
        if P[i]: st=max(st,max(e[p] for p in P[i]))
        # resource push
        while True:
            ok=True
            for tt in range(st,st+X[i]):
                u=sum(R[j] for j in s if s[j]<=tt<e[j])
                if u+R[i]>cap: ok=False;break
            if ok:break
            st+=1
        s[i]=st;e[i]=st+X[i]
    return s,e,Y,s0,e0
for lab,kw,tg in [("006",{},"C1"),("007",{},"B1"),("008",dict(Z=86),"C1"),("009",dict(ymul=2),"C1"),("010",dict(ymul=2,cap=2),"C1")]:
    Z=kw.get("Z",96)
    s,e,Y,s0,e0=A_path(tgt=tg,**kw)
    sB,eB,_=run(delay=(tg,4),**kw)
    print(lab,"A",stats(s,e,Y,Z),"F2",s["F2"],e["F2"],tg,s0[tg],e0[tg],"| B",stats(sB,eB,Y,Z),"F2",sB["F2"],eB["F2"])
