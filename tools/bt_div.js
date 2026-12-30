// 앱 index.html 의 weeklyDiv(주봉 하락 다이버) 코드를 글자 그대로 꺼내, 과거 주마다 '그 주까지의 봉 80개'만 넣고 돌림
// 입력: 한 줄에 {t, ts, o, h, l, c} 주봉 → 출력: {t, d:[그 주에 다이버가 떠 있으면 [마지막 피크 번호, 피크 수], 아니면 null]}
const fs = require("fs"), path = require("path"), src = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8").split(/\r?\n/);
const a = src.findIndex((s) => s.startsWith("    function weeklyDiv(")), b = src.findIndex((s, i) => i > a && s === "    }");
if (a < 0 || b < 0) throw new Error("weeklyDiv 를 못 찾음");
const weeklyDiv = new Function(src.slice(a, b + 1).join("\n") + "\nreturn weeklyDiv;")();
require("readline").createInterface({ input: process.stdin }).on("line", (s) => {
  if (!s) return; const q = JSON.parse(s);
  const d = q.c.map((_, i) => { if (i < 39) return null; const s0 = Math.max(0, i - 79), k = (x) => x.slice(s0, i + 1), r = weeklyDiv({ h: k(q.h), l: k(q.l), c: k(q.c) }); return r ? [s0 + r[r.length - 1], r.length] : null; });
  process.stdout.write(JSON.stringify({ t: q.t, d }) + "\n");
});
