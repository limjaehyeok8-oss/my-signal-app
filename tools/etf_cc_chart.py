# 커버드콜 ETF 차트: 분배금 포함(총수익, 파랑) vs 가격만(회색), 200일선(주황)
import subprocess, sys; subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'matplotlib'], check=False)
import re, json, urllib.request, warnings, yfinance as yf, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm, subprocess
warnings.filterwarnings("ignore")
try:
    subprocess.run(["sudo", "apt-get", "install", "-y", "-qq", "fonts-nanum"], check=False, capture_output=True); fm._load_fontmanager(try_read_cache=False)
    for f in fm.findSystemFonts():
        if "Nanum" in f: fm.fontManager.addfont(f)
    plt.rcParams["font.family"] = "NanumGothic"; plt.rcParams["axes.unicode_minus"] = False
except Exception: pass
r = urllib.request.urlopen(urllib.request.Request("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("euc-kr", "ignore")
items = json.loads(r)["result"]["etfItemList"]
want = ["486290", "482730", "474220", "458760", "483290", "0008S0", "490590", "491620", "458750", "276970", "441640", "472150"]
nm = {x["itemcode"]: x["itemname"] for x in items}
fig, axs = plt.subplots(4, 3, figsize=(17, 15)); axs = axs.ravel()
for ax, c in zip(axs, want):
    try:
        p = yf.download(c + ".KS", start="2023-06-01", auto_adjust=False, progress=False); t = yf.download(c + ".KS", start="2023-06-01", auto_adjust=True, progress=False)
        p.columns = [a[0] if isinstance(a, tuple) else a for a in p.columns]; t.columns = [a[0] if isinstance(a, tuple) else a for a in t.columns]
        p = p["Close"].dropna(); t = t["Close"].dropna()
        ax.plot(p.index, p / p.iloc[0] * 100, color="#9aa0a6", lw=1.2, label="가격만"); ax.plot(t.index, t / t.iloc[0] * 100, color="#1e6fe8", lw=1.8, label="분배금 포함")
        ax.plot(t.index, (t / t.iloc[0] * 100).rolling(200).mean(), color="#ffa63c", lw=1.2, label="200일선(분배금 포함)")
        ax.axhline(100, color="#ccc", lw=0.6); ax.set_title("%s (%s)  분배금포함 %+.0f%%" % (nm.get(c, c)[:26], c, (t.iloc[-1] / t.iloc[0] - 1) * 100), fontsize=10)
        ax.tick_params(labelsize=8)
    except Exception as e: ax.set_title(c + " 실패")
axs[0].legend(fontsize=8); plt.tight_layout(); plt.savefig("data/cc_chart.png", dpi=70)
print("ok")
