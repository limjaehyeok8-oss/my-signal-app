// 구글 한도 대비: 서버가 계산하는 분석(글·차트 숫자·색 구간·예상)·볼린저(일/주/월)·백테스트를 러너에서 같은 코드로 돌려 종목별 파일(full/<티커>.json.gz)로 저장
const { vm, ctx, fs } = require("./gas_harness"); const zlib = require("zlib");
vm.runInContext("isRegistered = function () { return true; }; _UF_BYPASS = true;", ctx);
const add = (set, s) => { s = String(s || "").trim().toUpperCase(); if (/^[A-Z0-9.\-]{1,12}$/.test(s)) set.add(s); };
const set = new Set();
try { const P = JSON.parse(fs.readFileSync("sd/picks.json", "utf8")), o = P.out || {};
  Object.values(o.items || {}).forEach((a) => Array.isArray(a) && a.forEach((x) => add(set, x.s)));
  [o.highs, P.bbs, P.ai, P.flip, o.next].forEach((a) => (a || []).forEach((x) => add(set, x.s))); } catch (e) { console.log("picks 읽기 실패", e.message); }
try { JSON.parse(fs.readFileSync("data/kretf.json", "utf8")).rows.forEach((x) => add(set, x.s)); } catch (e) {}
try { Object.keys(JSON.parse(fs.readFileSync("data/heat.json", "utf8")).q || {}).forEach((s) => add(set, s)); } catch (e) {}
try { fs.readFileSync("data/px_extra.txt", "utf8").split(/\s+/).forEach((s) => add(set, s)); } catch (e) {}
add(set, "SPY");
const L = [...set].slice(0, Number(process.env.MAXN || 900)); console.log("대상", L.length, "종목");
fs.mkdirSync("full", { recursive: true });
const t00 = Date.now(); let ok = 0, tot = 0;
const run = (code) => { try { return vm.runInContext(code, ctx); } catch (e) { return { ok: false, msg: String(e.message).slice(0, 80) }; } };
for (const s of L) {
  if (Date.now() - t00 > 80 * 60 * 1000) { console.log("시간 한도로 멈춤"); break; }
  const o = { s, at: Date.now() }; const f = run(`analyzeFastWeb("t","${s}",false)`);
  if (f && f.ok) { delete f.ms; delete f.fs; delete f.as; delete f.cached; o.fast = f; } else { tot++; continue; }
  { const sp = run(`getSparks("t",["${s}"])`); if (sp && sp.ok && sp.map && sp.map[s]) o.sp = sp.map[s]; }      // 카드 미니 차트(캔들·신호·다이버 표시까지): 앱이 구글 대신 이걸 읽음
  ["w", "m"].forEach((iv) => { const r = run(`getSparksHM("t",["${s}"],"${iv}")`); if (r && r.ok && r.map && r.map[s]) o["h" + iv] = r.map[s]; });   // 주봉·월봉 하이킨아시 미니 차트 (앱이 구글 대신 읽음)
  const bd = run(`getBbChart("t","${s}","d")`), bw = run(`getBbChart("t","${s}","w")`), bm = run(`getBbChart("t","${s}","m")`);
  if (bd && bd.ok) o.bd = bd; if (bw && bw.ok) o.bw = bw; if (bm && bm.ok) o.bm = bm;
  const bt = run(`backtestForWeb("t","${s}",5)`); if (bt && bt.ok) o.bt = bt;
  fs.writeFileSync("full/" + s.replace(/\//g, "_") + ".json.gz", zlib.gzipSync(JSON.stringify(o))); ok++; tot++;
}
fs.writeFileSync("full/_meta.json", JSON.stringify({ at: new Date(Date.now() + 9 * 3600e3).toISOString().slice(5, 16).replace("T", " ").replace("-", "/"), n: ok }));
console.log("저장", ok, "/", tot, "용량", require("child_process").execSync("du -sh full").toString().trim());
if (ok < tot * 0.5) process.exit(1);
