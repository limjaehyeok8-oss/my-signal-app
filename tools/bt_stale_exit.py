# 봇(20일선 기울기 매수) 규칙에 "수익 안 나고 횡보하면 정리" 를 붙이면 나아지나. 구글 호출 없음
# 매수: gs/BotFollow.gs slopeBuyNow 와 같음 (기울기 첫 +1%, 200일선 위·우상향, 6개월 추세 연 10%↑, 1년 박스폭 60%↑, chop≤50). 신호 다음날 시가, 수수료 0.25%x2
# 매도(기본): 20일선 기울기 < 0. 추가 규칙: 산 지 N일 뒤 수익이 X% 미만이면 그날 종가 정리(다음날 시가)
from bt_c_lib import *
import traceback
def sl20(m, i): return (m[i] / m[i-5] - 1) * 100
def chop(h, l, c, i):
    tr = sum(max(h[q]-l[q], abs(h[q]-c[q-1]), abs(l[q]-c[q-1])) for q in range(i-29, i+1)); hh = h[i-29:i+1].max(); ll = l[i-29:i+1].min()
    return 999 if hh <= ll or tr <= 0 else 100 * np.log(tr / (hh - ll)) / np.log(30)
RULES = [("기본(기울기<0만)", None, None), ("30일 뒤 +3%미만 정리", 30, 3), ("40일 뒤 +3%미만 정리", 40, 3), ("40일 뒤 +5%미만 정리", 40, 5), ("60일 뒤 +5%미만 정리", 60, 5), ("60일 뒤 +10%미만 정리", 60, 10), ("90일 뒤 +10%미만 정리", 90, 10)]
def main():
    D = load(); fee = 0.0025
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]; R = {r[0]: [] for r in RULES}; HD = {r[0]: [] for r in RULES}; tot = {r[0]: 0 for r in RULES}
        for t, s0 in S.items():
            try:
                o = s0["Open"].values.astype(float); h = s0["High"].values.astype(float); l = s0["Low"].values.astype(float); c = s0["Close"].values.astype(float)
            except Exception: continue
            n = len(c)
            if n < 400: continue
            m20 = pd.Series(c).rolling(20).mean().values; m200 = pd.Series(c).rolling(200).mean().values
            lc = np.log(c); sig = []
            for i in range(260, n - 2):
                if not (np.isfinite(m20[i]) and np.isfinite(m200[i-20])): continue
                s1 = sl20(m20, i); s0_ = sl20(m20, i-1)
                if s1 < 1 or s0_ >= 1: continue
                if not (c[i] > m200[i] and m200[i] > m200[i-20]): continue
                y = lc[i-129:i+1]; x = np.arange(130); b = np.polyfit(x, y, 1)[0] * 252 * 100
                if b < 10: continue
                bh = h[i-249:i+1].max(); bl = l[i-249:i+1].min()
                if bl <= 0 or (bh / bl - 1) * 100 < 60: continue
                if chop(h, l, c, i) > 50: continue
                sig.append(i)
            for r, N, X in RULES:
                nxt = 0
                for i in sig:
                    if i < nxt: continue
                    ent = o[i+1] * (1 + fee); ex = None
                    for j in range(i + 1, n - 1):
                        s = sl20(m20, j) if j >= 25 else 0
                        stale = N is not None and j - (i + 1) >= N and (c[j] / ent - 1) * 100 < X
                        if s < 0 or stale: ex = j; break
                    if ex is None: continue
                    R[r].append(o[ex+1] * (1 - fee) / ent - 1); HD[r].append(ex + 1 - (i + 1)); nxt = ex + 1
        print("\n[%s] 종목 %d개" % (nm, len(S)))
        for r, N, X in RULES:
            a = np.array(R[r]); hh = np.array(HD[r])
            if len(a) < 30: print("  %-22s 표본 부족 %d" % (r, len(a))); continue
            # 같은 돈을 쓴 기간 대비 수익: 거래당 평균 / 보유일 = 하루당 평균
            print("  %-22s n=%5d 승률 %4.1f%% 평균(1%%절사) %+5.2f%% 중앙 %+5.2f%% 보유 %5.1f일 | 하루당 평균 %+.3f%% | 최악10%% %+5.1f%%" % (r, len(a), (a > 0).mean()*100, np.clip(a, *np.percentile(a, [1, 99])).mean()*100, np.median(a)*100, hh.mean(), (a.sum() / hh.sum())*100, np.percentile(a, 10)*100))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try: main()
    except Exception: traceback.print_exc(file=sys.stdout)
