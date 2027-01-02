# 새 소식 중요도(1 상 · 2 중 · 3 하)를 러너 안에서 돌리는 작은 공개 모델(Ollama)로 매김. 구글 호출 없음.
# 틀린 판단은 tools/news_imp_examples.json 에 예시를 추가하면 다음 판단부터 참고함. 모델이 안 돌면 news.json 은 그대로 둠(앱이 제목 단어 기준으로 표시).
import json, os, sys, time, urllib.request
MODEL = "qwen2.5:3b"
def load(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def main(old_path):
    R = load("sd/news.json", None)
    if not R: return
    D = load("sd/desc.json", {}); O = load(old_path, {})
    EX = load("tools/news_imp_examples.json", [])
    VER = MODEL + ":2:" + str(len(EX))                       # 예시가 늘면 다시 매김
    done = {q["u"]: q["i"] for k in ("yt", "mk", "co", "pq") for q in O.get(k, []) if q.get("i") and O.get("iv") == VER}
    system = ("너는 주식·코인 투자자를 위해 소식의 중요도를 고른다. 내용을 읽고 판단한다.\n"
              "상: 시장 전체나 큰 업종의 가격을 바로 움직일 수 있는 일 (금리·물가·전쟁·관세·큰 회사 실적·급등락·규제)\n"
              "중: 투자에 참고할 만하지만 당장 가격을 크게 움직이지는 않는 일\n"
              "하: 투자와 거의 상관없는 일 (역사·종교·생활·홍보·행사)\n"
              "상은 드물다. 오늘 꼭 알아야 하는 큰 사건만 상이다. 전망·의견·전략·분석·칼럼·개인 지갑 거래·홍보는 사건이 아니므로 상이 아니다. 애매하면 중이다.\n"
              "상, 중, 하 중 한 글자로만 답한다.")
    shots = []
    for e in EX[-40:]: shots += [{"role": "user", "content": "제목: " + e["t"]}, {"role": "assistant", "content": e["i"]}]
    n = 0; t0 = time.time()
    for k in ("yt", "mk", "co", "pq"):
        for x in R.get(k, []):
            if x["u"] in done: x["i"] = done[x["u"]]; continue
            if time.time() - t0 > 720: continue            # 12분 넘으면 나머지는 다음 번에
            msg = "제목: " + x["t"] + (("\n내용: " + D[x["u"]]) if D.get(x["u"]) else "")
            body = {"model": MODEL, "stream": False, "messages": [{"role": "system", "content": system}] + shots + [{"role": "user", "content": msg}],
                    "options": {"temperature": 0, "num_predict": 4, "num_ctx": 4096}}
            try:
                q = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(q, timeout=180) as r: a = json.load(r)["message"]["content"].strip()
            except Exception as err: print("판단 실패", repr(err)); continue
            v = {"상": 1, "중": 2, "하": 3}.get(a[:1])
            if v: x["i"] = v; n += 1; print(a[:1], x["t"][:60])
    R["iv"] = VER
    json.dump(R, open("sd/news.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("새로 매김", n, "개 · %.0f초" % (time.time() - t0))
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main(sys.argv[1])
