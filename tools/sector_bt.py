# [하이킨아시 저점 갱신 매도: 음봉 구간이 끝날 때마다 그 구간 저점을 손절선으로 올리고 이탈하면 매도] 매수 3종 — 매수 2종 x 스윙 폭 k — 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
# 규칙: gs/Bot.gs botW1234 + _botDecideDaily. 신호 다음날 시가 체결, 수수료 0.25%씩, 손절=종가가 첫 바닥 이탈, 매도=하이킨아시 음봉 2연속(진입일 제외)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")


FEE = 0.0025
def load(t):
    d = yf.download(t, start="2020-06-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "High", "Low", "Close"]].dropna()
SEC = {
 "💻 소프트웨어·클라우드": "ORCL CRM ADBE GOOGL AMZN SNOW DDOG MDB PATH QLYS FIVN DOCN TDC BB CXM SOUN INOD".split(),
 "🤖 로봇·자동화": "ISRG ROK SYM VPG OUST AEVA SERV PDYN RR".split(),
 "🔒 보안": "CHKP S VRNS GEN TENB RPD OSPN".split(),
 "🎮 게임": "APP EA TTWO RBLX U PLTK SKLZ MYPS SONY".split(),
}
for sec, tk in SEC.items():
    print("\n[%s]" % sec)
    for t in tk:
        try:
            d = load(t)
            if len(d) < 300: print("  %-5s 데이터 부족(%d일)" % (t, len(d))); continue
        except Exception as e: print("  %-5s 실패" % t); continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); sc = pd.Series(c)
        m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values
        sl = lambda i: (m20[i] / m20[i-5] - 1) * 100
        up = lambda i: c[i] > m200[i] and m200[i] > m200[i-20]
        R = []; pos = False; H = []
        for i in range(225, n - 1):
            if not pos:
                if sl(i) >= 1 and sl(i-1) < 1 and up(i): pos = True; ent = o[i+1] * (1 + FEE); i0 = i
            elif sl(i) < 0: R.append(o[i+1] * (1 - FEE) / ent - 1); H.append(i + 1 - i0); pos = False
        a = np.array(R); y1 = c[-1] / c[-253] - 1 if n > 253 else float("nan"); y3 = c[-1] / c[-757] - 1 if n > 757 else float("nan")
        nowup = bool(up(n-1)); nowsl = sl(n-1)
        pr = "n=%2d 승률 %3.0f%% 평균 %6.1f%% 합산 %7.1f%%" % (len(a), (a > 0).mean()*100, a.mean()*100, ((1 + a).prod() - 1) * 100) if len(a) else "신호 없음"
        print("  %-5s %-48s | 1년 %6.0f%% 3년 %6.0f%% | 지금 상승추세 %s 20선기울기 %5.1f%%" % (t, pr, y1*100, y3*100, "O" if nowup else "X", nowsl))
