// 부모 프로세스가 stdin 으로 [{url}] 를 주면 병렬로 받아 [{code,text}] 를 stdout 으로 돌려줌 (Apps Script 의 동기식 fetchAll 흉내용)
const chunks = []; process.stdin.on("data", (d) => chunks.push(d));
process.stdin.on("end", async () => {
  const reqs = JSON.parse(Buffer.concat(chunks).toString() || "[]"), out = new Array(reqs.length);
  let next = 0;
  const one = async (r) => {
    for (let a = 0; a < 6; a++) {
      const url = a % 2 ? r.url.replace("query1.", "query2.") : r.url;
      try {
        const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept": "application/json" } });
        const text = await res.text();
        if (res.status === 429 && a < 5) { await new Promise((z) => setTimeout(z, 2000 * (a + 1) + Math.random() * 1000)); continue; }
        if (res.status !== 200 && !global.__w) { global.__w = 1; console.error("첫 실패:", res.status, r.url, text.slice(0, 120)); }
        return { code: res.status, text };
      } catch (e) { if (!global.__e) { global.__e = 1; console.error("fetch 오류:", e && e.message, e && e.cause && e.cause.message); } if (a === 5) return { code: 0, text: "" }; await new Promise((z) => setTimeout(z, 800)); }
    }
  };
  await Promise.all(Array.from({ length: 3 }, async () => { while (next < reqs.length) { const i = next++; out[i] = await one(reqs[i]); await new Promise((z) => setTimeout(z, 250)); } }));
  process.stdout.write(JSON.stringify(out));
});
