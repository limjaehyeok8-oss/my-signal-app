// 전체 스캔(추천 탭)을 깃허브 러너에서 계산: gs/*.gs 코드를 그대로 불러와 refreshPicks 를 돌리고 결과를 data/picks.json 에 저장 (구글 호출 0)
const fs = require("fs"), vm = require("vm"), cp = require("child_process"), path = require("path");
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36";
const cache = new Map(), store = {}, props = {}, sheetCells = {};
const resp = (code, text) => ({ getResponseCode: () => code, getContentText: () => text });
function curlSync(url) {
  try { const o = cp.execFileSync("curl", ["-s", "-m", "30", "-A", UA, "-w", "\n%{http_code}", url], { maxBuffer: 80e6 }).toString(), i = o.lastIndexOf("\n"); return resp(Number(o.slice(i + 1)) || 0, o.slice(0, i)); } catch (e) { return resp(0, ""); }
}
const fetchOne = (r) => { const u = typeof r === "string" ? r : r.url; return cache.get(u) || curlSync(u); };
const cs = {
  console, Date, Math, JSON, parseInt, parseFloat, isNaN, Number, String, Array, Object, RegExp, Error, Infinity, NaN, encodeURIComponent, decodeURIComponent, escape, unescape,
  Logger: { log: () => {} },
  UrlFetchApp: { fetch: fetchOne, fetchAll: (rs) => rs.map(fetchOne) },
  CacheService: { getScriptCache: () => ({ get: (k) => store[k] == null ? null : store[k], put: (k, v) => { store[k] = v; }, remove: (k) => { delete store[k]; }, getAll: (ks) => { const o = {}; ks.forEach((k) => { if (store[k] != null) o[k] = store[k]; }); return o; }, putAll: (o) => Object.assign(store, o) }) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => props[k] == null ? null : props[k], setProperty: (k, v) => { props[k] = String(v); }, deleteProperty: (k) => { delete props[k]; }, getProperties: () => Object.assign({}, props), setProperties: (o) => Object.assign(props, o) }) },
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {}, waitLock: () => {} }) },
  ScriptApp: { newTrigger: () => { throw new Error("no trigger"); }, getProjectTriggers: () => [], deleteTrigger: () => {} },
  Utilities: {
    formatDate: (d, tz, fmt) => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }).formatToParts(d).map((x) => [x.type, x.value])); return fmt.replace("yyyy", p.year).replace("MM", p.month).replace("dd", p.day).replace("HH", p.hour).replace("mm", p.minute).replace("ss", p.second); },
    sleep: () => {}, base64Encode: (s) => Buffer.from(s).toString("base64"), base64Decode: (s) => Array.from(Buffer.from(s, "base64")),
  },
  SpreadsheetApp: { openById: () => { throw new Error("no sheet"); } },
};
const ctx = vm.createContext(cs);
const files = fs.readdirSync("gs").filter((f) => f.endsWith(".gs") && f !== "backtest.gs").sort();
for (const f of files) {
  let src = fs.readFileSync(path.join("gs", f), "utf8");
  if (f === "Picks.gs") src = src.replace(/\d\.\d \* 60 \* 1000/g, "99 * 60 * 1000");            // 6분 제한 없음
  try { vm.runInContext(src, ctx, { filename: f }); } catch (e) { console.log("불러오기 실패", f, e.message); }
}
const fakeSheet = {
  getLastRow: () => Math.max(1, ...Object.keys(sheetCells).map((k) => Number(k.split(",")[0]))), getLastColumn: () => 5,
  getRange: (r, c, nr, nc) => { nr = nr || 1; nc = nc || 1; return {
    getValue: () => sheetCells[r + "," + c] || "", getValues: () => Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => sheetCells[(r + i) + "," + (c + j)] || "")),
    setValue: (v) => { sheetCells[r + "," + c] = v; }, setValues: (a) => a.forEach((row, i) => row.forEach((v, j) => { sheetCells[(r + i) + "," + (c + j)] = v; })), clearContent: () => {} }; },
  appendRow: () => {}, getName: () => "picks",
};
vm.runInContext(`
  getPicksSheet = function () { return __sheet; }; getHoldingsSheet = function () { return { getLastRow: function () { return 1; }, getRange: function () { return { getValues: function () { return []; } }; } }; };
  _pickAutoFill = function () {}; _qualityFill = function () {}; botFollowRun = function () {}; notifyRecSubs = function () {}; runLog = function () {}; _picksFresh = function () { return false; };
`, Object.assign(ctx, { __sheet: fakeSheet }));
(async () => {
  let U = vm.runInContext("pickUniverse()", ctx);
  try { const ex = fs.readFileSync("data/px_extra.txt", "utf8").split(/\s+/).map((x) => x.trim().toUpperCase()).filter((x) => /^[A-Z0-9.\-]{1,10}$/.test(x)); ex.forEach((s) => { if (!U.includes(s)) U.push(s); }); } catch (e) {}
  vm.runInContext("pickUniverse = function () { return " + JSON.stringify(U) + "; };", ctx);
  const urls = []; U.forEach((s) => { const b = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s); urls.push(b + "?range=1y&interval=1d", b + "?range=5y&interval=1wk"); });
  console.log("종목", U.length, "개 / 요청", urls.length, "건 미리 받기"); let i = 0, ok = 0, bad = 0, r429 = 0;
  await Promise.all(Array.from({ length: 12 }, async () => { while (i < urls.length) { const u = urls[i++]; for (let t = 0; t < 3; t++) { try { const r = await fetch(u, { headers: { "User-Agent": UA } }); if (r.status === 429) { r429++; await new Promise((z) => setTimeout(z, 1500 * (t + 1))); continue; } const x = await r.text(); cache.set(u, resp(r.status, x)); if (r.status === 200) ok++; else bad++; break; } catch (e) { await new Promise((z) => setTimeout(z, 800)); } } } }));
  console.log("받음", ok, "실패", bad, "429", r429);
  if (ok < urls.length * 0.6) { console.log("너무 적게 받아서 저장 안 함"); process.exit(1); }
  const out = vm.runInContext("refreshPicks()", ctx);
  const get = (c) => { try { return JSON.parse(sheetCells["2," + c] || "null"); } catch (e) { return null; } };
  const res = { updated: sheetCells["2,1"], scanned: out && out.scanned, total: out && out.total, out: out || {}, bbs: get(3), ai: get(4), flip: get(5), groups: vm.runInContext("Object.keys(PICK_GROUPS)", ctx), ts: Date.now() };
  fs.mkdirSync("sd", { recursive: true }); fs.writeFileSync("sd/picks.json", JSON.stringify(res));
  console.log("저장 완료 scanned", res.scanned, "/", res.total, "items", Object.keys((out && out.items) || {}).length, "bbs", (res.bbs || []).length, "ai", (res.ai || []).length);
})();
