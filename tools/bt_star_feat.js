// ⭐ 시험용: 앱 서버 코드(gs/*.gs)를 그대로 불러 과거 날짜의 AI 점수·추천 신호·공통 제외 조건을 계산 (그날까지의 봉만). bt_c_feat.js 의 불러오기 부분을 그대로 씀
const fs0 = require("fs"), path0 = require("path");
let head = fs0.readFileSync(path0.join(__dirname, "bt_c_feat.js"), "utf8"); head = head.slice(0, head.indexOf("let err = 0"));
if (head.indexOf("return {aiX:") < 0) throw new Error("bt_c_feat.js 모양이 바뀜");
head = head.replace("return {aiX:", "return {_aiScoreQuick, _pickJunkFalling, _hlW, PICK_GROUP_OF, PICK_NEXT_SECS, aiX:");
const L = new Function("require", "__dirname", head + "\nreturn {app, pack, setNow: (t) => { NOW = t; }};")(require, __dirname), app = L.app, pack = L.pack;
let err = 0, first = "";
function star(q) {
  const n = q.c.length, row = (i) => [q.ts[i], q.o[i], q.h[i], q.l[i], q.c[i], q.v[i]], wk = [], at = []; let cur = null;
  for (let i = 0; i < n; i++) { const w = Math.floor((q.ts[i] / 86400 + 3) / 7); if (w !== cur) { cur = w; wk.push(i); } at[i] = wk.length - 1; }
  const agg = (s, e) => { const r = row(s); for (let i = s + 1; i <= e; i++) { r[2] = Math.max(r[2], q.h[i]); r[3] = Math.min(r[3], q.l[i]); r[4] = q.c[i]; r[5] += q.v[i]; } return r; };
  const full = wk.map((s, i) => agg(s, i + 1 < wk.length ? wk[i + 1] - 1 : n - 1));
  return q.e.map((i) => {
    try {
      L.setNow((q.ts[i] + 7.5 * 3600) * 1000);
      const m = Math.min(252, i + 1), k = at[i], s0 = Math.max(0, k - 260), sc = q.c[i] / q.a[i];
      const d = pack(Array.from({ length: m }, (_, z) => row(i + 1 - m + z))), w = pack(full.slice(s0, k).concat([agg(wk[k], i)]));
      d.closes = d.closes.map((_, z) => q.a[i + 1 - m + z] * sc); w.closes = w.closes.map((_, z) => { const y = s0 + z; return q.a[y === k ? i : wk[y + 1] - 1] * sc; });
      const al = d.closes.length, p = d.closes[al - 1]; if (al < 120 || w.closes.length < 20 || p < 3) return null;
      const t = String(app._trPW(d, w)).split("|"), bw = app._boxW(d), ok = app._mbW(w) !== 1 && app._hlW(w) !== 0 && !(bw != null && bw < 50) && t[1] === "상승" && (t[2] === "상승" || !t[2]) && t[0] !== "하락" ? 1 : 0;    // 앱 화면 trOk
      const bad = app._pickJunkFalling(q.t, d) || app._pickFlat(d, w); let ai = 0, awk = 0;
      if (p > app.calculateMA(d.closes, 20) && p > app.calculateMA(w.closes, 20) && !bad) { const a = app._aiScoreQuick(d, w, app.calculateHeikinAshi_GAS(d), app.calculateHeikinAshi_GAS(w)); if (a && a.score >= 3) { ai = a.score; awk = a.wk; } }
      let sig = 0, ps = 0; if (ok && !bad) { const r = app.pickOne(q.t, d, w); if (r && !r.lt && (r.sc >= 1 || app.PICK_NEXT_SECS[app.PICK_GROUP_OF[q.t]]) && r.tag.some((x) => x.indexOf("☘️") !== 0)) { sig = 1; ps = r.sc; } }
      return [ai, awk, +((p / d.closes[al - 2] - 1) * 100).toFixed(1), ok && !bad ? 1 : 0, sig, ps, t[0] === "상승" ? 2 : 1, app.PICK_GROUP_OF[q.t] || ""];
    } catch (e) { err++; if (!first) first = String(e.stack).slice(0, 300); return null; } });
}
const rl = require("readline").createInterface({ input: process.stdin });
rl.on("line", (s) => { if (s) { const q = JSON.parse(s); process.stdout.write(JSON.stringify({ t: q.t, f: star(q) }) + "\n"); } });
rl.on("close", () => { if (err) process.stderr.write("계산 오류 " + err + "건 " + first + "\n"); });
