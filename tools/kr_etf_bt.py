# 주봉 7SMMA가 40주선(=200일선)을 위로 뚫을 때 사는 장기 매수 사례 (주봉 기준). 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
import re
txt = open("gs/KrEtf.gs", encoding="utf8").read()
ents = re.findall(r'\["([0-9A-Z]{6})",\s*"([^"]+)",\s*"([^"]+)"\]', txt)
seen = {}; 
for c, n, g in ents: seen.setdefault(c, (n, g))
FEE = 0.0025
def smma(a, p=7):
    o = np.full(len(a), np.nan)
    if len(a) < p: return o
    o[p-1] = a[:p].mean()
    for i in range(p, len(a)): o[i] = (o[i-1]*(p-1)+a[i])/p
    return o
codes = list(seen); rows = []; status = []; nodata = []
for i in range(0, len(codes), 25):
    part = [c + ".KS" for c in codes[i:i+25]]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        code = t[:-3]; nm, gr = seen[code]
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.Close > 0]
            if len(x) < 330: nodata.append((code, nm, len(x))); continue
        except Exception: nodata.append((code, nm, 0)); continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        lo55 = pd.Series(l).rolling(55).min().shift(1).values
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna(); wn = len(W)
        wpos = pd.Series(np.arange(n), index=x.index).resample("W-FRI").last().dropna().astype(int).values
        wc = W.Close.values; wm = smma(wc); w40 = pd.Series(wc).rolling(40).mean().values
        q = 41; last = None
        while q < wn-1:
            if wm[q] > w40[q] and wm[q-1] <= w40[q-1]:
                j = int(wpos[q])
                if j >= n-2: q += 1; continue
                e0 = j+1; ep = o[e0]; k = e0
                while k < n-1 and not (c[k] < lo55[k]): k += 1
                done = k < n-1; ex = min(k+1, n-1)
                r = (o[ex]/ep*(1-FEE)**2-1)*100 if done else (c[-1]/ep-1)*100
                rows.append({"code": code, "nm": nm, "gr": gr, "d": str(x.index[j].date()), "r": r, "dn": done, "hold": ex-e0})
                last = (str(x.index[j].date()), done, r)
                qe = int(np.searchsorted(wpos, ex)); q = max(q+1, min(qe, wn-1)+1)
            else: q += 1
        status.append((code, nm, gr, len(x), last))
df = pd.DataFrame(rows)
print("ETF 총", len(codes), "· 데이터 부족/없음", len(nodata), "· 시험 대상", len(status), "· 매수 신호가 한 번이라도 난 ETF", df.code.nunique() if len(df) else 0)
if len(df):
    d = df[df.dn]
    print("종료된 거래", len(d), "승률 %.0f%%" % ((d.r>0).mean()*100), "평균 %+.1f%%" % d.r.mean(), "중앙값 %+.1f%%" % d.r.median(), "평균보유 %.0f일" % d.hold.mean(), "최악 %+.1f%%" % d.r.min(), "최고 %+.1f%%" % d.r.max())
    print("진행 중(아직 안 판 것)", int((~df.dn).sum()))
    print("--- 묶음별 (종료 거래)")
    for g, z in d.groupby("gr"): print("%-14s n%3d 승률%3.0f%% 평균%+6.1f%% 중앙%+6.1f%%" % (g, len(z), (z.r>0).mean()*100, z.r.mean(), z.r.median()))
    print("--- 연도별 (종료 거래, 매수 연도)")
    d = d.assign(y=d.d.str[:4])
    for y, z in d.groupby("y"): print(y, "n%d" % len(z), "승률%.0f%%" % ((z.r>0).mean()*100), "평균%+.1f%%" % z.r.mean())
    print("--- 지금 보유 중 (신호 후 아직 안 판)")
    for _, r in df[~df.dn].iterrows(): print(r.code, r.nm, "매수일", r.d, "현재 %+.1f%%" % r.r)
    print("--- 종목별 평균 상위5 / 하위5 (종료 거래 2건 이상)")
    s = d.groupby(["code","nm"]).r.agg(["count","mean"]); s = s[s["count"]>=2].sort_values("mean")
    print(s.head(5).round(1).to_string()); print(s.tail(5).round(1).to_string())
print("--- 데이터 부족(1.3년 미만) 예:", [(a,b) for a,b,c in nodata][:8])
