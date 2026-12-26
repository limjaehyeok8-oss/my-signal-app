# lib2(특징12) vs lib3(특징16: 6개월·1년 추세, 3년 고점, 1년 저점 추가) 3시나리오 적중 비교
import json, numpy as np
TH={1:.03,5:.06,12:.10}; names={1:"4주",5:"12주",12:"26주"}
def run(path, nf, W):
    lib=json.load(open(path));R=np.array(lib["rows"],float);T=R[:,0].astype(int);YM=R[:,1].astype(int);X=R[:,2:2+nf];F=R[:,2+nf:]/1000
    sd=np.array(lib["sd"]);mo=(YM//100)*12+YM%100
    test=np.where(YM>=201501)[0];rng=np.random.default_rng(7);test=rng.choice(test,3000,replace=False)
    base={k:None for k in TH}; rec=[]
    for q in test:
        ok=np.where(mo<=mo[q]-7)[0]; d=(W*((X[ok]-X[q])/sd[:nf])**2).sum(1); o=ok[np.argsort(d)]; pick=[]
        for j in o[:600]:
            if any(T[j]==T[p] and abs(mo[j]-mo[p])<4 for p in pick): continue
            pick.append(j)
            if len(pick)>=40: break
        r={}
        for k,t in TH.items():
            c=lambda v: np.where(v>t,2,np.where(v<-t,0,1))
            r[k]=(np.bincount(c(F[pick,k]),minlength=3)/len(pick), int(c(F[q,k:k+1])[0]))
        rec.append(r)
    out=[]
    for k,t in TH.items():
        sh=np.array([r[k][0] for r in rec]);ac=np.array([r[k][1] for r in rec]);b=np.bincount(ac,minlength=3)/len(ac)
        pr=(sh/b).argmax(1); out.append((names[k],(pr==ac).mean()*100,(ac[pr==0]==0).mean()*100,(ac[pr==2]==2).mean()*100,(pr==0).mean()*100))
    return out
W12=np.array([.6]*8+[1.5]*4)
print("lib2 (특징 12)"); [print("  %s 적중 %.1f%% | 하락예측 적중 %.0f%% 상승예측 적중 %.0f%% (하락예측 %.0f%%)"%o) for o in run("data/analog_lib2.py.txt",12,W12)]
for nm,w2 in [("추세 가중 1.0",1.0),("추세 가중 2.0",2.0)]:
    W16=np.array([.6]*8+[1.5]*4+[w2]*4)
    print("lib3 (특징 16,",nm+")"); [print("  %s 적중 %.1f%% | 하락예측 적중 %.0f%% 상승예측 적중 %.0f%% (하락예측 %.0f%%)"%o) for o in run("data/analog_lib3.py.txt",16,W16)]
