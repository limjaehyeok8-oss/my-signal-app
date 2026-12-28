# 매수 신호 × 시장 상태(지수 200일선). 정보 제공용
from bt_c_lib import *
head("#5 매수 신호 × 시장 상태 (신호 날 종가 기준. 미국 = S&P500(SPY), 한국 ETF = 코스피지수가 200일선 위/아래)"); D = load()
def kospi():
    if "KOSPI" in D["REG"]: return D["REG"]["KOSPI"]
    import yfinance as yf
    try:
        c = yf.Ticker("^KS11").history(start="1996-01-01", auto_adjust=False)["Close"].dropna(); assert len(c) > 1000
    except Exception as e: print("⚠ 코스피지수를 못 받아 KODEX 200(069500)으로 대신함", repr(e)[:80]); return D["REG"]["KR"]
    c.index = pd.DatetimeIndex(c.index).tz_localize(None).normalize(); m = c.rolling(200).mean(); print("코스피 자료 %s ~ %s" % (c.index[0].date(), c.index[-1].date())); return (c > m).astype(float).where(m.notna())
REG = {"US": D["REG"]["US"], "KR": kospi()}
for nm in MAIN:
    m, S = D["G"][nm]; E, B, F = events(m, S, REG, base=True); r = REG[m]; E = [q for q in E if q["mk"] == q["mk"]]; title(nm, S, E)
    for q in B: q["mk"] = r.asof(q["d"])
    B = [q for q in B if q["mk"] == q["mk"]]
    groups(E, [("시장 강세(위)", lambda q: q["mk"] == 1), ("시장 약세(아래)", lambda q: q["mk"] == 0)], B)
    diff(E, lambda q: q["mk"] == 0, lambda q: q["mk"] == 1, "시장 약세 - 시장 강세")
    block(E, [("막기 전", lambda q: True), ("약세장 막음", lambda q: q["mk"] == 1), ("(막힌 신호만)", lambda q: q["mk"] == 0)], F)
