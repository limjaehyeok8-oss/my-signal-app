# 새 매매 방식 후보 찾기 2: 지수·ETF. 업종 갈아타기, 강한 자산으로 옮기기, 월말월초, 급락 되돌림, 변동성 맞추기. 신호는 종가, 체결은 다음 날 시가 대신 다음 날 종가부터 수익(하루 늦춤). 한 번 바꿀 때 0.125%. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_auto1 import rsi
SEC = "XLK XLF XLE XLV XLI XLP XLY XLU XLB".split(); AS = "SPY QQQ EFA EEM TLT GLD".split()
def stat(w, P, a=None, b=None):                                # w 날짜x종목 비중(그날 종가에 정함) -> 다음 날 수익에 적용
    r = P.pct_change().fillna(0); W = w.reindex(columns=P.columns).fillna(0).shift(1).fillna(0); y = (W * r).sum(axis=1) - W.diff().abs().sum(axis=1).fillna(0) * .00125; y = y.loc[a:b]; T = W.diff().abs().sum(axis=1).loc[a:b].sum() / 2
    e = (1 + y).cumprod(); n = len(y) / 252; return ((e.iloc[-1] ** (1 / n) - 1) * 100, (e / e.cummax() - 1).min() * 100, y.mean() / max(y.std(), 1e-9) * 252 ** .5, T / n, (W.sum(axis=1).loc[a:b]).mean() * 100)
def monthly(w): m = pd.Series(w.index.to_period("M"), w.index); k = np.array(m != m.shift(-1)); k[-1] = False; return w.where(pd.Series(k, w.index), axis=0).ffill().fillna(0)
def top(P, C, n, look, ma=True):
    s = sum(P[C] / P[C].shift(k) - 1 for k in look) / len(look); ok = s.notna() & (s > 0)
    if ma: ok &= P[C] > P[C].rolling(200).mean()
    return monthly((s.where(ok).rank(axis=1, ascending=False) <= n).astype(float) / n)
def plans(P):
    q = P.QQQ; s = P.SPY; one = lambda k, z: pd.DataFrame({k: np.asarray(z, float)}, index=P.index); W = {"S&P500 그냥 보유": one("SPY", s > 0), "나스닥100 그냥 보유": one("QQQ", q > 0)}
    for n in (1, 2, 3): W["업종 상위 %d개(6개월) 매달" % n] = top(P, SEC, n, (126,))
    W["업종 상위 3개(3·6·12개월) 매달"] = top(P, SEC, 3, (63, 126, 252)); W["강한 자산 1개(3·6·12개월) 매달"] = top(P, AS, 1, (63, 126, 252)); W["강한 자산 2개(3·6·12개월) 매달"] = top(P, AS, 2, (63, 126, 252)); W["강한 자산 3개(3·6·12개월) 매달"] = top(P, AS, 3, (63, 126, 252))
    for k, z in (("QQQ", q), ("SPY", s)):
        m2 = z.rolling(200).mean(); W["%s 200일선 위만 (월말 판단)" % k] = monthly(one(k, z > m2)); d = pd.Series(P.index.to_period("M"), P.index); g = d.groupby(d); left = g.cumcount(ascending=False); fr = g.cumcount(); W["%s 월말 1일~월초 3일만" % k] = one(k, ((left <= 1) & (left >= 1)) | (left == 0) | (fr <= 1))
        r = rsi(z.values, 2); m5 = z.rolling(5).mean().values
        for nm, ok in (("200일선 위", (z > m2).values), ("항상", np.ones(len(z), bool))):
            H = np.zeros(len(z)); on = 0
            for i in range(200, len(z)):
                on = 0 if on and z.values[i] > m5[i] else (1 if on or (r[i] < 10 and ok[i]) else 0); H[i] = on
            W["%s 급락 되돌림 RSI2<10 (%s)" % (k, nm)] = one(k, H)
        vol = z.pct_change().rolling(20).std() * 252 ** .5; tv = (.15 / vol).clip(upper=1); tv = (tv * 5).round() / 5; W["%s 변동성 15%%로 맞춤" % k] = one(k, tv.fillna(0)); W["%s 변동성 15%% + 200일선" % k] = one(k, (tv * (z > m2)).fillna(0))
    return W
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = {t: x["Adj Close"] for t, x in fetch(SEC + AS)}; P = pd.DataFrame(D).sort_index(); P = P[P.SPY.notna() & P.QQQ.notna()].ffill(); W = plans(P); st = "2005-06-01"
    print("ETF %d개 · %s ~ %s · 바꿀 때마다 0.125%% 뺌 · 배당 포함 · 쉬는 돈 이자 0" % (P.shape[1], st, str(P.index[-1])[:10]))
    for nm, w in W.items():
        print("■ %-34s" % nm + " | ".join("%s 연 %+.1f%% 낙폭 %.0f%% 샤프 %.2f 회전 %.1f 보유 %.0f%%" % ((k,) + stat(w, P, a, b)) for k, a, b in (("전체", st, None), ("~2014", st, "2014-12-31"), ("2015~", "2015-01-01", None), ("2021~", "2021-01-01", None))))
if __name__ == "__main__": main()
