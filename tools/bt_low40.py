# 🍀 주봉 초저점(RSI14≤30 + 저가가 볼린저 하단 이하, 앱 판정과 같음) × 40주선 아래 몇 % 인가. 구글 호출 없음. 정보 제공용
import bt_hot as B
from bt_hot import *
BK = (("40주선 -30% 보다 위", -9, -.3), ("40주선 -30~-50%", -.5, -.3), ("40주선 -50% 이하", -99, -.5))
def rsiW(c, L=14):                                              # 앱 weeklyCd 의 rsiW 와 같은 계산
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        df = c[i] - c[i - 1]; up = max(df, 0); dn = max(-df, 0)
        if i <= L:
            g += up; l += dn
            if i < L: continue
            g /= L; l /= L
        else: g = (g * (L - 1) + up) / L; l = (l * (L - 1) + dn) / L
        r[i] = 100 if l == 0 else 100 - 100 / (1 + g / l)
    return r
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🍀 주봉 초저점 × 40주선 대비 위치. 신호 다음 주 시가에 샀다고 보고 13주·26주 성적 (배당 포함 조정가)")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음). 낮은 쪽은 망한 종목이 빠져서 특히 좋게 나온다")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    R = []
    for t, x in S.items():
        w = weekly(x); c, h, l = w["c"], w["h"], w["l"]; n = len(c)
        if n < 100: continue
        r14 = rsiW(c); s = pd.Series(c); mu = s.rolling(20).mean().values; sd = s.rolling(20).std().values; g = c / s.rolling(40).mean().values - 1
        low = (l <= mu - 2 * sd) & (r14 <= 30); st = low & ~np.r_[False, low[:-1]]
        for i in range(41, n - 26):
            if np.isnan(g[i]): continue
            e = w["ao"][i + 1]; ac = w["ac"]
            R.append(dict(t=t, d=w["d"][i], g=g[i], st=bool(st[i]), lo=bool(low[i]), f13=(ac[i + 13] / e - 1) * 100, f26=(ac[i + 26] / e - 1) * 100, mn=(w["al"][i + 1:i + 14].min() / e - 1) * 100, mx=(w["ah"][i + 1:i + 14].max() / e - 1) * 100))
    D = pd.DataFrame(R); print("종목 %d개 · 주 %d개 · 초저점 처음 뜬 주 %d건" % (D.t.nunique(), len(D), D.st.sum()))
    def line(nm, q):
        if len(q) < 5: print("   %-26s %6d건 표본 부족" % (nm, len(q))); return
        print("   %-26s %6d건 | 13주 뒤 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% | 26주 뒤 중앙 %+5.1f%% 오름 %3.0f%% | 13주 안 -20%%↓ %3.0f%% -30%%↓ %3.0f%% | +20%%↑ %3.0f%% +50%%↑ %3.0f%%" % (nm, len(q), q.f13.mean(), q.f13.median(), (q.f13 > 0).mean() * 100, q.f26.median(), (q.f26 > 0).mean() * 100, (q.mn <= -20).mean() * 100, (q.mn <= -30).mean() * 100, (q.mx >= 20).mean() * 100, (q.mx >= 50).mean() * 100))
    mid = D[D.st].d.sort_values().iloc[D.st.sum() // 2]
    for lab, f in (("전체 기간", lambda q: q), ("앞 절반(~%s)" % str(mid)[:7], lambda q: q[q.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], lambda q: q[q.d >= mid])):
        print("\n[%s]" % lab); Q = f(D)
        for nm, lo, hi in BK:
            q = Q[(Q.g >= lo) & (Q.g < hi)]; print("  ■ %s" % nm); line("초저점 처음 뜬 주", q[q.st]); line("(비교) 같은 위치 아무 주", q)
        line("초저점(위치 상관없이)", Q[Q.st]); line("(비교) 모든 주", Q)
if __name__ == "__main__": main()
