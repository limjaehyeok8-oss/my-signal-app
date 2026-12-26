# 주봉 7SMMA가 40주선(=200일선)을 위로 뚫을 때 사는 장기 매수 사례 (주봉 기준). 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
import re
txt = open("gs/KrEtf.gs", encoding="utf8").read()
ents = re.findall(r'\["([0-9A-Z]{6})",\s*"([^"]+)",\s*"([^"]+)"\]', txt)
seen = {}
for c, n, g in ents: seen.setdefault(c, (n, g))
bond = {c: v for c, v in seen.items() if v[1] in ("🛡️ 채권·안전자산", "채권·금") and not re.search(r"금현물|머니마켓|CD|KOFR|SOFR|초단기|골드", v[0])}
longd = lambda n: bool(re.search(r"국고채10년|30년|53-09|스트립|중장기국|국고채 10|미국채", n))
COST = 0.001
def sma(a, p): return pd.Series(a).rolling(p).mean().values
def run(c, pos):                      # pos[i]=종가에 정한 보유 여부 → 다음날 수익에 적용
    r = np.r_[0, c[1:]/c[:-1]-1]; p = np.r_[0, pos[:-1]].astype(float)
    sw = np.abs(np.diff(np.r_[0, p])); eq = np.cumprod(1 + p*r - sw*COST)
    yrs = len(c)/245; cagr = (eq[-1]**(1/yrs)-1)*100
    mdd = (eq/np.maximum.accumulate(eq)-1).min()*100
    return cagr, mdd, sw.sum()/yrs, p.mean()*100
def ha_flags(o, h, l, c):
    n = len(c); hc = (o+h+l+c)/4; ho = np.zeros(n); ho[0] = (o[0]+c[0])/2
    for i in range(1, n): ho[i] = (ho[i-1]+hc[i-1])/2
    return hc > ho
def app_signal(o, h, l, c):
    n = len(c); g = ha_flags(o, h, l, c); ma = sma(c, 20); hold = False; out = np.zeros(n, bool)
    for k in range(1, n):
        if np.isnan(ma[k]): continue
        be = g[k] and not g[k-1] and c[k] > ma[k]; se = (not g[k]) and g[k-1] and c[k] < ma[k]
        if not hold and be: hold = True
        elif hold and se: hold = False
        out[k] = hold
    return out
def strat(name, c, l):
    n = len(c); out = np.zeros(n, bool)
    if name == "보유": return np.ones(n, bool)
    if name == "200일선 위": out = c > sma(c, 200); return np.nan_to_num(out)
    if name == "120일선 위": out = c > sma(c, 120); return np.nan_to_num(out)
    if name == "3개월 상승": return np.r_[np.zeros(63, bool), c[63:] > c[:-63]]
    if name in ("55일저가 청산+20일고가 재진입", "고점-3% 청산+40일고가 재진입", "고점-2% 청산+20일고가 재진입"):
        lo55 = pd.Series(l).rolling(55).min().shift(1).values; hi20 = pd.Series(c).rolling(20).max().shift(1).values
        hi40 = pd.Series(c).rolling(40).max().shift(1).values; hi60 = pd.Series(c).rolling(60).max().values
        inn = True
        for i in range(60, n):
            if name.startswith("55"):
                if inn and c[i] < lo55[i]: inn = False
                elif not inn and c[i] > hi20[i]: inn = True
            elif name.startswith("고점-3"):
                if inn and c[i] < hi60[i]*0.97: inn = False
                elif not inn and c[i] > hi40[i]: inn = True
            else:
                if inn and c[i] < hi60[i]*0.98: inn = False
                elif not inn and c[i] > hi20[i]: inn = True
            out[i] = inn
        return out
names = ["보유", "앱 신호(매수↔매도)", "200일선 위", "120일선 위", "3개월 상승", "55일저가 청산+20일고가 재진입", "고점-3% 청산+40일고가 재진입", "고점-2% 청산+20일고가 재진입"]
res = {k: {"all": [], "long": []} for k in names}; used = []
codes = list(bond)
for i in range(0, len(codes), 25):
    part = [c + ".KS" for c in codes[i:i+25]]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        code = t[:-3]; nm = bond[code][0]
        try:
            x = df[t].dropna(subset=["Close","Low"]); x = x[x.Close > 0]
            if len(x) < 700: continue
        except Exception: continue
        c = x.Close.values; l = x.Low.values; O = x.Open.values; Hh = x.High.values; used.append((nm, len(x)))
        for k in names:
            v = run(c, app_signal(O, Hh, l, c) if k.startswith("앱") else strat(k, c, l)); res[k]["all"].append(v)
            if longd(nm): res[k]["long"].append(v)
print("대상 채권 ETF", len(used), "(2.8년 이상 기록) · 그중 장기채(10년·30년·중장기·미국채)", len(res["보유"]["long"]))
for grp, lab in (("all", "전체 채권 ETF"), ("long", "장기채만")):
    print("---", lab, "(중앙값: 연수익% / 최대낙폭% / 연 매매횟수 / 보유비중%)")
    for k in names:
        a = np.array(res[k][grp])
        if len(a): print("%-26s %+5.1f  %6.1f  %4.1f  %3.0f" % (k, np.median(a[:,0]), np.median(a[:,1]), np.median(a[:,2]), np.median(a[:,3])))
