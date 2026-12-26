# 버블 모양(40주선보다 크게 위 + 과열) 뒤 26주: 망한 종목 포함/제외 비교 (analog_lib2 기준)
import json, numpy as np
lib = json.load(open("data/analog_lib2.py.txt")); names = lib["names"]
R = np.array(lib["rows"], float); T = R[:, 0].astype(int); YM = R[:, 1].astype(int); X = R[:, 2:14]; F = R[:, 14:] / 1000
BUST = set("PTON ZM DOCU CVNA UPST TDOC BYND GME AMC RIVN LCID NKLA FSR WE OPEN CLOV SPCE PLUG FCEL BLNK RUN ENPH SEDG TLRY CGC ACB BBBY SIVB SIVBQ FRC FRCB SBNY CS LEHMQ WM WAMUQ AIG FNMA FMCC CFC MER BSC SUNW LU NT EMC BRCM XLNX JDSU SEBL AMCC RFMD BVSN ARBA INKT CMGI YHOO AOL LVLT CHPT STEM QS LAZR HYLN DWAC TTCF".split())
isb = np.array([names[t] in BUST for t in T])
print("종목 수", len(names), "· 표본", len(R), "· 망한/버블 종목 표본", int(isb.sum()))
print("불러온 망한 종목:", " ".join(n for n in names if n in BUST))
print("못 불러온 것은 야후에 자료가 없는 것 (상장폐지 종목 다수)\n")
def rep(mask, tag):
    m = mask & np.isfinite(F[:, 12])
    if m.sum() < 20: print(f"{tag:34s} n={m.sum()} (너무 적음)"); return
    f = F[m]; end = f[:, 12]; mn = f.min(1)
    print(f"{tag:34s} n={m.sum():5d} | 26주 뒤 중앙 {np.median(end)*100:+5.1f}% 하위10% {np.percentile(end,10)*100:+5.0f}% | 오른 비율 {(end>0).mean()*100:4.1f}% | 중간에 -30%↓ {(mn<=-.3).mean()*100:4.1f}% -50%↓ {(mn<=-.5).mean()*100:4.1f}%")
allm = np.ones(len(R), bool)
rep(allm, "전체")
for g, tag in [(.3, "40주선 +30%↑"), (.5, "40주선 +50%↑"), (.8, "40주선 +80%↑")]:
    c = X[:, 10] >= g
    rep(c, tag + " 전체"); rep(c & ~isb, tag + " (살아남은 종목만)"); rep(c & isb, tag + " (망한/버블 종목만)")
c = (X[:, 10] >= .5) & (X[:, 9] >= 70); rep(c, "+50%↑ & RSI70↑ 전체"); rep(c & ~isb, "  └ 살아남은 종목만"); rep(c & isb, "  └ 망한/버블 종목만")
c = (X[:, 10] >= .5) & (X[:, 8] >= -.1); rep(c, "+50%↑ & 고점 -10%이내 전체")
print("\n시기별 (40주선 +50%↑)")
for a, b in [(1990, 2002), (2003, 2014), (2015, 2019), (2020, 2022), (2023, 2027)]:
    y = YM // 100; rep((X[:, 10] >= .5) & (y >= a) & (y <= b), f"{a}~{b}")
