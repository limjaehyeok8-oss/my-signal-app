# 지지선(직전 저점, 앞뒤 5일 중 가장 낮은 날)이 만들어진 뒤: 다시 내려와 터치하는 비율, 터치 뒤 지켜졌는지·올랐는지. 구글 호출 없음
# ⚠ 앱의 '지지(단기/장기)' 선 계산을 그대로 쓴 게 아니라 '스윙 저점' 근사 · 상장폐지 종목 없음
from bt_c_lib import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load()
    print("# 지지선 터치 백테스트 (스윙 저점 = 앞뒤 5일 중 최저가, 확정 후 가격이 저점보다 3%↑ 위일 때만)")
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]; N = 0; T = 0; hold = 0; up5 = 0; up10 = 0; r10 = []; brk = 0
        for t, s0 in S.items():
            lo = s0["Low"].values.astype(float); hi = s0["High"].values.astype(float); cl = s0["Close"].values.astype(float); n = len(cl)
            for i in range(5, n - 60):
                if lo[i] != lo[i - 5:i + 6].min(): continue
                j = i + 5; L = lo[i]
                if cl[j] < L * 1.03: continue
                N += 1; k = -1
                for q in range(j + 1, min(n, j + 41)):
                    if cl[q] < L * 0.97: break
                    if lo[q] <= L * 1.01: k = q; break
                if k < 0: continue
                T += 1
                if (cl[k:k + 6] >= L * 0.97).all(): hold += 1
                else: brk += 1
                if hi[k + 1:k + 11].max() >= L * 1.05 and (cl[k:k + 6] >= L * 0.97).all(): up5 += 1
                if k + 10 < n: r10.append(cl[k + 10] / cl[k] - 1)
        r = np.array(r10); sys.stdout.flush()
        print("\n===== %s =====" % nm)
        print("저점 %d개 | 40일 안에 다시 내려와 터치 %d (%.0f%%)" % (N, T, T * 100 / max(N, 1)))
        print("터치한 뒤: 5일 안에 종가가 저점-3%% 아래로 깨짐 %.0f%% · 지켜짐 %.0f%% · 지키면서 10일 안에 +5%% 찍음 %.0f%% | 10일 뒤 중앙 %+.1f%% 평균 %+.1f%% 오름 %.0f%%" % (brk * 100 / max(T, 1), hold * 100 / max(T, 1), up5 * 100 / max(T, 1), np.median(r) * 100, r.mean() * 100, (r > 0).mean() * 100))
try: main()
except Exception as ex:
    import traceback; print(traceback.format_exc())
