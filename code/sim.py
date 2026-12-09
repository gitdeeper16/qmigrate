import itertools
T=[("A1",8,4,1,[]),("A2",10,6,1,[]),("B1",12,3,1,["A1"]),("B2",14,5,2,["A1"]),("C1",16,2,1,[]),
("C2",18,4,1,["B1"]),("D1",20,7,2,["A2"]),("D2",22,3,1,[]),("E1",25,5,1,["C1"]),("E2",28,6,1,[]),
("F1",30,2,1,["D2"]),("F2",32,4,2,[]),("G1",35,8,1,["E1","F1"]),("G2",38,3,1,[]),("H1",40,5,1,["G2"]),
("H2",45,4,2,["G1"]),("I1",50,2,1,[]),("I2",52,6,1,["H1"]),("J1",55,3,1,[]),("J2",60,8,1,["H2","I2"])]
def run(Z=96,ymul=1,cap=3,delay=None,mode="skip",tie="id"):
    Y={t[0]:t[1]*ymul for t in T};X={t[0]:t[2] for t in T};R={t[0]:t[3] for t in T};P={t[0]:t[4] for t in T}
    if delay:X[delay[0]]+=delay[1]
    start={};end={};t=0
    order=sorted(X,key=lambda i:(Z-Y[i],i))
    while len(end)<len(X) or any(e>t for e in end.values()) and False:
        if len(start)==len(X):break
        used=sum(R[i] for i in start if end[i]>t)
        for i in order:
            if i in start:continue
            if all(p in end and end[p]<=t for p in P[i]):
                if used+R[i]<=cap:
                    start[i]=t;end[i]=t+X[i];used+=R[i]
                elif mode=="block":break
        t+=1
    return start,end,Y
def stats(start,end,Y,Z=96):
    mk=max(end.values());miss=[i for i in end if Z-end[i]-Y[i]<0]
    return mk,miss
if __name__=="__main__":
    for mode in("skip","block"):
        for lab,kw in [("006",dict()),("D9",dict(ymul=2)),("D10",dict(ymul=2,cap=2)),("D8",dict(Z=86))]:
            for dl in (None,("C1",4)):
                s,e,Y=run(delay=dl,mode=mode,**kw);Z=kw.get("Z",96)
                print(mode,lab,dl,stats(s,e,Y,Z),"F2",s["F2"],e["F2"])
