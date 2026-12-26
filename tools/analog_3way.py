# 3시나리오(상승/횡보/하락) 중 이웃에서 가장 많은 쪽을 예측으로 -> 실제와 맞는지 (시간순서 지킴, analog_lib2)
import json, numpy as np
lib=json.load(open("data/analog_lib2.py.txt"));R=np.array(lib["rows"],float);T=R[:,0].astype(int);YM=R[:,1].astype(int);X=R[:,2:14];F=R[:,14:]/1000
sd=np.array(lib["sd"]);W=np.array([.6]*8+[1.5]*4);mo=(YM//100)*12+YM%100;fk=lib["fk"]
test=np.where(YM>=201501)[0];rng=np.random.default_rng(5);test=rng.choice(test,min(4000,len(test)),replace=False)
TH={1:.03,5:.06,12:.10}; names={1:"4주",5:"12주",12:"26주"}
def cls(v,t): return np.where(v>t,2,np.where(v<-t,0,1))   # 0하락 1횡보 2상승
rec=[]
for q in test:
    ok=np.where(mo<=mo[q]-7)[0]; d=(W*((X[ok]-X[q])/sd)**2).sum(1); o=ok[np.argsort(d)]; pick=[]
    for j in o[:600]:
        if any(T[j]==T[p] and abs(mo[j]-mo[p])<4 for p in pick): continue
        pick.append(j)
        if len(pick)>=40: break
    r={}
    for k,t in TH.items():
        sh=np.bincount(cls(F[pick,k],t),minlength=3)/len(pick); r[k]=(sh,int(cls(F[q,k:k+1],t)[0]))
    rec.append(r)
print(f"검증 {len(rec)}건 · 2015년 이후 · 이웃 40개 · 3시나리오 = 상승/횡보/하락\n")
for k,t in TH.items():
    sh=np.array([r[k][0] for r in rec]);ac=np.array([r[k][1] for r in rec]);pr=sh.argmax(1)
    base=np.bincount(ac,minlength=3)/len(ac);bl=base.argmax()
    print(f"■ {names[k]} 뒤 (±{int(t*100)}% 기준) | 실제 비율: 하락 {base[0]*100:.0f}% 횡보 {base[1]*100:.0f}% 상승 {base[2]*100:.0f}%")
    print(f"   가장 높은 시나리오 적중 {(pr==ac).mean()*100:.1f}% | 늘 '{['하락','횡보','상승'][bl]}'만 찍으면 {(ac==bl).mean()*100:.1f}%")
    top=sh.max(1)
    for lo,hi in [(0,.4),(.4,.5),(.5,.6),(.6,1.01)]:
        m=(top>=lo)&(top<hi)
        if m.sum()>30: print(f"   1등 비율 {int(lo*100)}~{int(min(hi,1)*100)}% n={m.sum():4d} 적중 {(pr[m]==ac[m]).mean()*100:4.1f}%")
    for c,nm in [(0,"하락"),(1,"횡보"),(2,"상승")]:
        m=pr==c
        if m.sum()>30: print(f"   '{nm}' 예측 n={m.sum():4d} 적중 {(ac[m]==c).mean()*100:4.1f}%")
    print()

print("=== 평소 비율 대비(상대) 1등으로 고르면 ===")
for k,t in TH.items():
    sh=np.array([r[k][0] for r in rec]);ac=np.array([r[k][1] for r in rec]);base=np.bincount(ac,minlength=3)/len(ac)
    pr=(sh/base).argmax(1)
    print(f"{names[k]}: 예측 분포 하락 {(pr==0).mean()*100:.0f}% 횡보 {(pr==1).mean()*100:.0f}% 상승 {(pr==2).mean()*100:.0f}% | 적중 {(pr==ac).mean()*100:.1f}%", " | ".join(f"'{n}'예측 적중 {(ac[pr==c]==c).mean()*100:.0f}%" for c,n in enumerate(["하락","횡보","상승"])))
