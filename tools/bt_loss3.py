# bt_loss.py 와 같은 시험을 나스닥·NYSE 보통주 전체로 (표본을 늘리려고). 500개씩 나눠 받고, 살 때 하루 거래대금도 적어 둠
from bt_loss import *
import bt_rec
def ci(v, c):                                                     # 종목을 통째로 다시 뽑아서(같은 회사가 여러 번 나오는 걸 감안) 중앙값이 흔들리는 범위
    g = [x[c].values for _, x in v.groupby("t")]; r = np.random.default_rng(5); n = len(g)
    m = [np.median(np.concatenate([g[k] for k in r.integers(0, n, n)])) * 100 for _ in range(500)]; return np.percentile(m, 5), np.percentile(m, 95)
def main():
    head1(); print("나스닥·NYSE 보통주 전체 (우선주·워런트·스팩·ETF 뺌)"); L = []
    for u, etf, tst in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6, 3), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4, 6)):
        for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
            p = ln.split("|")
            if len(p) > 6 and p[etf] != "Y" and p[tst] != "Y" and p[0].isalpha() and len(p[0]) <= 5 and not re.search(r"Warrant|Unit|Right|Preferred|Notes|Acquisition", p[1]): L.append(p[0])
    L = sorted(set(L)); random.seed(23); random.shuffle(L); P, np_, nu = [], 0, 0; t0 = time.time()
    for k in range(0, len(L), 500):
        if time.time() - t0 > 70 * 60: print("⚠ 시간이 모자라 %d개까지만 봄" % k); break
        S = bt_rec.fetch(L[k:k+500]); np_ += len(S); d, u = build(S); nu += u
        dv = {t: (S[t]["Close"] * S[t]["Volume"]).rolling(20).mean() for t in d.t.unique()} if len(d) else {}
        if len(d): d["dv"] = [dv[t].iloc[j] for t, j in zip(d.t, d.j)]; P.append(d)      # 사기 전날까지 20일 평균 (나중 정보 안 씀)
        print("  %d/%d · 가격 %d · 실적 %d · %.0f분" % (k + 500, len(L), np_, nu, (time.time() - t0) / 60), file=sys.stderr, flush=True)
    d = pd.concat(P)
    for nm, f in (("전체", d.y > 0), ("하루 거래대금 500만 달러↑ (살 때 20일 평균)", d.dv >= 5e6), ("하루 거래대금 5,000만 달러↑", d.dv >= 5e7)):
        x = d[f]; print("\n===== %s · 목록 %d개 중 가격 %d · 실적 %d · 표본 %d건 =====" % (nm, len(L), np_, nu, len(x))); show(x)
        print("\n[1년 뒤 중앙값이 흔들리는 범위 (종목을 다시 뽑아 500번)]")
        for b in range(4):
            v = x[x.b == b].dropna(subset=["r252"])
            if len(v) >= 100: print("  %-22s %+.1f%% ~ %+.1f%%" % ((K[b],) + ci(v, "r252")))
if __name__ == "__main__": main()
