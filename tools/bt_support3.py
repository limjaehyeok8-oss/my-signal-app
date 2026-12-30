# 지지선 터치 매수 + 손절(종가가 저점 -3% 아래로 마감하면 그날 종가에 정리) 규칙의 실제 성적. 미래 정보 안 씀. 구글 호출 없음
from bt_c_lib import *
HZ = (20, 60, 120)
def stat(lbl, v):
    v = np.array(v)
    if len(v) < 100: return "  %-34s 표본 부족 (%d건)" % (lbl, len(v))
    return "  %-34s %6d건 | " % (lbl, len(v)) + " | ".join("%d일 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -10%%↓ %4.1f%% 최악10%% %+6.1f%%" % (H, np.median(v[:, j]) * 100, v[:, j].mean() * 100, (v[:, j] > 0).mean() * 100, (v[:, j] < -0.10).mean() * 100, np.percentile(v[:, j], 10) * 100) for j, H in enumerate(HZ))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load()
    print("# 지지선 터치 매수(다음 날 종가) · 규칙: 종가가 저점의 -3% 아래로 마감하면 그날 종가에 정리, 아니면 H거래일 보유")
    print("# 비교: 같은 매수인데 손절 없이 H일 보유 · 아무 날 사서 H일 보유\n⚠ 앱의 지지선 계산이 아니라 스윙 저점 근사 · 손절 체결가는 그날 종가로 가정(갭하락이면 실제는 더 나쁨) · 상장폐지 종목 없음")
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]; A = []; B = []; C = []; up = []; stops = [0, 0]
        for t, s0 in S.items():
            lo = s0["Low"].values.astype(float); cl = s0["Close"].values.astype(float); n = len(cl); m200 = pd.Series(cl).rolling(200).mean().values
            for i in range(250, n - 130, 7): C.append([cl[i + H] / cl[i] - 1 for H in HZ])
            for i in range(5, n - 130):
                if lo[i] != lo[i - 5:i + 6].min(): continue
                j = i + 5; L = lo[i]
                if cl[j] < L * 1.03 or j < 220 or np.isnan(m200[j]): continue
                k = -1
                for q in range(j + 1, min(n - 130, j + 41)):
                    if cl[q] < L * 0.97: break
                    if lo[q] <= L * 1.01: k = q; break
                if k < 0 or k + 1 + 120 >= n: continue
                e = k + 1; r0 = []; r1 = []
                for H in HZ:
                    r0.append(cl[e + H] / cl[e] - 1); out = None
                    for q in range(e + 1, e + H + 1):
                        if cl[q] < L * 0.97: out = cl[q] / cl[e] - 1; break
                    r1.append(out if out is not None else r0[-1])
                    if H == 60: stops[0] += 1; stops[1] += out is not None
                A.append(r1); B.append(r0)
                if cl[k] > m200[k] and m200[k] > m200[k - 20]: up.append(r1)
        print("\n===== %s =====" % nm)
        print(stat("터치 매수 + 손절(-3%)", A)); print(stat("터치 매수 + 손절 (장기 상승 중)", up)); print(stat("터치 매수, 손절 없이", B)); print(stat("아무 날 매수, 손절 없이", C))
        print("  60일 안에 손절된 비율 %.0f%%" % (stops[1] * 100 / max(stops[0], 1)))
try: main()
except Exception:
    import traceback; print(traceback.format_exc())
