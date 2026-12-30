# 지지선(직전 스윙 저점) 터치 때 사서 20·60·120거래일 뒤 성적. 터치 때 장기 상승(200일선 위·200일선 상승)인지로 나눠 비교. 구글 호출 없음
from bt_c_lib import *
HZ = (20, 60, 120)
def line(lbl, v):
    if len(v) < 100: return "  %-30s 표본 부족 (%d건)" % (lbl, len(v))
    return "  %-30s %6d건 | " % (lbl, len(v)) + " | ".join("%d일 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -10%%↓ %4.1f%%" % (H, np.median(v[:, j]) * 100, v[:, j].mean() * 100, (v[:, j] > 0).mean() * 100, (v[:, j] < -0.10).mean() * 100) for j, H in enumerate(HZ))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load()
    print("# 지지선 터치(다음 날 종가 매수) 뒤 성적 · 스윙 저점(앞뒤5일 최저) 확정 후 3%↑ 위에 있다가 40일 안에 저점 +1% 안으로 내려온 첫날 · 터치 뒤 5일 안에 종가가 저점-3% 아래면 '깨짐'")
    print("⚠ 앱의 지지(단기/장기) 계산이 아니라 스윙 저점 근사 · 상장폐지 종목 없음")
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]; G = {k: [] for k in ("전체", "지킴", "깨짐", "장기상승 지킴", "장기상승 전체", "장기횡보·하락 전체", "기준(아무 날)")}
        for t, s0 in S.items():
            lo = s0["Low"].values.astype(float); cl = s0["Close"].values.astype(float); n = len(cl)
            m200 = pd.Series(cl).rolling(200).mean().values
            for i in range(250, n - 130, 7): G["기준(아무 날)"].append([cl[i + H] / cl[i] - 1 for H in HZ])
            for i in range(5, n - 130):
                if lo[i] != lo[i - 5:i + 6].min(): continue
                j = i + 5; L = lo[i]
                if cl[j] < L * 1.03 or j < 220 or np.isnan(m200[j]): continue
                k = -1
                for q in range(j + 1, min(n - 130, j + 41)):
                    if cl[q] < L * 0.97: break
                    if lo[q] <= L * 1.01: k = q; break
                if k < 0 or k + 1 + 120 >= n: continue
                e = k + 1; r = [cl[e + H] / cl[e] - 1 for H in HZ]; held = bool((cl[k:k + 6] >= L * 0.97).all())
                up = cl[k] > m200[k] and m200[k] > m200[k - 20]
                G["전체"].append(r); G["지킴" if held else "깨짐"].append(r)
                if up: G["장기상승 전체"].append(r); held and G["장기상승 지킴"].append(r)
                else: G["장기횡보·하락 전체"].append(r)
        print("\n===== %s =====" % nm)
        for k, v in G.items(): print(line(k, np.array(v)))
try: main()
except Exception:
    import traceback; print(traceback.format_exc())
