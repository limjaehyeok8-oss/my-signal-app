# 마지막: 평소 S&P500·나스닥+금·강한 자산 3개를 들고 있다가, 나스닥100이 며칠 급락하면(RSI2<5 또는 <10) 그 며칠만 전부 QQQ로 옮기면 나아지나. 다음 날 시가에 바꿈(바꿀 때마다 0.125%씩 팔고 삼). 구글 호출 없음. 앱 변경 없음
from bt_auto5 import blend
from bt_auto3 import *
from bt_auto11 import go, get
def over(base, q, Z, cost=.00125):                             # base 날마다 수익, 밤(전날 종가→시가)은 옮기기 전 것, 낮(시가→종가)은 옮긴 뒤 것. base의 밤·낮은 같은 비율로 못 나누니 옮기는 날 base 몫은 0으로 봄(보수적)
    f = (q["Adj Close"] / q["Close"]).values; o, c = q.Open.values * f, q.Close.values * f; y = base.reindex(q.index).fillna(0).values.copy(); m = np.zeros(len(c), int)
    for s, e in Z:
        y[s] = c[s] / o[s] - 1 - 2 * cost; y[s+1:e] = c[s+1:e] / c[s:e-1] - 1; y[e] = o[e] / c[e-1] - 1 - 2 * cost; m[s:e] += 1
    assert m.max() <= 1; return pd.Series(y, q.index)
def line(nm, y, qq):
    out = []
    for k, a, b in (("전체", "2006-03-01", "2100"), ("~2014", "2006-03-01", "2014-12-31"), ("2015~", "2015-01-01", "2100"), ("2021~", "2021-01-01", "2100")): z = y.loc[a:b]; e = (1 + z).cumprod(); out.append("%s 연 %+.1f%% 낙폭 %.0f%% 샤프 %.2f" % (k, (e.iloc[-1] ** (252 / len(z)) - 1) * 100, (e / e.cummax() - 1).min() * 100, z.mean() / z.std() * 252 ** .5))
    print("■ %-26s" % nm + " | ".join(out))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); q = get("QQQ"); D = {t: get(t)["Adj Close"] for t in AS}; P = pd.DataFrame(D).sort_index(); P = P[P.SPY.notna() & P.QQQ.notna()].ffill(); r = P.pct_change().fillna(0); H = lambda **k: monthly(pd.DataFrame(k, index=P.index, dtype=float)); f = (q["Adj Close"] / q["Close"]).values; o, c = q.Open.values * f, q.Close.values * f
    B = {"S&P500": H(SPY=1.), "QQQ 60 금 40": H(QQQ=.6, GLD=.4), "강한 자산 3개 섞음": blend(P, AS, 3), "현금": H(SPY=0.)}
    for nm, w in B.items():
        W = w.reindex(columns=P.columns).fillna(0).shift(1).fillna(0); y = (W * r).sum(axis=1) - W.diff().abs().sum(axis=1).fillna(0) * .00125; line(nm, y, None)
        for lv in (5, 10): line("  └ 급락 때 QQQ (RSI2<%d)" % lv, over(y, q, go(o, c, lv)), None)
if __name__ == "__main__": main()
