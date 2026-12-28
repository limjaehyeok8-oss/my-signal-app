# 40주선 +150% 빨강이 사라진 주(150%↑ → 미만) 뒤에 어떻게 됐나. 구글 호출 없음. 정보 제공용
import bt_hot as B
from bt_hot import *
def rows(S):
    R = []
    for t, x in S.items():
        w = weekly(x); c = w["ac"]; n = len(c)
        if n < 60: continue
        m = pd.Series(c).rolling(40).mean().values; g = c / m - 1
        for i in range(41, n - 13):
            if np.isnan(g[i]) or np.isnan(g[i - 1]): continue
            st = "켜짐" if g[i] >= 1.5 else "끔"
            kind = "사라진 주" if (g[i - 1] >= 1.5 and g[i] < 1.5) else "계속 켜져 있는 주" if (g[i - 1] >= 1.5 and g[i] >= 1.5) else "100~150% 대" if 1 <= g[i] < 1.5 else "아무 주"
            if kind == "아무 주" and g[i] >= 1: continue
            if kind == "사라진 주":
                k = i - 1
                while k > 0 and g[k - 1] >= 1.5: k -= 1
                top = w["ah"][k:i].max(); dd = (c[i] / top - 1) * 100            # 빨강이 켜진 동안 고점에서 이미 얼마나 빠졌나
            else: dd = np.nan
            e = w["ao"][i + 1]; R.append(dict(t=t, d=w["d"][i], kind=kind, dd=dd, f4=(c[i + 4] / e - 1) * 100 if i + 4 < n else np.nan, f13=(c[i + 13] / e - 1) * 100,
                mn=(w["al"][i + 1:i + 14].min() / e - 1) * 100, mx=(w["ah"][i + 1:i + 14].max() / e - 1) * 100))
    return pd.DataFrame(R)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("40주선 +150% 빨강이 사라진 주 뒤 (신호 다음 주 시가에 샀다고 보고 13주). 가격은 배당 포함 조정가")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    R = rows(S); print("종목 %d개" % len(S))
    for k in ("사라진 주", "계속 켜져 있는 주", "100~150% 대", "아무 주"):
        q = R[R.kind == k]; print("\n■ %s · %d건 · 종목 %d개" % (k, len(q), q.t.nunique()))
        if len(q) < 5: continue
        for col, nm in (("f4", "4주 뒤"), ("f13", "13주 뒤")): v = q[col].dropna(); print("   %s  평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%%" % (nm, v.mean(), v.median(), (v > 0).mean() * 100))
        print("   13주 안 -10%%↓ %3.0f%% · -20%%↓ %3.0f%% · -30%%↓ %3.0f%% | +20%%↑ %3.0f%% · +50%%↑ %3.0f%%" % tuple([(q.mn <= -v).mean() * 100 for v in (10, 20, 30)] + [(q.mx >= v).mean() * 100 for v in (20, 50)]))
        if k == "사라진 주": v = q.dd.dropna(); print("   빨강이 켜진 동안 고점에서 사라질 때까지 이미 빠진 폭: 중앙 %+.1f%% (하위25%% %+.1f, 상위25%% %+.1f)" % (v.median(), v.quantile(.25), v.quantile(.75)))
    mid = R[R.kind == "사라진 주"].d.sort_values().iloc[len(R[R.kind == "사라진 주"]) // 2]; print("\n[사라진 주: 앞/뒤 절반 (%s 기준)]" % str(mid)[:7])
    for lab, q in (("앞", R[(R.kind == "사라진 주") & (R.d < mid)]), ("뒤", R[(R.kind == "사라진 주") & (R.d >= mid)])): print("   %s절반 %d건 · 13주 뒤 평균 %+.1f%% 중앙 %+.1f%% · 13주 안 -20%%↓ %.0f%%" % (lab, len(q), q.f13.mean(), q.f13.median(), (q.mn <= -20).mean() * 100))
if __name__ == "__main__": main()
