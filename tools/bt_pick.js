// 앱 서버의 실적 점수 코드(gs/Quality.gs _qScore)를 그대로 불러 점수를 냄. 한 줄 = {"i":번호,"s":{"OperatingRevenue":[..],...}}
const fs = require("fs"), path = require("path"), vm = require("vm"), ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "gs", "Quality.gs"), "utf8"), ctx);
const out = fs.readFileSync(0, "utf8").split("\n").filter(Boolean).map((l) => { const q = JSON.parse(l); ctx.__f = Object.keys(q.s).map((k) => ({ meta: { type: ["quarterly" + k] }, ["quarterly" + k]: q.s[k].map((v) => ({ reportedValue: { raw: v } })) })); const r = vm.runInContext("_qScore(__f)", ctx); return JSON.stringify([q.i, r ? r.q : null]); });
process.stdout.write(out.join("\n") + "\n");
