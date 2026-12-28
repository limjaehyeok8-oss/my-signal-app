# 한국 ETF 시세를 깃허브 러너에서 받아 data/kretf.json 로 저장 (구글 호출 0). today.html 이 이 파일을 읽음.
# 서버(gs/KrEtf.gs getKrEtf)와 같은 계산: p·m1·m3·y1·v200·dd·dy·tv·mb(월봉 하이킨아시 음봉)·sa(일봉 매수신호 며칠 전) + 차트용 일봉 390개
import json, subprocess, sys, time, datetime
import numpy as np, pandas as pd, yfinance as yf

def load_list():
    js = "const fs=require('fs');const s=fs.readFileSync('gs/KrEtf.gs','utf8');const f=new Function(s+';return {L:KR_ETFS,K:KR_ETF_HAS_KOREAN};');console.log(JSON.stringify(f()));"
    o = json.loads(subprocess.check_output(["node", "-e", js]))
    seen, out = set(), []
    for e in o["L"]:
        if e[0] in seen or e[0] in o["K"]: continue
        seen.add(e[0]); out.append(e)
    return out

def ha(o, h, l, c):
    n = len(c); hc = (o + h + l + c) / 4; ho = np.empty(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return hc, ho

def sig_age(o, h, l, c):                                   # haSignalFlags: 마지막 매수가 며칠 전인지(보유 구간일 때만), 없으면 -1
    n = len(c); hc, ho = ha(o, h, l, c); s = 0.0; holding = False; lb = -1
    for k in range(n):
        s += c[k]
        if k >= 20: s -= c[k - 20]
        ma = s / 20 if k >= 19 else None
        g = hc[k] > ho[k]; pg = k > 0 and hc[k - 1] > ho[k - 1]
        be = ma is not None and k > 0 and g and not pg and c[k] > ma; se = ma is not None and k > 0 and (not g) and pg and c[k] < ma
        if (not holding) and be: holding = True; lb = k
        elif holding and se: holding = False
    return (n - 1 - lb) if (holding and lb >= 0) else -1

def month_bear(idx, o, h, l, c):                           # _haMonthBear
    keys, m = [], {}
    for i in range(len(c)):
        k = idx[i].strftime("%Y-%m")
        if k not in m: m[k] = [o[i], h[i], l[i], c[i]]; keys.append(k)
        else: b = m[k]; b[1] = max(b[1], h[i]); b[2] = min(b[2], l[i]); b[3] = c[i]
    if len(keys) < 3: return None
    f = m[keys[0]]; po = (f[0] + f[3]) / 2; pc = (f[0] + f[1] + f[2] + f[3]) / 4
    for k in keys[1:]:
        x = m[k]; po = (po + pc) / 2; pc = (x[0] + x[1] + x[2] + x[3]) / 4
    return 1 if pc < po else 0

def sma(a, p):
    out = [None] * len(a); s = 0.0
    for i, v in enumerate(a):
        s += v
        if i >= p: s -= a[i - p]
        if i >= p - 1: out[i] = s / p
    return out

def caps():
    try:
        import requests
        r = requests.get("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        j = json.loads(r.content.decode("euc-kr")); return {z["itemcode"]: int(round(z.get("marketSum") or 0)) for z in j["result"]["etfItemList"]}
    except Exception as e:
        print("시가총액 못 받음:", e); return {}

def main():
    L = load_list(); syms = [e[0] + ".KS" for e in L]; print("ETF", len(L), "개"); CAP = caps()
    df = yf.download(syms, period="5y", interval="1d", auto_adjust=False, actions=True, group_by="ticker", threads=True, progress=False)
    rows, spk = [], {}
    for e, sy in zip(L, syms):
        try:
            d = df[sy].dropna(subset=["Close"]); d = d[d["Close"] > 0]
            if len(d) < 71: continue
            idx = d.index; Cc = d["Close"].values.astype(float); V = d["Volume"].fillna(0).values.astype(float)
            ok = d[["Open", "High", "Low"]].notna().all(axis=1).values
            O = d["Open"].values.astype(float)[ok]; H = d["High"].values.astype(float)[ok]; Lw = d["Low"].values.astype(float)[ok]; CA = Cc[ok]; IA = idx[ok]
            sa = sig_age(O, H, Lw, CA) if len(CA) > 25 else -1; mb = month_bear(IA, O, H, Lw, CA) if len(CA) else None
            c = Cc[-252:]; v = V[-252:]; t = idx[-252:]; n = len(c); p = c[-1]
            r = lambda k: round((p / c[n - 1 - k] - 1) * 100, 1) if n > k else None
            hi = c.max(); vs200 = round((p / c[-200:].mean() - 1) * 100, 1) if n >= 200 else None
            dv = d["Dividends"].fillna(0); cut = t[-1] - pd.Timedelta(days=365); div = float(dv[dv.index >= cut].sum())
            tv = float((c[-20:] * v[-20:]).sum())
            code = e[0]
            rows.append(dict(s=sy, n=e[1], g=e[2], cap=CAP.get(code, 0), mb=mb, sa=sa, p=int(round(p)), m1=r(21), m3=r(63), y1=r(min(n - 1, 250)), v200=vs200, dd=round((p / hi - 1) * 100, 1), dy=round(div / p * 100, 1), tv=int(round(tv / 20 / 1e8))))
            if vs200 is not None and vs200 >= 0 and len(CA) >= 100:          # 차트(일봉 390개 + 200일선)는 200일선 위 종목만 (추천 후보가 될 수 있는 것)
                K = 390; m200 = sma(list(CA), 200)
                spk[sy] = {"w": {"o": [round(x, 2) for x in O[-K:]], "h": [round(x, 2) for x in H[-K:]], "l": [round(x, 2) for x in Lw[-K:]], "c": [round(x, 2) for x in CA[-K:]], "m": [None if x is None else round(x, 2) for x in m200[-K:]]}}
        except Exception as ex:
            print("건너뜀", sy, ex)
    if len(rows) < 30: print("종목이 너무 적음:", len(rows)); sys.exit(1)
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    out = {"ok": True, "rows": rows, "spk": spk, "at": now.strftime("%m/%d %H:%M"), "ts": int(time.time())}
    json.dump(out, open("data/kretf.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("저장:", len(rows), "종목, 차트", len(spk), "개")
main()
