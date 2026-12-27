# 승률 높이기 실험: 같은 앱 매수 신호(하이킨아시)에서 (1) 200일선 위일 때만 사기 (2) 파는 규칙을 느슨하게(20일선 -3% / 50일선 아래 / 60일 보유 후 정리) 바꿔 거래별 승률 비교
import re, warnings, yfinance as yf, pandas as pd, numpy as np
warnings.filterwarnings("ignore")
src = open("gs/KrEtf.gs", encoding="utf8").read()
rows = re.findall(r'\["(\w{6})",\s*"([^"]+)",\s*"([^"]+)"\]', src)
seen = set(); etfs = []
for c, n, g in rows:
    if c in seen: continue
    seen.add(c); etfs.append((c, n, g))
BOND = re.compile(r"채권|국고채|금리|CD|KOFR|머니마켓|통안채")
def ha(o, h, l, c):
    hc = (o + h + l + c) / 4; ho = np.zeros(len(c)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return ho, hc
EXITS = ["앱 매도신호", "20일선 -3% 이탈", "50일선 이탈", "60일 보유 후 정리"]
def trades(df, need200, ex):
    o, h, l, c = [df[k].values.astype(float) for k in ("Open", "High", "Low", "Close")]; n = len(c)
    if n < 260: return []
    ho, hc = ha(o, h, l, c); s = pd.Series(c); ma = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
    out = []; hold = False; ent = 0; entI = 0
    for k in range(1, n - 1):
        if np.isnan(ma[k]) or np.isnan(m200[k]): continue
        g = hc[k] > ho[k]; pg = hc[k - 1] > ho[k - 1]
        if not hold:
            if g and not pg and c[k] > ma[k] and (not need200 or c[k] > m200[k]): hold = True; ent = o[k + 1]; entI = k + 1
        else:
            e = False
            if ex == 0: e = (not g) and pg and c[k] < ma[k]
            elif ex == 1: e = c[k] < ma[k] * 0.97
            elif ex == 2: e = (not np.isnan(m50[k])) and c[k] < m50[k]
            else: e = (k + 1 - entI) >= 60
            if e: out.append((o[k + 1] / ent - 1, k + 1 - entI)); hold = False
    return out
def summ(name, T):
    if not T: print("  %-30s 거래 없음" % name); return
    r = np.array([t[0] for t in T]) * 100; d = np.array([t[1] for t in T])
    print("  %-30s 거래 %4d · 승률 %4.1f%% · 평균 %+5.2f%% · 중앙 %+5.2f%% · 최악 %+6.1f%% · 평균 보유 %3.0f일" % (name, len(r), (r > 0).mean() * 100, r.mean(), np.median(r), r.min(), d.mean()))
R = {}; ok = 0
for c, n, g in etfs:
    try:
        df = yf.download(c + ".KS", start="2005-01-01", auto_adjust=True, progress=False)
        df.columns = [x[0] if isinstance(x, tuple) else x for x in df.columns]; df = df.dropna(subset=["Open", "High", "Low", "Close"])
        if len(df) < 260: continue
        grp = "채권·금리" if (BOND.search(n) or "채권" in g) else "주식형"; ok += 1
        for n2 in (False, True):
            for ex in range(4): R.setdefault((grp, n2, ex), []).extend(trades(df, n2, ex))
    except Exception: pass
print("한국 ETF %d개 · 신호 다음날 시가 체결 · 수수료·세금 제외" % ok)
for grp in ("채권·금리", "주식형"):
    for n2 in (False, True):
        print("\n[%s · %s]" % (grp, "200일선 위에서만 매수" if n2 else "매수 조건 그대로"))
        for ex in range(4): summ(EXITS[ex], R.get((grp, n2, ex), []))
