# 스마트머니 자료 출처 접속 확인 (러너에서): ARK 보유 CSV, 의원 매매 공시 JSON
import urllib.request
U = [
 "https://assets.ark-funds.com/fund-documents/funds-etf-csv/ARK_INNOVATION_ETF_ARKK_HOLDINGS.csv",
 "https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json",
 "https://senate-stock-watcher-data.s3-us-west-2.amazonaws.com/aggregate/all_transactions.json",
 "https://housestockwatcher.com/api",
 "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/2026FD.zip",
 "https://www.ark-funds.com/funds/arkk",
 "https://raw.githubusercontent.com/ark-invest/holdings/main/README.md",
]
for u in U:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
        b = r.read(600); print("OK", r.status, u, len(b), repr(b[:200]))
    except Exception as e:
        print("FAIL", u, str(e)[:100])
