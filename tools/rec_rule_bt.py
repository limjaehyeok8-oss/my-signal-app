# 오늘 살 후보(한국 ETF 추천) 규칙으로 산 경우: 200일선 위 · 3개월·1년 상승 · 고점 대비 -10% 이내 · 최근 3일 안에 하이킨아시 매수 신호 → 다음날 시가 매수, N거래일 보유. 아무 날에나 산 경우와 비교
import re, warnings, yfinance as yf, pandas as pd, numpy as np
warnings.filterwarnings("ignore")
src = open("gs/KrEtf.gs", encoding="utf8").read()
rows = re.findall(r'\["(\w{6})",\s*"([^"]+)",\s*"([^"]+)"\]', src)
seen = set(); etfs = []
for c, n, g in rows:
    if c in seen: continue
    seen.add(c); etfs.append((c, n, g))
BOND = re.compile(r"채권|국고채|금리|CD|KOFR|머니마켓|통안채"); EXC = re.compile(r"레버리지|인버스|곱버스|2X|선물")
HOLD = [20, 60, 120, 250]
R = {}; ok = 0
for code, nm, g in etfs:
    try:
        df = yf.download(code + ".KS", start="2005-01-01", auto_adjust=True, progress=False)
        df.columns = [x[0] if isinstance(x, tuple) else x for x in df.columns]; df = df.dropna(subset=["Open", "High", "Low", "Close"])
        if len(df) < 320: continue
        bond = bool(BOND.search(nm)) or "채권" in g
        if not bond and EXC.search(nm): continue
        grp = "채권·금리" if bond else "주식형"; ok += 1
        o, h, l, c = [df[k].values.astype(float) for k in ("Open", "High", "Low", "Close")]; n = len(c)
        hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
        for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
        s = pd.Series(c); ma = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values; hi = s.rolling(250).max().values
        hold = False; lastbuy = -99
        for k in range(251, n - 1):
            gk = hc[k] > ho[k]; pg = hc[k - 1] > ho[k - 1]
            be = gk and not pg and c[k] > ma[k]; se = (not gk) and pg and c[k] < ma[k]
            if not hold and be: hold = True; lastbuy = k
            elif hold and se: hold = False
            rec = hold and k - lastbuy <= 3 and c[k] > m200[k] and c[k] / c[k - 63] > 1 and c[k] / c[k - 250] > 1 and c[k] / hi[k] > 0.90
            for H in HOLD:
                if k + 1 + H < n:
                    r = o[k + 1 + H] / o[k + 1] - 1
                    R.setdefault((grp, H, "all"), []).append(r)
                    if rec: R.setdefault((grp, H, "rec"), []).append(r)
    except Exception: pass
print("한국 ETF %d개 · 다음날 시가 매수 → N거래일 뒤 시가 매도 · 수수료·세금 제외 (레버리지·인버스 제외)" % ok)
def line(lbl, r):
    r = np.array(r) * 100
    return "    %-26s 표본 %6d · 승률 %4.1f%% · 평균 %+6.2f%% · 중앙 %+6.2f%% · 하위10%% %+6.1f%%" % (lbl, len(r), (r > 0).mean() * 100, r.mean(), np.median(r), np.percentile(r, 10)) if len(r) else "    %s 없음" % lbl
for grp in ("채권·금리", "주식형"):
    print("\n[%s]" % grp)
    for H in HOLD:
        print("  보유 %d거래일(약 %d개월)" % (H, round(H / 21))); print(line("아무 날에나 사기", R.get((grp, H, "all"), []))); print(line("추천 조건에 맞는 날 사기", R.get((grp, H, "rec"), [])))
