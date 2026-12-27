# 보유 기간별 성적: 앱 하이킨아시 매수 신호(200일선 위) 다음 날 시가에 사서 N거래일 뒤 시가에 팔기. 한국 ETF 전체
import re, warnings, yfinance as yf, pandas as pd, numpy as np
warnings.filterwarnings("ignore")
src = open("gs/KrEtf.gs", encoding="utf8").read()
rows = re.findall(r'\["(\w{6})",\s*"([^"]+)",\s*"([^"]+)"\]', src)
seen = set(); etfs = []
for c, n, g in rows:
    if c in seen: continue
    seen.add(c); etfs.append((c, n, g))
BOND = re.compile(r"채권|국고채|금리|CD|KOFR|머니마켓|통안채")
HOLD = [20, 60, 120, 250]
def run(df):
    o, h, l, c = [df[k].values.astype(float) for k in ("Open", "High", "Low", "Close")]; n = len(c)
    hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    s = pd.Series(c); ma = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
    res = {H: [] for H in HOLD}
    for k in range(1, n - 1):
        if np.isnan(ma[k]) or np.isnan(m200[k]): continue
        if (hc[k] > ho[k]) and not (hc[k - 1] > ho[k - 1]) and c[k] > ma[k] and c[k] > m200[k]:
            for H in HOLD:
                if k + 1 + H < n: res[H].append(o[k + 1 + H] / o[k + 1] - 1)
    return res
R = {}; ok = 0
for c, n, g in etfs:
    try:
        df = yf.download(c + ".KS", start="2005-01-01", auto_adjust=True, progress=False)
        df.columns = [x[0] if isinstance(x, tuple) else x for x in df.columns]; df = df.dropna(subset=["Open", "High", "Low", "Close"])
        if len(df) < 300: continue
        grp = "채권·금리" if (BOND.search(n) or "채권" in g) else "주식형"; ok += 1
        for H, v in run(df).items(): R.setdefault((grp, H), []).extend(v)
    except Exception: pass
print("한국 ETF %d개 · 신호(200일선 위) 다음날 시가 매수 → N거래일 뒤 시가 매도 · 수수료·세금 제외" % ok)
for grp in ("채권·금리", "주식형"):
    print("\n[%s]" % grp)
    for H in HOLD:
        r = np.array(R.get((grp, H), [])) * 100
        if len(r): print("  %3d거래일(약 %2d개월) 거래 %5d · 승률 %4.1f%% · 평균 %+6.2f%% · 중앙 %+6.2f%% · 최악 %+6.1f%% · 하위10%% %+6.1f%%" % (H, round(H / 21), len(r), (r > 0).mean() * 100, r.mean(), np.median(r), r.min(), np.percentile(r, 10)))
