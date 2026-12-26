# 주봉 7SMMA가 40주선(=200일선)을 위로 뚫을 때 사는 장기 매수 사례 (주봉 기준). 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T0 = set("""AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split())
T1 = """ADI ANET APH MCHP NXPI ON MPWR FTNT CDNS SNPS ADSK WDAY TEAM HUBS MDB OKTA TWLO DOCU ZM PATH GTLB ESTC FSLY AKAM FFIV JNPR NTAP HPQ HPE GLW TEL KEYS TER ENTG SWKS QRVO MRVL LSCC ON CRSP
BK STT PNC USB TFC COF DFS SYF ALLY MTB FITB KEY RF HBAN CFG ZION CMA NTRS TROW IVZ BEN AMP RJF LPLA SPGI MCO ICE CME NDAQ MSCI CBOE MKTX
HUM CI ELV CNC MOH HCA UHS THC DGX LH IQV A WAT MTD DHR BDX BSX SYK EW ZBH BAX HOLX IDXX ALGN DXCM PODD RMD MRNA BIIB ILMN INCY BMRN ALNY NBIX EXEL SRPT
LULU ROST TJX DG DLTR BBY ULTA TSCO ORLY AZO GPC KMX CVNA W ETSY EBAY CHWY FIVE OLLI BURL GPS ANF URBN DECK CROX SKX
CMG YUM DRI DPZ QSR WING SHAK TXRD CAVA MAR HLT H RCL CCL NCLH LVS WYNN MGM CZR DKNG PENN
GM F TM HMC RIVN LCID NIO LI XPEV ALV BWA APTV LEA
DAL UAL AAL LUV ALK JBLU CSX NSC ODFL JBHT CHRW EXPD XPO SAIA KNX
MPC VLO PSX HES DVN FANG MRO APA CTRA EQT RRC AR SWN OKE WMB KMI ET EPD MPLX LNG CHK
STLD NUE CLF X AA ALB MP LTHM SQM MOS CF NTR CTVA DOW DD PPG ECL IFF EMN
PCAR CMI PH ITW EMR ETN ROK AME DOV XYL IR OTIS CARR TT JCI LII
D AEP EXC XEL ED WEC ES PEG SRE PCG EIX CEG VST NRG
O SPG PSA WELL VTR AVB EQR MAA ESS UDR CPT INVH ARE BXP KIM REG FRT
CL KMB GIS K CPB CAG HSY MKC SJM HRL TSN KR SYY ADM BG STZ BF TAP KDP MNST EL CLX CHD
TTWO EA MTCH LYV WBD PARA FOXA NWSA SPOT RDDT DUOL
LUMN CHTR DISH SIRI
RKLB IONQ RGTI SOUN AI UPST OPEN LMND AFRM CELH ELF CART DOCS TOST BROS HIMS""".split()
T = sorted(set(T0) | set(T1)); NEWSET = set(T) - T0
FEE = 0.0025
FEE = 0.0025; PRE = 40; POST = 6
def smma(a, p=7):
    o = np.full(len(a), np.nan); o[p-1] = a[:p].mean()
    for i in range(p, len(a)): o[i] = (o[i-1]*(p-1)+a[i])/p
    return o
