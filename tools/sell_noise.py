# 차트 ▼매도(하이킨아시 음봉 전환 + 20일선 아래)가 우상향 중에 자잘하게 뜨는 문제: 매수(▲)는 그대로 두고 매도 기준만 바꿔 비교
# 신호 = 그날 종가, 체결 = 다음 날 시가, 수수료 한쪽 0.25%. 고르기 = 2007~16, 확인 = 2017~26. 미리 정한 안만 비교
# 헛매도 = 판 값보다 비싸게 다시 산 비율(= 안 팔았으면 더 나았던 매도)
import sys, warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore"); FEE = .0025
ns = {}; exec(open("tools/gc_slope.py", encoding="utf-8").read().split("FEE = 0.0025")[0], ns); WIDE = sorted(set(ns["T"])); CO = ["Open", "High", "Low", "Close"]
def prep(x):
    o, h, l, c = [x[k].values.astype(float) for k in CO]; n = len(c); hc = (o+h+l+c)/4; ho = np.empty(n); ho[0] = (o[0]+c[0])/2
    for i in range(1, n): ho[i] = (ho[i-1]+hc[i-1])/2
    g = hc > ho; S = pd.Series(c); m = {k: S.rolling(k).mean().values for k in (20, 50, 100, 200)}
    tr = np.maximum(h-l, np.maximum(abs(h-np.r_[c[0], c[:-1]]), abs(l-np.r_[c[0], c[:-1]]))); atr = pd.Series(tr).rolling(14).mean().values
    wk = x.index.to_period("W-FRI"); fri = np.r_[wk[1:] != wk[:-1], True]; pg = np.r_[False, g[:-1]]
    up50 = m[50] > np.r_[np.full(10, np.nan), m[50][:-10]]
    return dict(o=o, c=c, n=n, flipR=~g & pg, be=g & ~pg & (c > m[20]), m=m, atr=atr, fri=fri, up50=up50, yr=x.index.year.values, ix=x.index)
def line(c, m, k): return c < m[k]
V = {"0 지금(음봉 전환+20일선↓)": lambda d: d["flipR"] & (d["c"] < d["m"][20]),
     "1 음봉 전환+50일선↓": lambda d: d["flipR"] & (d["c"] < d["m"][50]),
     "2 음봉 전환+100일선↓": lambda d: d["flipR"] & (d["c"] < d["m"][100]),
     "3 지금+단 50일선 위·상승중이면 무시": lambda d: d["flipR"] & (d["c"] < d["m"][20]) & ~((d["c"] > d["m"][50]) & d["up50"]),
     "4 20일선 -3%↓": lambda d: d["c"] < d["m"][20]*.97,
     "5 50일선 -3%↓": lambda d: d["c"] < d["m"][50]*.97,
     "6 금요일 50일선↓": lambda d: d["fri"] & (d["c"] < d["m"][50]),
     "7 금요일 20주선(100일)↓": lambda d: d["fri"] & (d["c"] < d["m"][100]),
     "8 금요일 200일선↓": lambda d: d["fri"] & (d["c"] < d["m"][200]),
     "9 고점 -ATR×4": "atr", "10 고점 -20%": "tr20"}
def sim(d, v, filt):                                  # filt: 매수도 같은 선 위에서만 (안 그러면 사자마자 팔림)
    f = V[v]; c, n = d["c"], d["n"]; se = f(d) if callable(f) else None; be = d["be"]
    K = {"1": 50, "2": 100, "5": 50, "6": 50, "7": 100, "8": 200}.get(v.split()[0]) if filt else None
    if K: be = be & (c > d["m"][K])
    tr = []; i = 0; E = np.where(be)[0]; X = np.where(se)[0] if se is not None else None; p = 0
    while True:
        q = np.searchsorted(E, p); 
        if q >= len(E) or E[q] >= n-1: break
        b = E[q]
        if X is not None: w = np.searchsorted(X, b+1); s = X[w] if w < len(X) else n-1
        else:
            pk = np.maximum.accumulate(c[b:]); hit = c[b:] < (pk - 4*d["atr"][b:] if f == "atr" else pk*.8); hit[0] = False; z = np.argmax(hit); s = b+z if hit[z] else n-1
        tr.append((b, min(s, n-1))); p = s+1
        if s >= n-1: break
    return tr
