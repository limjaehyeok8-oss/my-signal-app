const { vm, ctx, cache, resp, sheetCells, UA, fs } = require("./gas_harness");
(async () => {
  let U = vm.runInContext("pickUniverse()", ctx);
  try { const ex = fs.readFileSync("data/px_extra.txt", "utf8").split(/\s+/).map((x) => x.trim().toUpperCase()).filter((x) => /^[A-Z0-9.\-]{1,10}$/.test(x)); ex.forEach((s) => { if (!U.includes(s)) U.push(s); }); } catch (e) {}
  vm.runInContext("pickUniverse = function () { return " + JSON.stringify(U) + "; };", ctx);
  const t0 = Date.now(), urls = []; U.forEach((s) => { const b = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s); urls.push(b + "?range=1y&interval=1d", b + "?range=5y&interval=1wk"); });
  console.log("종목", U.length, "개 / 요청", urls.length, "건 미리 받기"); let i = 0, ok = 0, bad = 0, r429 = 0;
  await Promise.all(Array.from({ length: 12 }, async () => { while (i < urls.length) { const u = urls[i++]; for (let t = 0; t < 3; t++) { try { const r = await fetch(u, { headers: { "User-Agent": UA } }); if (r.status === 429) { r429++; await new Promise((z) => setTimeout(z, 1500 * (t + 1))); continue; } const x = await r.text(); cache.set(u, resp(r.status, x)); if (r.status === 200) ok++; else bad++; break; } catch (e) { await new Promise((z) => setTimeout(z, 800)); } } } }));
  console.log("받음", ok, "실패", bad, "429", r429);
  if (ok < urls.length * 0.6) { console.log("너무 적게 받아서 저장 안 함"); process.exit(1); }
  const out = vm.runInContext("refreshPicks()", ctx);
  const get = (c) => { try { return JSON.parse(sheetCells["2," + c] || "null"); } catch (e) { return null; } };
  const res = { updated: sheetCells["2,1"], scanned: out && out.scanned, total: out && out.total, out: out || {}, bbs: get(3), ai: get(4), flip: get(5), groups: vm.runInContext("Object.keys(PICK_GROUPS)", ctx), ts: Date.now(), t0, ver: vm.runInContext("PICKS_VER", ctx) };
  fs.mkdirSync("sd", { recursive: true }); fs.writeFileSync("sd/picks.json", JSON.stringify(res)); fs.writeFileSync("sd/breakout.json", JSON.stringify({ updated: res.updated, list: (out && out.bo) || [], deep: (out && out.dp) || [] }));
  console.log("저장 완료 scanned", res.scanned, "/", res.total, "items", Object.keys((out && out.items) || {}).length, "bbs", (res.bbs || []).length, "ai", (res.ai || []).length);
})();
