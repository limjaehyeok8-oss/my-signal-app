// 부모 프로세스가 stdin 으로 [{url}] 를 주면 병렬로 받아 [{code,text}] 를 stdout 으로 돌려줌 (Apps Script 의 동기식 fetchAll 흉내용)
const chunks = []; process.stdin.on("data", (d) => chunks.push(d));
process.stdin.on("end", async () => {
  const reqs = JSON.parse(Buffer.concat(chunks).toString() || "[]"), out = new Array(reqs.length);
  let next = 0;
  const one = async (r) => {
    for (let a = 0; a < 3; a++) {
      try {
        const res = await fetch(r.url, { headers: { "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept": "application/json" } });
        const text = await res.text();
        if (res.status === 429 && a < 2) { await new Promise((z) => setTimeout(z, 1500 * (a + 1))); continue; }
        return { code: res.status, text };
      } catch (e) { if (a === 2) return { code: 0, text: "" }; await new Promise((z) => setTimeout(z, 800)); }
    }
  };
  await Promise.all(Array.from({ length: 8 }, async () => { while (next < reqs.length) { const i = next++; out[i] = await one(reqs[i]); } }));
  process.stdout.write(JSON.stringify(out));
});