def study(title, DD):
    print(f"\n\n##### {title} · {len(DD)}종목")
    for pn, a, b in (("고르기 07~16", 2007, 2016), ("확인 17~26", 2017, 2026)):
        print(f"\n[{pn}] 종목당 1년 매도 수 | 헛매도 | 10일 안에 판 비율 | 거래당 승률 평균 보유일 | 똑같이 나눠 산 계좌: 연수익 낙폭"); 
        idx = pd.DatetimeIndex(sorted(set().union(*[set(d["ix"][(d["yr"] >= a) & (d["yr"] <= b)]) for d in DD]))); pos = {t: i for i, t in enumerate(idx)}
        for v in ["보유만"] + list(V):
            for filt in ((False, True) if v.split()[0] in ("1", "2", "5", "6", "7", "8") else (False,)):
                R = []; N = Y = bad = re_ = 0; sm = np.zeros(len(idx)); ct = np.zeros(len(idx))
                for d in DD:
                    w = (d["yr"] >= a) & (d["yr"] <= b)
                    if w.sum() < 250: continue
                    o, c, n = d["o"], d["c"], d["n"]; r = np.zeros(n); pc = np.r_[c[0], c[:-1]]; Y += w.sum()/252
                    if v == "보유만": r = c/pc-1
                    else:
                        T = sim(d, v, filt)
                        for q, (x, s) in enumerate(T):
                            e = x+1; z = min(s+1, n-1); r[e] = c[e]/o[e]-1-FEE
                            if z > e: r[e+1:z] = c[e+1:z]/c[e:z-1]-1; r[z] = o[z]/c[z-1]-1-FEE
                            if w[x]:
                                px = o[z]; R.append((px*(1-FEE)/(o[e]*(1+FEE))-1, z-e)); N += s < n-1
                                if q+1 < len(T): re_ += 1; bad += o[T[q+1][0]+1] > px
                    r = np.clip(r, -.9, 3); k = np.array([pos[t] for t in d["ix"][w]]); sm[k] += r[w]; ct[k] += 1
                eq = np.cumprod(1+sm/np.maximum(ct, 1)); cg = (eq[-1]**(252/len(eq))-1)*100; dd = (eq/np.maximum.accumulate(eq)-1).min()*100
                if v == "보유만": print(f"  {'(안 팔고 보유만)':34s} 연 {cg:.1f}% 낙폭 {dd:.0f}%"); continue
                R = np.array(R); print(f"  {v + (' [매수도 그 선 위]' if filt else ''):34s} {N/Y:4.1f}번 | {bad/max(re_,1)*100:3.0f}% | {(R[:,1]<=10).mean()*100:3.0f}% | {(R[:,0]>0).mean()*100:3.0f}% {R[:,0].mean()*100:5.2f}% {R[:,1].mean():4.0f}일 | {cg:5.1f}% {dd:4.0f}%")
        sys.stdout.flush()
DD = []
def get(L, start="2005-01-01"):
    out = {}
    for i in range(0, len(L), 40):
        try: d = yf.download(L[i:i+40], start=start, auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in L[i:i+40]:
            try: x = d[t][CO].dropna()
            except Exception: continue
            if len(x) > 60: out[t] = x
    return out
study("넓은 목록", [prep(x) for x in get(WIDE).values() if len(x) > 400])
sys.path.insert(0, "tools"); from bt_c_lib import load
G = []
for t, x in load()["G"]["미국 아무 종목(추첨)"][1].items():
    f = x["Adj Close"]/x.Close; y = pd.DataFrame({k: x[k]*f for k in CO}).dropna(); y = y[y.index >= "2005-01-01"]
    if len(y) > 400: G.append(prep(y))
study("무작위 상장", G)
print("\n\n##### 화면에 보이던 종목: 최근 1년6개월(390봉) 안 매도 날짜")
for t, x in get(["NTSK", "SAIL", "PLTR", "SHOP", "S"]).items():
    d = prep(x); print(f"\n{t} (상장 뒤 {d['n']}봉)")
    for v in V:
        try: print(f"  {v:34s}", " ".join(str(d["ix"][s].date())[2:] for b, s in sim(d, v, False) if s < d["n"]-1 and s >= d["n"]-390))
        except Exception as e: print("  ", v, e)