rows = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        s = pd.Series(c)
        ma20 = s.rolling(20).mean().values
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        stt = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(stt/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        hi250 = pd.Series(h).rolling(250).max().values; lo250 = pd.Series(l).rolling(250).min().values; bx = (hi250/lo250-1)*100
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna(); wn = len(W)
        wpos = pd.Series(np.arange(n), index=x.index).resample("W-FRI").last().dropna().astype(int).values
        wc = W.Close.values; wm = smma(wc); w40 = pd.Series(wc).rolling(40).mean().values
        whc = (W.Open.values+W.High.values+W.Low.values+W.Close.values)/4; who = np.zeros(wn); who[0] = (W.Open.values[0]+wc[0])/2
        for q in range(1, wn): who[q] = (who[q-1]+whc[q-1])/2
        wdn = whc < who
        q = 45
        while q < wn-2:
            if wm[q] > w40[q] and wm[q-1] <= w40[q-1]:
                j = int(wpos[q])
                if j < 255 or j >= n-2: q += 1; continue
                below = next((b for b in range(1, q) if not (wm[q-b] < w40[q-b])), q) - 1
                s40 = (w40[q]/w40[q-10]-1)*100; sp = (w40[q-10]/w40[q-36]-1)*100
                good = not (chop[j] > 50 or bx[j] < 50 or wdn[q]) and s40 >= -3 and below >= 13 and not (sp > 2 and s40 < -1)
                if not good: q += 1; continue
                e0 = j+1; ep = o[e0]
                def fin(ex, done):
                    ex = min(ex, n-1); r = (o[ex]/ep*(1-FEE)**2-1)*100 if done else (c[-1]/ep-1)*100
                    mn = (l[e0:ex+1].min()/ep-1)*100
                    return r, mn, ex-e0
                res = {}
                k = e0
                while k < n-1 and not (c[k] < lo55[k]): k += 1
                res["A 55일 저가 이탈(현재)"] = fin(k+1, k < n-1)
                qq = q+1
                while qq < wn and not (wm[qq] < wm[qq-1]): qq += 1
                res["B 7SMMA 꺾임(내려가기 시작)"] = fin(int(wpos[qq])+1, qq < wn) if qq < wn else fin(n-1, False)
                qq = q+1
                while qq < wn and not (wm[qq] < wm[qq-1] and wm[qq-1] < wm[qq-2]): qq += 1
                res["C 7SMMA 2주 연속 하락"] = fin(int(wpos[qq])+1, qq < wn) if qq < wn else fin(n-1, False)
                qq = q+1
                while qq < wn and not (wm[qq] < w40[qq]): qq += 1
                res["D 7SMMA가 40주선 아래로"] = fin(int(wpos[qq])+1, qq < wn) if qq < wn else fin(n-1, False)
                qq = q+1
                while qq < wn and not (wc[qq] < wm[qq] and wc[qq-1] < wm[qq-1]): qq += 1
                res["E 주봉 종가 2주 연속 7SMMA 아래"] = fin(int(wpos[qq])+1, qq < wn) if qq < wn else fin(n-1, False)
                for nm2, fn in [("H 일봉 종가가 20일선 아래 2일 연속", lambda kk: kk >= 1 and c[kk] < ma20[kk] and c[kk-1] < ma20[kk-1]),
                                ("I 20일선 기울기 하락 전환", lambda kk: ma20[kk] < ma20[kk-1] and ma20[kk-1] < ma20[kk-2]),
                                ("J 종가가 20일선 아래 5일 연속", lambda kk: kk >= 4 and all(c[kk-z] < ma20[kk-z] for z in range(5)))]:
                    kk = e0+1
                    while kk < n-1 and not fn(kk): kk += 1
                    res[nm2] = fin(kk+1, kk < n-1)
                    kc = e0+1
                    while kc < n-1 and not (fn(kc) or c[kc] < lo55[kc]): kc += 1
                    res["K 55일저가 or " + nm2[2:]] = fin(kc+1, kc < n-1)
                res["_entry_above20"] = (float(c[j] > ma20[j]), float(ma20[j] > ma20[j-5]), 0)
                rows.append({"t": t, "new": t in NEWSET, **{k2: v for k2, v in res.items()}})
                q += 1
            else: q += 1
names = ["A 55일 저가 이탈(현재)"] + [k for k in rows[0] if k[0] in "HIJK"]
def rp(tag, rs):
    if len(rs) < 20: print(tag, "n", len(rs)); return
    rr = np.array([r["A 55일 저가 이탈(현재)"][0] for r in rs]); print(f"{tag:34s} n={len(rs)} 승률 {(rr>0).mean()*100:.0f}% 평균 {rr.mean():+.1f}% 중앙 {np.median(rr):+.1f}% -15%↓ {(rr<=-15).mean()*100:.0f}%")
print("== 매수일 20일선 조건 (55일 저가로 팔 때)")
rp("전체", rows); rp("매수일 종가가 20일선 위", [r for r in rows if r["_entry_above20"][0] == 1]); rp("매수일 종가가 20일선 아래", [r for r in rows if r["_entry_above20"][0] == 0])
rp("20일선 5일 상승 중", [r for r in rows if r["_entry_above20"][1] == 1]); rp("20일선 5일 하락 중", [r for r in rows if r["_entry_above20"][1] == 0])
print("== 매도 규칙")
print("진입 건수", len(rows))
for nm in names:
    a = np.array([r[nm] for r in rows]); rr = a[:, 0]
    print(f"{nm:28s} 승률 {(rr>0).mean()*100:.0f}% 평균 {rr.mean():+.1f}% 중앙 {np.median(rr):+.1f}% | -15%↓ {(rr<=-15).mean()*100:.0f}% | 보유 중 최저(중앙) {np.median(a[:,1]):+.1f}% | 보유일(중앙) {np.median(a[:,2]):.0f} | 손실 합 {rr[rr<0].sum():.0f} 이익 합 {rr[rr>0].sum():.0f}")
for tag, m in [("기존128", False), ("새 종목", True)]:
    sub = [r for r in rows if r["new"] == m]; print(tag, len(sub))
    for nm in names:
        rr = np.array([r[nm][0] for r in sub]); print(f"  {nm:28s} 승률 {(rr>0).mean()*100:.0f}% 평균 {rr.mean():+.1f}% 중앙 {np.median(rr):+.1f}% -15%↓ {(rr<=-15).mean()*100:.0f}%")
