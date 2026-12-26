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
spy = yf.download("SPY", period="max", interval="1d", auto_adjust=True, progress=False); spy.columns = [x[0] if isinstance(x, tuple) else x for x in spy.columns]
spc = spy.Close; spm = spc.rolling(200).mean()
def spyv(d):
    ix = spc.index.searchsorted(d, side="right")-1
    return (float(spc.iloc[ix]), float(spm.iloc[ix]), float(spc.iloc[ix-126]) if ix >= 126 else np.nan)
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
        s = pd.Series(c); m200 = s.rolling(200).mean().values
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        stt = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(stt/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        hi250 = pd.Series(h).rolling(250).max().values; lo250 = pd.Series(l).rolling(250).min().values
        bx = np.full(n, np.nan); bx[249:] = (hi250[249:]/lo250[249:]-1)*100
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna(); wn = len(W)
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
                     "s40": float((w40[q]/w40[q-10]-1)*100), "sp": float((w40[q-10]/w40[q-36]-1)*100) if q >= 40 else None,
                     "s40_4": float((w40[q]/w40[q-4]-1)*100),
                     "px40": float((wc[q]/w40[q]-1)*100),
                     "d52": float((c[j]/hi250[j]-1)*100),
                     "m200s": float((m200[j]/m200[j-126]-1)*100) if j >= 326 and not np.isnan(m200[j-126]) else None,
                     "run": float((wc[q]/wc[max(0,q-8)]-1)*100),
                     "dn26": float((wc[q]/np.nanmax(wc[max(0,q-26):q+1])-1)*100),
                     "vol60": float(np.std(np.diff(np.log(c[j-60:j+1])))*np.sqrt(252)*100),
                     "dv": float(np.mean(c[j-50:j]*x.Volume.values[j-50:j])/1e6),
                     "px": float(c[j]),
                     "r1y": float((c[j]/c[j-250]-1)*100), "r3m": float((c[j]/c[j-63]-1)*100), "r1m": float((c[j]/c[j-21]-1)*100),
                     "rs6": float(((c[j]/c[j-126]-1) - (spyv(x.index[j])[0]/spyv(x.index[j])[2]-1))*100) if not np.isnan(spyv(x.index[j])[2]) else None,
                     "spy200": float(spyv(x.index[j])[0] > spyv(x.index[j])[1]),
                     "atr": float(np.mean(tr[j-14:j+1])/c[j]*100),
                     "vsp": float(x.Volume.values[j-4:j+1].mean()/max(1, x.Volume.values[j-60:j-4].mean())),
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
ok = df[(df.s40 >= -3) & (df.below >= 13) & ~((df.sp.fillna(0) > 2) & (df.s40 < -1))] if "sp" in df else df
def tab(dd, f, qs=4):
    d = dd.dropna(subset=[f]); 
    if len(d) < 40: return
    cuts = np.quantile(d[f], np.linspace(0, 1, qs+1)); out = []
    for q in range(qs):
        m = (d[f] >= cuts[q]) & (d[f] <= cuts[q+1] if q == qs-1 else d[f] < cuts[q+1]); z = d[m]
        out.append("%s~%s n%d 승률%.0f 중앙%+.1f -15%%%.0f" % (("%.0f" % cuts[q]) if abs(cuts[q]) >= 10 else ("%.1f" % cuts[q]), ("%.0f" % cuts[q+1]) if abs(cuts[q+1]) >= 10 else ("%.1f" % cuts[q+1]), len(z), (z.r>0).mean()*100, z.r.median(), (z.r<=-15).mean()*100))
    print("  %-6s " % f + " | ".join(out))
for nm, dd in [("전체 필터통과 %d건" % len(df), df), ("새 규칙 %d건" % len(ok), ok), ("새 규칙·기존128", ok[~ok.new]), ("새 규칙·새 종목", ok[ok.new])]:
    print("==", nm)
    for f in ["vol60", "dv", "px", "r1y", "r3m", "r1m", "rs6", "atr", "vsp", "d52", "chop", "bw"]: tab(dd, f)
    for f in ["spy200"]:
        for v in (0, 1):
            z = dd[dd[f] == v]; print("  spy200=%d n%d 승률%.0f 중앙%+.1f -15%%%.0f" % (v, len(z), (z.r>0).mean()*100, z.r.median(), (z.r<=-15).mean()*100))
