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
def mha(x):
    M = x.resample("ME").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
    o_, h_, l_, c_ = [M[k].values for k in ("Open","High","Low","Close")]
    hc = (o_+h_+l_+c_)/4; ho = np.zeros(len(M)); ho[0] = (o_[0]+c_[0])/2
    for i in range(1, len(M)): ho[i] = (ho[i-1]+hc[i-1])/2
    return M.index, hc >= ho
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
        MI, MB = mha(x)
        s = pd.Series(c); m200 = s.rolling(200).mean().values
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        stt = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(stt/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        hi250 = pd.Series(h).rolling(250).max().values; lo250 = pd.Series(l).rolling(250).min().values
        bx = np.full(n, np.nan); bx[249:] = (hi250[249:]/lo250[249:]-1)*100
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last","Volume":"sum"}).dropna(); wn = len(W); wv = W.Volume.values.astype(float)
        wpos = pd.Series(np.arange(n), index=x.index).resample("W-FRI").last().dropna().astype(int).values
        wl = W.Low.values; wc = W.Close.values; wm = smma(wc); w40 = pd.Series(wc).rolling(40).mean().values
        whc = (W.Open.values+W.High.values+W.Low.values+W.Close.values)/4; who = np.zeros(wn); who[0] = (W.Open.values[0]+wc[0])/2
        for q in range(1, wn): who[q] = (who[q-1]+whc[q-1])/2
        wdn = whc < who
        q = 45
        while q < wn-2:
            if wm[q] > w40[q] and wm[q-1] <= w40[q-1]:
                j = int(wpos[q])
                if j < 255 or j >= n-2: q += 1; continue
                e0 = j+1; ep = o[e0]; k = e0
                while k < n-1 and not (c[k] < lo55[k]): k += 1
                done = k < n-1; ex = min(k+1, n-1)
                r = (o[ex]/ep*(1-FEE)**2-1)*100 if done else (c[-1]/ep-1)*100
                qe = int(np.searchsorted(wpos, ex)); qe = min(qe, wn-1)
                r6 = float((c[e0+126]/ep-1)*100) if e0+126 < n else None
                if chop[j] > 50 or bx[j] < 50 or wdn[q]: q = max(q+1, qe+1); continue
                f = {"t": t, "r": r, "dn": done, "r6": r6,
                     "chop": float(chop[j]), "bw": float(bx[j]),
                     "s40": float((w40[q]/w40[q-10]-1)*100),
                     "s40_4": float((w40[q]/w40[q-4]-1)*100),
                     "px40": float((wc[q]/w40[q]-1)*100),
                     "d52": float((c[j]/hi250[j]-1)*100),
                     "m200s": float((m200[j]/m200[j-126]-1)*100) if j >= 326 and not np.isnan(m200[j-126]) else None,
                     "run": float((wc[q]/wc[max(0,q-8)]-1)*100),
                     "dn26": float((wc[q]/np.nanmax(wc[max(0,q-26):q+1])-1)*100),
                     "mbull": float(MB[max(0, int(np.searchsorted(MI, x.index[j], side="left"))-1)]),
                     "mflip3": float(any((MB[z] and not MB[z-1]) for z in range(max(1, int(np.searchsorted(MI, x.index[j], side="left"))-3), max(1, int(np.searchsorted(MI, x.index[j], side="left")))))),
                     "mflip6": float(any((MB[z] and not MB[z-1]) for z in range(max(1, int(np.searchsorted(MI, x.index[j], side="left"))-6), max(1, int(np.searchsorted(MI, x.index[j], side="left")))))),
                     "ncross": int(sum(1 for z in range(max(1, q-52), q) if (wm[z] > w40[z]) != (wm[z-1] > w40[z-1]))),
                     "flat26": float((np.nanmax(w40[q-26:q+1])/np.nanmin(w40[q-26:q+1])-1)*100),
                     "flat52": float((np.nanmax(w40[q-52:q+1])/np.nanmin(w40[q-52:q+1])-1)*100) if q >= 52 else None,
                     "wvs": float(wv[q-1:q+1].mean()/max(1.0, wv[q-14:q-1].mean())),
                     "wvs4": float(wv[q-3:q+1].max()/max(1.0, np.median(wv[q-40:q-3]))),
                     "rng13": float((np.nanmax(wc[q-13:q])/np.nanmin(wc[q-13:q])-1)*100),
                     "below": int(next((b for b in range(1, q) if not (wm[q-b] < w40[q-b])), q)) - 1,
                     "ll26": float((wl[q-25:q+1].min()/wl[q-51:q-25].min()-1)*100) if q >= 52 else None,
                     "ll13": float((wl[q-12:q+1].min()/wl[q-25:q-12].min()-1)*100) if q >= 52 else None,
                     "ll52": float((wl[q-51:q+1].min()/wl[max(0,q-103):q-51].min()-1)*100) if q >= 104 else None,
                     "yr": int(x.index[j].year), "new": t in NEWSET}
                rows.append(f); q = max(q+1, qe+1)
            else: q += 1
df = pd.DataFrame(rows); print("N", len(df), "win", round((df.r>0).mean()*100,1), "avg", round(df.r.mean(),1), "med", round(df.r.median(),1), "r6avg", round(df.r6.mean(),1), "r6up", round((df.r6.dropna()>0).mean()*100,1), "bigloss(<=-15)", round((df.r<=-15).mean()*100,1))
def show(name, mask):
    a = df[mask]; b = df[~mask]
    def st(z): 
        z6 = z.r6.dropna()
        return "n%d win%.0f avg%+.1f med%+.1f r6up%.0f r6avg%+.1f big%.0f" % (len(z), (z.r>0).mean()*100, z.r.mean(), z.r.median(), (z6>0).mean()*100 if len(z6) else 0, z6.mean() if len(z6) else 0, (z.r<=-15).mean()*100)
    print("%-26s KEEP %s | CUT %s" % (name, st(a), st(b)))
def both(name, mask):
    print("== " + name); show("  기존 128", mask & ~df.new); show("  새 종목", mask & df.new); show("  전체", mask)
sp = df.sp.fillna(0) if "sp" in df else 0
base = (df.below >= 13) & (df.s40 >= -3)
both("(참고) 월봉 HA 조건 없이: 새 규칙", base)
both("새 규칙 + 직전 완성 월봉 HA 양봉", base & (df.mbull == 1))
both("새 규칙 + 직전 월봉 HA 음봉", base & (df.mbull == 0))
both("새 규칙 + 최근 3개월 안에 음→양 전환", base & (df.mflip3 == 1))
both("새 규칙 + 최근 6개월 안에 음→양 전환", base & (df.mflip6 == 1))
both("한 번만 교차(최근 52주 크로스 0회)", base & (df.ncross == 0))
both("여러 번 교차(52주 1회 이상)", base & (df.ncross >= 1))
both("40주선 26주 폭 5% 미만(아주 수평)", base & (df.flat26 < 5))
both("40주선 26주 폭 5~10%", base & (df.flat26 >= 5) & (df.flat26 < 10))
both("40주선 26주 폭 10% 이상", base & (df.flat26 >= 10))
both("40주선 52주 폭 8% 미만", base & (df.flat52 < 8))
both("40주선 52주 폭 8% 이상", base & (df.flat52 >= 8))
both("거래량 급증(진입 주 평균이 직전 3개월 평균의 1.5배↑)", base & (df.wvs >= 1.5))
both("거래량 급증 없음(1.5배 미만)", base & (df.wvs < 1.5))
both("거래량 급증 2배↑", base & (df.wvs >= 2))
both("아래에서 횡보(직전 13주 폭 25% 미만) + 거래량 1.5배↑", base & (df.rng13 < 25) & (df.wvs >= 1.5))
both("직전 13주 폭 25% 미만(횡보)만", base & (df.rng13 < 25))
both("한 번 교차 + 월봉 HA 양봉", base & (df.ncross == 0) & (df.mbull == 1))
