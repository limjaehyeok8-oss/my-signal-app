# 서버(Apps Script) 상태 확인: 공개 GET 한 번 + 가짜 토큰으로 getWatch 한 번 (토큰·개인 자료 안 씀)
import urllib.request, urllib.error, json, time
U = "https://script.google.com/macros/s/AKfycbyjHP1DGPoYL9njJb_ok6WnpKTUaLUObZjFwqLGa8JJR8mS5roAqb6F0h_MAobuVSTz-g/exec"
def show(nm, req):
    t = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=60); b = r.read().decode("utf-8", "replace"); print(nm, r.status, f"{time.time()-t:.1f}s", b[:400].replace("\n", " "))
    except urllib.error.HTTPError as e: print(nm, "HTTP", e.code, e.read().decode("utf-8", "replace")[:400].replace("\n", " "))
    except Exception as e: print(nm, "오류", repr(e)[:300])
show("GET ", urllib.request.Request(U))
show("POST getWatch(가짜 토큰)", urllib.request.Request(U, data=json.dumps({"action": "getWatch", "token": "ping-test-invalid"}).encode(), headers={"Content-Type": "text/plain;charset=utf-8"}))
show("POST getFriendInfo(가짜 토큰)", urllib.request.Request(U, data=json.dumps({"action": "getFriendInfo", "token": "ping-test-invalid"}).encode(), headers={"Content-Type": "text/plain;charset=utf-8"}))
