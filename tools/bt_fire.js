// 앱 index.html 의 wkClean·weeklyCd 를 그대로 꺼내, 주마다 '그 주까지의 봉 80개'로 돌려 마지막 주의 초고점 여부·누적 횟수(hpn)·급등(hps)을 냄
// 입력: 한 줄에 {t, ts, o, h, l, c} → 출력: {t, n:[그 주 초고점 횟수(52주 안 누적) 또는 null], s:[급등 0/1]}
const fs = require("fs"), path = require("path"), src = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8").split(/\r?\n/);
const cut = (name) => { const a = src.findIndex((s) => s.startsWith("    function " + name + "(")), b = src.findIndex((s, i) => i > a && s === "    }"); if (a < 0 || b < 0) throw new Error(name + " 를 못 찾음"); return src.slice(a, b + 1).join("\n"); };
const weeklyCd = new Function(["wkClean", "weeklyCd"].map(cut).join("\n") + "\nreturn weeklyCd;")();
require("readline").createInterface({ input: process.stdin }).on("line", (x) => {
  if (!x) return; const q = JSON.parse(x), N = q.c.length, up = q.c.map((_, i) => { if (i < 20) return false; const w = q.c.slice(i - 19, i + 1), m = w.reduce((a, b) => a + b, 0) / 20, sd = Math.sqrt(w.reduce((a, b) => a + (b - m) * (b - m), 0) / 19); return q.h[i] >= (m + 2 * sd) * 0.999999; });
  const n = [], s = [];
  for (let i = 0; i < N; i++) { n.push(null); s.push(0); if (i < 39 || !up[i]) continue;
    const k = (a) => a.slice(Math.max(0, i - 79), i + 1); let r = null; try { r = weeklyCd({ ok: true, t: k(q.ts), o: k(q.o), h: k(q.h), l: k(q.l), c: k(q.c) }, q.t); } catch (e) {}
    if (r && r.hp && r.hp[r.hp.length - 1] != null) { n[i] = r.hpn[r.hpn.length - 1]; s[i] = r.hps[r.hps.length - 1] ? 1 : 0; } }
  process.stdout.write(JSON.stringify({ t: q.t, n, s }) + "\n");
});
