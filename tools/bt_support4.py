# 지지선 터치 + 추가 조건(반등 확인)을 붙이면 나아지나. 터치한 날 종가까지 보고 다음 날 종가에 매수. 구글 호출 없음
from bt_c_lib import *
HZ = (20, 60)
def stat(lbl, v):
    v = np.array(v)
    if len(v) < 150: return "  %-36s 표본 부족 (%d건)" % (lbl, len(v))
    return "  %-36s %6d건 | " % (lbl, len(v)) + " | ".join("%d일 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -10%%↓ %4.1f%%" % (H, np.median(v[:, j]) * 100, v[:, j].mean() * 100, (v[:, j] > 0).mean() * 100, (v[:, j] < -0.10).mean() * 100) for j, H in enumerate(HZ))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load()
    print("# 지지선 터치(스윙 저점 +1% 안으로 내려온 첫날) + 추가 조건. 매수 = 터치 다음 날 종가, 손절 없이 20·60일 보유. 비교 = 아무 날 매수")
    print("⚠ 스윙 저점 근사 · 상장폐지 종목 없음 · 조건을 많이 붙일수록 표본이 줄어 우연이 섞여요")
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]; K = ["터치만", "+ 터치일 양봉(종가>시가)", "+ 터치일 저점 위로 마감(종가≥저점)", "+ 하이킨아시 양봉 전환", "+ 거래량 20일평균 1.5배↑", "+ 양봉 + 저점 위 + 거래량↑", "+ 양봉 + 저점 위 + 장기상승", "아무 날 매수"]; G = {k: [] for k in K}
        for t, s0 in S.items():
            try:
                lo = s0["Low"].values.astype(float); hi = s0["High"].values.astype(float); op = s0["Open"].values.astype(float); cl = s0["Close"].values.astype(float); vo = s0["Volume"].values.astype(float)
            except Exception: continue
            n = len(cl); m200 = pd.Series(cl).rolling(200).mean().values; va = pd.Series(vo).rolling(20).mean().values
            hc = (op + hi + lo + cl) / 4; ho = np.zeros(n); ho[0] = (op[0] + cl[0]) / 2
            for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
            gr = hc > ho
            for i in range(250, n - 130, 7): G["아무 날 매수"].append([cl[i + H] / cl[i] - 1 for H in HZ])
            for i in range(5, n - 130):
                if lo[i] != lo[i - 5:i + 6].min(): continue
                j = i + 5; L = lo[i]
                if cl[j] < L * 1.03 or j < 220 or np.isnan(m200[j]): continue
                k = -1
                for q in range(j + 1, min(n - 130, j + 41)):
                    if cl[q] < L * 0.97: break
                    if lo[q] <= L * 1.01: k = q; break
                if k < 0 or k + 1 + 60 >= n: continue
                e = k + 1; r = [cl[e + H] / cl[e] - 1 for H in HZ]
                bull = cl[k] > op[k]; above = cl[k] >= L; ha = bool(gr[k] and not gr[k - 1]); vol = (not np.isnan(va[k])) and va[k] > 0 and vo[k] >= 1.5 * va[k]; lt = cl[k] > m200[k] and m200[k] > m200[k - 20]
                G["터치만"].append(r)
                if bull: G["+ 터치일 양봉(종가>시가)"].append(r)
                if above: G["+ 터치일 저점 위로 마감(종가≥저점)"].append(r)
                if ha: G["+ 하이킨아시 양봉 전환"].append(r)
                if vol: G["+ 거래량 20일평균 1.5배↑"].append(r)
                if bull and above and vol: G["+ 양봉 + 저점 위 + 거래량↑"].append(r)
                if bull and above and lt: G["+ 양봉 + 저점 위 + 장기상승"].append(r)
        print("\n===== %s =====" % nm)
        for k in K: print(stat(k, G[k]))
try: main()
except Exception:
    import traceback; print(traceback.format_exc())
