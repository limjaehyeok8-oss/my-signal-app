import requests, datetime
d = datetime.date.today()
n = 0
while n < 4:
    d -= datetime.timedelta(days=1)
    if d.weekday() > 4: continue
    u = f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt"
    r = requests.get(u, timeout=30); n += 1
    print(d, r.status_code, len(r.text))
    if r.status_code == 200:
        L = r.text.splitlines(); print(L[0]); print([x for x in L if "|NVDA|" in x][:2]); print([x for x in L if "|TQQQ|" in x][:2])
