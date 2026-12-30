# bt_loss.py 와 같은 시험을 무작위 종목 1,200개를 더 뽑아서 다시 (적자 묶음 표본이 모자랄 때 보는 보충용)
from bt_loss import *
import bt_rec
def main():
    head1(); print("보충용: 나스닥·NYSE 보통주에서 무작위 1,200개 (load() 목록에 없는 종목)"); D = load(); have = {t for g in D["G"].values() for t in g[1]}; L = []
    for u, etf, tst in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6, 3), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4, 6)):
        for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
            p = ln.split("|")
            if len(p) > 6 and p[etf] != "Y" and p[tst] != "Y" and p[0].isalpha() and len(p[0]) <= 4 and p[0] not in have and not re.search(r"Warrant|Unit|Right|Preferred|Notes|Acquisition", p[1]): L.append(p[0])
    random.seed(23); L = random.sample(sorted(set(L)), 1200); S = bt_rec.fetch(L); d, u = build(S); print("\n===== 무작위 추가 · 가격 받은 종목 %d개 · 실적 받은 종목 %d개 · 표본 %d건 =====" % (len(S), u, len(d))); show(d)
if __name__ == "__main__": main()
