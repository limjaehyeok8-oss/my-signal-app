# 앱 하이킨아시 신호(매수→매도) 성적: 한국 ETF 전체에서 신호대로 사고팔았을 때 거래별 승률. 비교: (A) 앱 신호만 / (B) 앱 신호 + 200일선 2일 이탈 + 손절(-5%, 채권·금리 -3%)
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
def trades(df, mode, bond):
    o, h, l, c = [df[k].values.astype(float) for k in ("Open", "High", "Low", "Close")]
    n = len(c)
    if n < 260: return []
    ho, hc = ha(o, h, l, c); ma = pd.Series(c).rolling(20).mean().values; m200 = pd.Series(c).rolling(200).mean().values
    out = []; hold = False; ent = 0; entI = 0
    for k in range(1, n - 1):
        if np.isnan(ma[k]): continue
        g = hc[k] > ho[k]; pg = hc[k - 1] > ho[k - 1]
        if not hold:
            if g and not pg and c[k] > ma[k]: hold = True; ent = o[k + 1]; entI = k + 1   # 신호는 종가 기준 → 다음 날 시가에 매수
        else:
            ex = None
            if (not g) and pg and c[k] < ma[k]: ex = "신호"
            elif mode == "B":
                if k >= 1 and not np.isnan(m200[k]) and c[k] < m200[k] and c[k - 1] < m200[k - 1]: ex = "200일선"
                elif c[k] / ent - 1 <= (-0.03 if bond else -0.05): ex = "손절"
            if ex: out.append((o[k + 1] / ent - 1, k + 1 - entI, ex)); hold = False
    return out
def summ(name, T):
    if not T: print("  %-26s 거래 없음" % name); return
    r = np.array([t[0] for t in T]) * 100; d = np.array([t[1] for t in T])
    print("  %-26s 거래 %4d · 승률 %4.1f%% · 평균 %+5.2f%% · 중앙 %+5.2f%% · 최악 %+6.1f%% · 평균 보유 %3.0f일 · 손익비 %.2f" % (name, len(r), (r > 0).mean() * 100, r.mean(), np.median(r), r.min(), d.mean(), (r[r > 0].mean() / abs(r[r <= 0].mean())) if (r <= 0).any() and (r > 0).any() else 0))
res = {"A": {"채권·금리": [], "주식형": []}, "B": {"채권·금리": [], "주식형": []}}; ok = 0
for c, n, g in etfs:
    try:
        df = yf.download(c + ".KS", start="2005-01-01", auto_adjust=True, progress=False)
        df.columns = [x[0] if isinstance(x, tuple) else x for x in df.columns]; df = df.dropna(subset=["Open", "High", "Low", "Close"])
        if len(df) < 260: continue
        bond = bool(BOND.search(n)) or "채권" in g; grp = "채권·금리" if bond else "주식형"; ok += 1
        for m in ("A", "B"): res[m][grp] += trades(df, m, bond)
    except Exception as e: pass
print("한국 ETF %d개 (상장 후 1년 이상) · 신호 다음날 시가 체결 · 수수료·세금 제외 · 분배금 포함(수정주가)" % ok)
for grp in ("채권·금리", "주식형"):
    print("\n[%s]" % grp); summ("A 앱 신호만", res["A"][grp]); summ("B 신호+200일선+손절", res["B"][grp])
    for m in ("A", "B"):
        T = res[m][grp]
        if T: print("    %s 청산 이유: %s" % (m, ", ".join("%s %d건" % (k, sum(1 for t in T if t[2] == k)) for k in ("신호", "200일선", "손절") if any(t[2] == k for t in T))))
