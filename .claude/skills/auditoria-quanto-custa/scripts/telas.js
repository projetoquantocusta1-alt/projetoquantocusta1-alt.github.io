// Serve os sites locais como no ar (/repo/ → docs) e abre cada página no computador e no celular.
const http = require("http"), fs = require("fs"), path = require("path"), { chromium } = require("playwright");
const [, , RAIZ, SAIDA, UFS, SO] = process.argv;
const HUB = "projetoquantocusta1-alt.github.io";
const TIPO = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg" };
const raizDe = (s) => [path.join(RAIZ, s, "docs"), path.join(RAIZ, "projetoquantocusta1-alt", s, "docs")].find((p) => fs.existsSync(p));
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]), [, a, ...resto] = u.split("/");
  const d = a && /^(quanto-custa|isencao)/.test(a) ? raizDe(a) : null;
  let f = d ? path.join(d, resto.join("/")) : path.join(RAIZ, HUB, u);
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!f.startsWith(RAIZ) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": TIPO[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
});
const PAGS = ["", "esferas/", "cidades/", "cidades/ce/", "cidades/ce/fortaleza/", "deputados-federais/", "senadores/", "indice/", "indice/?aba=cidades", "sobre/", "metodologia/", "o-que-dava-pra-fazer/", "privacidade/", "quanto-custa-deputados/", "quanto-custa-senadores/", "quanto-custa-deputados-estaduais/",
  "quanto-custa-municipios/", "quanto-custa-municipios/?uf=ce", "quanto-custa-municipios/?uf=todos", "quanto-custa-municipios/fornecedores.html", "quanto-custa-devedores/", "quanto-custa-divida/", "isencao-fiscal/", "quanto-custa-emendas/", "quanto-custa-emendas/#cidade-2312908",
  ...UFS.split(",").filter(Boolean).map((u) => `quanto-custa-municipios/?uf=${u}`)];
const J = (...p) => JSON.parse(fs.readFileSync(path.join(...p), "utf8"));
// valores que a tela tem de mostrar: texto exato que sai do arquivo de dados
function esperado(u) {
  const m = u.match(/^quanto-custa-municipios\/\?uf=([a-z]{2})$/);
  if (m) { const M = J(raizDe(`quanto-custa-municipios-${m[1]}`), "dados/meta.json"), a = Math.max(...M.anos), f = (M.faltas?.[a] || []).length, R = J(raizDe(`quanto-custa-municipios-${m[1]}`), "dados/resumo.json");
    const ial = R.campos.indexOf("alerta"), n = R.municipios.filter((x) => x.anos[a]).length;
    return [["cidades com dado", new RegExp(`\\b\\d+ de ${M.total_municipios} municípios em ${a}`)], ["faltas", new RegExp(`Sem relatório no Tesouro\\s*${f}\\b`)]]; }
  if (u === "indice/?aba=cidades") { const t = J(RAIZ, HUB, "dados/indice.json").resumo_municipios.todos; return [["nº de cidades", new RegExp(`cidades\\s*${t.n.toLocaleString("pt-BR").replace(".", "\\.")}`)], ["nota média", new RegExp(`nota média\\s*${t.media}`)]]; }
  if (u === "") { const p = J(RAIZ, HUB, "dados/totais_hub.json").pendencias; return [["quem não prestou contas", new RegExp(`Todos \\(${p.total.toLocaleString("pt-BR").replace(".", "\\.")}\\)`)]]; }
  return [];
}
(async () => {
  await new Promise((k) => srv.listen(0, k)); const base = `http://localhost:${srv.address().port}/`;
  const b = await chromium.launch(), out = [], fila = [];
  for (const u of PAGS.filter((x) => !SO || SO.split(",").includes(x))) for (const t of [["computador", 1280, 900], ["celular", 390, 844]]) if (t[0] === "computador" || !/uf=/.test(u) || /uf=(ba|sp|todos)/.test(u)) fila.push([u, t]);
  const umaVez = async () => {
    for (let x; (x = fila.shift());) {
      const [u, [tela, w, h]] = x, erros = [], faltando = [];
      const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: tela === "celular", hasTouch: tela === "celular" }), p = await c.newPage();
      // endereço completo do próprio site também sai da cópia local; serviços de terceiros ficam de fora
      await p.route("**/*", async (r) => { const x = r.request().url(), m = x.match(/^https:\/\/quantocustaum\.com\/(.*)$/);
        if (m) { const y = await fetch(base + m[1]); return r.fulfill({ status: y.status, contentType: y.headers.get("content-type") || undefined, headers: { "access-control-allow-origin": "*" }, body: Buffer.from(await y.arrayBuffer()) }); }
        return x.startsWith(base) || /^(data|blob):/.test(x) ? r.continue() : r.abort(); });
      p.on("pageerror", (e) => erros.push(e.message.slice(0, 160)));
      p.on("response", (r) => r.status() === 404 && (r.url().startsWith(base) || r.url().startsWith("https://quantocustaum.com/")) && faltando.push(r.url().replace(base, "/")));
      let q = { quebrado: [], tamanho: 0, sobra: 0 }, valor = [], exp = [];
      try {
        await p.goto(base + u, { waitUntil: "load", timeout: 40000 });
        await p.waitForLoadState("networkidle", { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(700);
        q = await p.evaluate(() => {
          const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), ruim = [];
          for (let n; (n = tw.nextNode());) { const e = n.parentElement; if (!e || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(e.tagName)) continue;
            const t = n.textContent.trim(); if (/\bNaN\b|\bundefined\b|^null$|\[object Object\]|\bInfinity\b|\$\{/.test(t)) ruim.push(t.slice(0, 80)); }
          return { quebrado: ruim, tamanho: document.body.innerText.length, sobra: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        });
        exp = esperado(u); const txt = (await p.evaluate(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), t = []; for (let n; (n = w.nextNode());) t.push(n.textContent); return t.join(" "); })).replace(/[\s ]+/g, " ");
        valor = exp.filter(([, re]) => !re.test(txt)).map(([k, re]) => `${k}: esperado ${re.source}`);
        // fecha as boas-vindas e o tutorial para a foto mostrar a página
        for (let k = 0; k < 3; k++) for (const t of ["Pular tutorial", "Começar"]) { const z = p.getByRole("button", { name: t }).first(); if (await z.isVisible().catch(() => false)) { await z.click().catch(() => {}); await p.waitForTimeout(250); } }
        await p.screenshot({ path: path.join(SAIDA, `${tela}-${u.replace(/[^a-z0-9]+/gi, "_") || "inicio"}.png`) });
      } catch (e) { erros.push("não abriu: " + e.message.split("\n")[0]); }
      out.push({ url: "/" + u, tela, erros, faltando, valor, conferiu: exp.length, ...q }); await c.close();
    }
  };
  await Promise.all([umaVez(), umaVez(), umaVez()]); await b.close(); srv.close(); process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
