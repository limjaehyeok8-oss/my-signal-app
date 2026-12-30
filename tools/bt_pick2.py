# 초록 테두리 조건 중 '실적'을 뺀 두 개(매수 점수 4/4 + 40주선 +60% 미만)의 성적. SEC가 과거 실적 접속을 거절해 실적 조건은 못 잼. bt_pick.py 를 그대로 쓰고 실적 줄만 숨김. 정보 제공용
import re, bt_pick as P
from bt_pick import *
HIDE = ("실적 70", "★", "실적 높은", "실적 40", "→ 같은 달", "실적 점수 =")
class Out:                                                      # 실적이 들어간 줄은 의미가 없으니 출력하지 않음
    def __init__(s, f): s.f = f; s.b = ""
    def write(s, x):
        s.b += x
        while "\n" in s.b:
            l, s.b = s.b.split("\n", 1)
            if not any(h in l for h in HIDE): s.f.write(l.replace(" (실적 안 봄)", "").replace("지금처럼 (점수 안 봄)", "지금처럼") + "\n")
    def flush(s): s.f.flush()
def etfs():                                                     # ETF·레버리지·원자재 묶음은 뺌 (회사만)
    src = open(os.path.join(HERE, "..", "gs", "Picks.gs"), encoding="utf8").read(); out = set()
    for nm, body in re.findall(r'^\s*"([^"]+)":\s*\[([^\]]*)\]', src, re.M):
        if any(k in nm for k in ("ETF", "레버리지", "금·채권", "크립토")): out |= set(re.findall(r'"([A-Z0-9.\-]+)"', body))
    return out - {"COIN", "MSTR", "HOOD"}
def main():
    sys.stdout.reconfigure(encoding="utf-8"); sys.stdout = Out(sys.stdout)
    print("매수 점수 4/4 + 40주선 +60% 미만 (초록 테두리에서 실적 조건을 뺀 두 개)의 과거 성적"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (지금 살아 있는 종목만). '같은 달 아무거나보다'를 볼 것. 괄호 = 95%% 범위. 비용 %.2f%%, 배당 포함" % FEE)
    D0 = load(); A = D0["G"]["미국 대형주"][1]; B = D0["G"]["미국 아무 종목(추첨)"][1]; C = CACHE + ".app"
    if os.path.exists(C): U = pickle.load(open(C, "rb"))
    else: U = fetch([t for t in universe() if t not in A and t not in B]); pickle.dump(U, open(C, "wb"))
    X = etfs(); al = {t: x for t, x in {**A, **B, **U}.items() if t not in X}; fd = np.arange(700000, 745000, 90); Q = {t: (fd, np.zeros(len(fd))) for t in al}
    D = table(al, D0["REG"]["US"], Q); APP = set(universe())
    for nm, ks in (("미국 대형주", set(A)), ("미국 아무 종목(추첨)", set(B)), ("앱 추천 후보 목록", APP)):
        report(nm, al, D[D.t.isin(ks)]); bot(nm, {t: x for t, x in al.items() if t in ks}, D0["REG"]["US"], Q, z4, g40)
    sys.stdout.flush()
if __name__ == "__main__": main()
