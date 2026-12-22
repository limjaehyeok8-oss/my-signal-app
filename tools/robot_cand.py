# 로봇·자동화 후보 티커 점검: 상장 여부·시가총액·주가·평균 거래대금·3개월 수익률 (추가할 만한 종목만 고르기 위한 표)
import yfinance as yf, warnings
warnings.filterwarnings("ignore")
C = """TSLA ZBRA AZTA NOVT HSAI AMBA MBLY AEYE ARBE LAZR MVIS PRCT GMED STXS MBOT EKSO LFWD AUR KDK PONY WRD TKR RRX PH ALNT MOG-A ST AME DE GXO AVAV KTOS RCAT UMAC ONDS TRMB IPGP MKSI NDSN FARO ITRI BRKR TNC IRBT SSYS DPRO AIRO PDYN XPEV NVDA SYNA AGCO TTC GNRC ATKR BRC JBT GTLS CR ROP HON ABBNY FANUY YASKY NJDCY SMCAY KYCCF HSYDF SYM VPG OUST AEVA SERV RR KSCP NAUT""".split()
out = []
for t in C:
    try:
        tk = yf.Ticker(t); fi = tk.fast_info
        mc = fi.get("marketCap"); px = fi.get("lastPrice")
        h = tk.history(period="4mo", auto_adjust=True)
        if h is None or len(h) < 40 or not px: out.append((t, None)); continue
        adv = float((h["Close"] * h["Volume"]).tail(30).mean()); r3 = (h["Close"].iloc[-1] / h["Close"].iloc[0] - 1) * 100
        nm = (tk.info or {}).get("shortName", "") if False else ""
        out.append((t, (mc or 0, px, adv, r3)))
    except Exception as e: out.append((t, None))
print("티커  시총($B)  주가  30일거래대금($M)  4개월수익률")
for t, v in out:
    if not v: print("%-7s 없음/데이터부족" % t); continue
    mc, px, adv, r3 = v; ok = "OK " if mc >= 3e8 and px >= 1.5 and adv >= 2e6 else "-- "
    print("%s%-7s %7.2f %8.2f %9.1f %7.1f%%" % (ok, t, mc / 1e9, px, adv / 1e6, r3))
