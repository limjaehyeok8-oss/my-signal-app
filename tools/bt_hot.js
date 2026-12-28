// 앱 index.html 의 wkClean·weeklyCd·superHot 코드를 글자 그대로 꺼내, 과거 주마다 '그 주까지의 봉 80개'(앱 서버가 주는 만큼)만 넣고 돌림
// 입력: 한 줄에 {t, ts, o, h, l, c} 주봉 → 출력: {t, g:[그 주에 초고점이 떠 있으면 40주선 대비 위치, 아니면 null]}
const fs = require("fs"), path = require("path"), src = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8").split(/\r?\n/);
const cut = (name) => { const a = src.findIndex((s) => s.startsWith("    function " + name + "(")), b = src.findIndex((s, i) => i > a && s === "    }"); if (a < 0 || b < 0) throw new Error(name + " 를 못 찾음"); return src.slice(a, b + 1).join("\n"); };
const superHot = new Function(["wkClean", "weeklyCd", "superHot"].map(cut).join("\n") + "\nreturn superHot;")();
require("readline").createInterface({ input: process.stdin }).on("line", (s) => {
  if (!s) return; const q = JSON.parse(s), n = q.c.length, up = q.c.map((_, i) => { if (i < 20) return false; const w = q.c.slice(i - 19, i + 1), m = w.reduce((a, b) => a + b, 0) / 20, sd = Math.sqrt(w.reduce((a, b) => a + (b - m) * (b - m), 0) / 19); return q.h[i] >= (m + 2 * sd) * 0.999999; });
  const g = q.c.map((_, i) => { if (i < 39 || !up.slice(Math.max(0, i - 6), i + 1).some(Boolean)) return null;                    // 최근 7주에 볼린저 상단이 한 번도 없으면 뜰 수 없으니 계산을 건너뜀
    const k = (a) => a.slice(Math.max(0, i - 79), i + 1), r = superHot({ ok: true, t: k(q.ts), o: k(q.o), h: k(q.h), l: k(q.l), c: k(q.c) }, q.t); return r ? r.g : null; });
  process.stdout.write(JSON.stringify({ t: q.t, g }) + "\n");
});
