# 새 소식 제목을 날짜와 함께 계속 쌓기 (나중에 "이런 제목 뒤 주가가 어떻게 됐나" 시험용). 제목·링크·출처·시각만 저장, 본문은 저장 안 함
# newshist 가지의 YYYY-MM.jsonl. seen = 우리가 처음 본 시각(미래 정보가 새지 않게 시험은 이 시각 기준으로)
import json, subprocess, time, os, sys
def sh(*a, ok=True): return subprocess.run(a, check=ok, capture_output=True, text=True)
W = "/tmp/nh"; N = json.load(open("sd/news_all.json", encoding="utf-8"))
for i in range(4):
    sh("git", "worktree", "remove", "--force", W, ok=False); sh("git", "branch", "-D", "newshist", ok=False)
    if sh("git", "fetch", "-q", "origin", "newshist", ok=False).returncode == 0: sh("git", "worktree", "add", "-B", "newshist", W, "FETCH_HEAD")
    else:
        sh("git", "worktree", "add", "--detach", W); sh("git", "-C", W, "checkout", "--orphan", "newshist"); sh("git", "-C", W, "rm", "-rfq", ".")
    have = {json.loads(l)["u"] for f in sorted(os.listdir(W)) if f.endswith(".jsonl") for l in open(f"{W}/{f}", encoding="utf-8")}
    now = int(time.time()); fn = time.strftime("%Y-%m", time.gmtime(now)) + ".jsonl"; n = 0
    with open(f"{W}/{fn}", "a", encoding="utf-8") as o:
        for x in sorted(N, key=lambda x: x["d"]):
            if x["u"] in have: continue
            have.add(x["u"]); n += 1; o.write(json.dumps({"seen": now, "d": x["d"], "k": x["k"], "s": x["s"], "t": x["t"], "u": x["u"]}, ensure_ascii=False) + "\n")
    print("새로 쌓은 제목", n, "· 전체", len(have))
    if not n: sys.exit()
    sh("git", "-C", W, "add", fn); sh("git", "-C", W, "-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com", "commit", "-qm", "제목 쌓기")
    if sh("git", "-C", W, "push", "-q", "origin", "newshist", ok=False).returncode == 0: sys.exit()
    time.sleep(5)
sys.exit("올리지 못함")
