// 구글 Apps Script 코드(gs/*.gs)를 그대로 깃허브에서 돌려, 구글 하루 호출 한도가 막혔을 때 앱이 대신 읽을 파일(data/snap/*.json)을 만든다.
const fs = require("fs"), path = require("path"), vm = require("vm"), cp = require("child_process");
const root = path.join(__dirname, "..");
const mem = {};
const ctx = {
  console, Date, Math, JSON, Object, Array, String, Number, RegExp, parseInt, parseFloat, isNaN, isFinite, Error, Set, Map,
  Logger: { log() {} },
  CacheService: { getScriptCache: () => ({ get: () => null, put() {}, getAll: () => ({}), putAll() {}, remove() {} }) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: () => null, setProperty() {}, deleteProperty() {} }) },
  UrlFetchApp: {
    fetchAll(reqs) {
      const out = JSON.parse(cp.execFileSync(process.execPath, [path.join(__dirname, "snap_fetch_worker.js")], { input: JSON.stringify(reqs.map((r) => ({ url: r.url }))), maxBuffer: 1 << 29, stdio: ["pipe", "pipe", "inherit"] }).toString());
      return out.map((o) => ({ getResponseCode: () => o.code, getContentText: () => o.text }));
    },
    fetch(url) { return ctx.UrlFetchApp.fetchAll([{ url }])[0]; },
  },
  Utilities: {
    formatDate(d, tz, fmt) {
      const p = {}; new Intl.DateTimeFormat("en-GB", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", weekday: "short", hour12: false }).formatToParts(d).forEach((x) => { p[x.type] = x.value; });
      const wk = { Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 }[p.weekday]; const hh = p.hour === "24" ? "00" : p.hour;
      return fmt.replace("yyyy", p.year).replace("MM", p.month).replace("dd", p.day).replace("HHmm", hh + p.minute).replace("HH", hh).replace("mm", p.minute).replace("ss", p.second).replace(/\bu\b/, String(wk));
    },
    sleep() {},
  },
  SpreadsheetApp: new Proxy({}, { get() { throw new Error("시트는 깃허브에서 못 써요"); } }),
  ScriptApp: new Proxy({}, { get() { throw new Error("트리거는 깃허브에서 못 써요"); } }),
};
vm.createContext(ctx);
const files = fs.readdirSync(path.join(root, "gs")).filter((f) => /\.gs$/.test(f));
let src = ""; files.forEach((f) => { src += "\n" + fs.readFileSync(path.join(root, "gs", f), "utf8"); });
vm.runInContext(src + "\nisRegistered = function () { return true; };", ctx, { filename: "gs-all.js" });
const run = (code) => vm.runInContext(code, ctx);
const stamp = () => new Date().toISOString();
const outDir = path.join(root, "data", "snap"); fs.mkdirSync(outDir, { recursive: true });
const jobs = [["sectors", "getSectors('x')"], ["krEtf", "getKrEtf('x')"], ["secLeaders", "getSectorLeaders('x')"]];
let okCount = 0;
jobs.forEach(([name, call]) => {
  try {
    const r = run(call);
    if (!r || !r.ok || (name === "secLeaders" && !(r.secs && r.secs.length))) { console.log(name, "실패(저장 안 함):", r && r.msg); return; }
    r.snapAt = stamp(); r.snapKst = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(5, 16).replace("T", " ");
    fs.writeFileSync(path.join(outDir, name + ".json"), JSON.stringify(r)); okCount++;
    console.log(name, "저장", JSON.stringify(r).length, "bytes");
  } catch (e) { console.log(name, "오류:", e.message); }
});
if (!okCount) process.exit(1);
