// 전체 스캔(추천 탭)을 깃허브 러너에서 계산: gs/*.gs 코드를 그대로 불러와 refreshPicks 를 돌리고 결과를 data/picks.json 에 저장 (구글 호출 0)
const fs = require("fs"), vm = require("vm"), cp = require("child_process"), path = require("path");
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36";
const cache = new Map(), store = {}, props = {}, sheetCells = {};
const resp = (code, text) => ({ getResponseCode: () => code, getContentText: () => text });
function curlSync(url, opt) {
  opt = opt || {};
  try {
    const hf = require("os").tmpdir() + "/h" + process.pid + "_" + Math.random().toString(36).slice(2), args = ["-s", "-m", "30", "-D", hf, "-w", "\n%{http_code}"], hd = Object.assign({}, opt.headers || {});
    if (!hd["User-Agent"]) args.push("-A", UA);
    Object.keys(hd).forEach((k) => args.push("-H", k + ": " + hd[k]));
    if (String(opt.method || "").toLowerCase() === "post") { args.push("-X", "POST"); if (opt.contentType) args.push("-H", "Content-Type: " + opt.contentType); args.push("--data-binary", String(opt.payload || "")); }
    args.push(url);
    const o = cp.execFileSync("curl", args, { maxBuffer: 80e6 }).toString(), i = o.lastIndexOf("\n"), heads = {};
    try { fs.readFileSync(hf, "utf8").split(/\r?\n/).forEach((ln) => { const m = ln.match(/^([^:]+):\s*(.*)$/); if (m) { const k = m[1].toLowerCase(); (heads[k] = heads[k] || []).push(m[2]); } }); fs.unlinkSync(hf); } catch (e) {}
    const r = resp(Number(o.slice(i + 1)) || 0, o.slice(0, i)); r.getAllHeaders = () => { const x = {}; Object.keys(heads).forEach((k) => { x[k] = heads[k].length === 1 ? heads[k][0] : heads[k]; }); return x; }; return r;
  } catch (e) { return resp(0, ""); }
}
const fetchOne = (r, o) => { const u = typeof r === "string" ? r : r.url, op = typeof r === "string" ? o : r; return cache.get(u) || curlSync(u, op); };
const cs = {
  GH_RUN: true,                                                    // 깃허브에서 도는 중 (gs 코드가 깃허브 결과를 다시 가져오지 않고 직접 계산하게)
  console, Date, Math, JSON, parseInt, parseFloat, isNaN, Number, String, Array, Object, RegExp, Error, Infinity, NaN, encodeURIComponent, decodeURIComponent, escape, unescape,
  Logger: { log: () => {} },
  UrlFetchApp: { fetch: fetchOne, fetchAll: (rs) => rs.map((r) => fetchOne(r)) },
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
const files = fs.readdirSync("gs").filter((f) => f.endsWith(".gs")).sort();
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
  _qualityFill = function () {}; botFollowRun = function () {}; notifyRecSubs = function () {}; runLog = function () {}; _picksFresh = function () { return false; };
`, Object.assign(ctx, { __sheet: fakeSheet }));

module.exports = { vm, ctx, cache, resp, sheetCells, UA, fs };
