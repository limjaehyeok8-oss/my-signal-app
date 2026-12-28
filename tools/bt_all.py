# 백테스트 8개를 한 번에: 자료는 한 번만 받고 동시에 돌려서 차례로 출력. 정보 제공용
import os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8"); import bt_c_lib as L
D = L.load(); print("받은 종목 수:", {k: len(v[1]) for k, v in D["G"].items()}, "· 마지막 날짜", max(x.index[-1] for x in D["G"]["미국 대형주"][1].values()).date())
N = os.environ.get("BT_LIST", "safe_sig_bt bt_c2 bt_c1 bt_c7 bt_c8 bt_bot bt_bb_fail").split(); run = []; todo = list(N); out = {}
while todo or run:
    while todo and len(run) < 4:
        n = todo.pop(0); f = open("/tmp/%s.txt" % n if os.name != "nt" else os.path.join(os.environ["TEMP"], n + ".txt"), "w+", encoding="utf8"); run.append((n, f, subprocess.Popen([sys.executable, os.path.join(L.HERE, n + ".py")], stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8"))))
    for r in list(run):
        if r[2].poll() is not None: r[1].seek(0); out[r[0]] = (r[2].returncode, r[1].read()); run.remove(r)
    time.sleep(.5)
for n in N: print("\n@@@ %s.py%s\n%s" % (n, "" if out[n][0] == 0 else " (오류)", out[n][1]))
