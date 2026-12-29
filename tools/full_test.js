const { vm, ctx, fs } = require("./gas_harness");
vm.runInContext("isRegistered = function () { return true; }; _UF_BYPASS = true;", ctx);
const syms = (process.env.SYMS || "NTSK,365780.KS,NVDA").split(",");
for (const s of syms) {
  const t0 = Date.now(); let o = {};
  try { const a = vm.runInContext(`analyzeFastWeb("t", "${s}", false)`, ctx); o.fast = JSON.stringify(a).length; o.ok = a.ok; o.msg = a.msg; o.textLen = (a.text || "").length; o.cdKeys = a.cd ? Object.keys(a.cd).join(",") : null; } catch (e) { o.err = String(e.message).slice(0, 150); }
  for (const k of ["d", "w", "m"]) { try { const b = vm.runInContext(`getBbChart("t", "${s}", "${k}")`, ctx); o["bb" + k] = b.ok ? JSON.stringify(b).length : "x:" + (b.msg || ""); } catch (e) { o["bb" + k] = "err " + String(e.message).slice(0, 80); } }
  try { const b = vm.runInContext(`backtestForWeb("t", "${s}", 5)`, ctx); o.bt = b.ok ? JSON.stringify(b).length : "x:" + (b.msg || ""); o.btKeys = b.ok ? Object.keys(b).join(",") : null; } catch (e) { o.bt = "err " + String(e.message).slice(0, 100); }
  o.sec = ((Date.now() - t0) / 1000).toFixed(1); console.log(s, JSON.stringify(o));
}
