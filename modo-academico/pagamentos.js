/* Quem paga as empresas · cota parlamentar (nota a nota) · Modo Acadêmico.
   Usa dados/pagamentos_2026.js (PAGAMENTOS_2026). Escuta os eventos de fornecedores.js:
   "forn:ficha" (ficha de uma empresa) e "forn:lista" (lista atual, com os filtros). */
(function () {
  "use strict";

  const PG = window.PAGAMENTOS_2026;
  const nf0 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
  const nf2 = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const num = (v) => (v == null || isNaN(v) ? "—" : nf0.format(v));
  const pct = (v) => (v == null || isNaN(v) ? "—" : new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 }).format(v * 100) + "%");
  const brl = (v) => {
    if (v == null || isNaN(v)) return "—";
    const a = Math.abs(v);
    if (a >= 1e9) return "R$ " + new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 }).format(v / 1e9) + " bi";
    if (a >= 1e6) return "R$ " + new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 }).format(v / 1e6) + " mi";
    return "R$ " + nf0.format(v);
  };
  const brlExato = (v) => "R$ " + nf2.format(v || 0);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

  // Notas: n = [mês·dia, centavos, fornecedor, categoria, nº documento, referência, situação]
  const dataBR = (mmdd, ano) => `${String(mmdd % 100).padStart(2, "0")}/${String(Math.floor(mmdd / 100)).padStart(2, "0")}/${ano}`;
  const valorReais = (n) => n[3] / 100;
  const mes = (n) => Math.floor(n[2] / 100) - 1;

  // Link oficial, com a mesma regra do site de deputados (documento da Câmara ou NF-e)
  function linkOficial(ref, ano) {
    if (!ref) return null;
    let m = /^p(\d+)\/(\d+)$/.exec(ref);
    if (m) return `https://www.camara.leg.br/cota-parlamentar/documentos/publ/${m[1]}/${ano}/${m[2]}.pdf`;
    m = /^e(\d+)$/.exec(ref);
    if (m) return `https://www.camara.leg.br/cota-parlamentar/nota-fiscal-eletronica?ideDocumentoFiscal=${m[1]}`;
    return /^https?:/.test(ref) ? ref : null;
  }

  let IDX = null;
  function indice() {
    if (IDX) return IDX;
    IDX = { forn: new Map(), porForn: new Map() };
    PG.fornecedores.forEach(([c], i) => IDX.forn.set(c, i));
    PG.notas.forEach((n) => {
      const arr = IDX.porForn.get(n[0]);
      if (arr) arr.push(n); else IDX.porForn.set(n[0], [n]);
    });
    return IDX;
  }
  const depInfo = (id) => PG.deputados[String(id)] || ["Deputado " + id, "", ""];

  function agregarPorDeputado(notas) {
    const mapa = new Map();
    notas.forEach((n) => {
      let d = mapa.get(n[1]);
      if (!d) { d = { id: n[1], total: 0, notas: 0, primeira: n[2], ultima: n[2], empresas: new Map(), cats: new Map() }; mapa.set(n[1], d); }
      d.total += valorReais(n); d.notas++;
      d.primeira = Math.min(d.primeira, n[2]); d.ultima = Math.max(d.ultima, n[2]);
      d.empresas.set(n[0], (d.empresas.get(n[0]) || 0) + valorReais(n));
      d.cats.set(n[4], (d.cats.get(n[4]) || 0) + valorReais(n));
    });
    return [...mapa.values()].sort((a, b) => b.total - a.total);
  }

  function barrasMes(valores, rotuloValor) {
    const W = 760, H = 180, M = { l: 56, r: 12, t: 12, b: 28 };
    const max = Math.max(1, ...valores);
    const bw = (W - M.l - M.r) / 12;
    let g = "";
    [0, 0.5, 1].forEach((t) => {
      const y = H - M.b - t * (H - M.b - M.t);
      g += `<line class="eixo" x1="${M.l}" x2="${W - M.r}" y1="${y}" y2="${y}"/><text x="${M.l - 6}" y="${y + 4}" text-anchor="end">${brl(t * max)}</text>`;
    });
    valores.forEach((v, i) => {
      const h = (v / max) * (H - M.b - M.t);
      const x = M.l + i * bw + 6;
      g += `<rect class="barra" x="${x}" y="${H - M.b - h}" width="${bw - 12}" height="${h}"><title>${MESES[i]}: ${rotuloValor(v)}</title></rect>`;
      g += `<text x="${x + (bw - 12) / 2}" y="${H - 10}" text-anchor="middle">${MESES[i]}</text>`;
    });
    return `<div class="grafico"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Pagamentos por mês">${g}</svg></div>`;
  }

  /* ---------- ficha de uma empresa ---------- */
  let notasFichaAtuais = [], mostrarFicha = 100, empresaAtual = null;

  function secaoFicha(emp) {
    empresaAtual = emp;
    const fi = indice().forn.get(emp.c);
    notasFichaAtuais = fi === undefined ? [] : (indice().porForn.get(fi) || []);
    mostrarFicha = 100;
    const cont = document.getElementById("pag-ficha");
    if (!cont) return;
    renderFicha(cont);
  }

  function renderFicha(cont) {
    const notas = notasFichaAtuais;
    const total = notas.reduce((s, n) => s + valorReais(n), 0);
    if (!notas.length) {
      cont.innerHTML = `<h3 class="sub-h">Quem pagou esta empresa (cota parlamentar, 2026)</h3><p class="vazio">Nenhuma nota desta empresa na cota parlamentar de 2026.</p>`;
      return;
    }
    const deps = agregarPorDeputado(notas);
    const porMes = Array(12).fill(0);
    notas.forEach((n) => { porMes[mes(n)] += valorReais(n); });
    const cats = new Map();
    notas.forEach((n) => cats.set(n[4], (cats.get(n[4]) || 0) + valorReais(n)));
    const categorias = [...cats.entries()].sort((a, b) => b[1] - a[1]);
    const datas = notas.map((n) => n[2]);
    const primeira = Math.min(...datas), ultima = Math.max(...datas);

    const linhasDep = deps.map((d) => {
      const [nome, partido, uf] = depInfo(d.id);
      return `<tr><td class="texto-longo">${esc(nome)}</td><td>${esc(partido)}</td><td>${esc(uf)}</td>
        <td>${brl(d.total)}</td><td>${pct(d.total / total)}</td><td>${num(d.notas)}</td>
        <td>${brl(d.total / d.notas)}</td><td>${dataBR(d.primeira, 2026)}</td><td>${dataBR(d.ultima, 2026)}</td></tr>`;
    }).join("");

    const linhasCat = categorias.map(([c, v]) => `<tr><td class="texto-longo">${esc(c)}</td><td>${brl(v)}</td><td>${pct(v / total)}</td></tr>`).join("");

    cont.innerHTML = `
      <h3 class="sub-h">Quem pagou esta empresa (cota parlamentar, 2026)</h3>
      <p class="legenda">Notas registradas na cota parlamentar em que esta empresa aparece como fornecedora. Cada linha é um pagamento de um deputado; os dados são do site de deputados, nota a nota.</p>
      <div class="cards">
        <div class="card"><div class="rotulo">Pago pela cota (2026)</div><div class="valor">${brl(total)}</div><div class="detalhe">${brlExato(total)}</div></div>
        <div class="card"><div class="rotulo">Notas</div><div class="valor">${num(notas.length)}</div><div class="detalhe">${dataBR(primeira, 2026)} a ${dataBR(ultima, 2026)}</div></div>
        <div class="card"><div class="rotulo">Deputados</div><div class="valor">${num(deps.length)}</div><div class="detalhe">de ${num(PG.deputados ? Object.keys(PG.deputados).length : 0)} na base</div></div>
        <div class="card"><div class="rotulo">Valor médio por nota</div><div class="valor">${brl(total / notas.length)}</div><div class="detalhe">média simples</div></div>
      </div>

      <h3 class="sub-h">Valor por deputado</h3>
      <div class="tabela-rolagem"><table>
        <thead><tr><th>Deputado(a)</th><th>Partido</th><th>UF</th><th>Total pago</th><th>Parte desta empresa</th><th>Notas</th><th>Média por nota</th><th>Primeira nota</th><th>Última nota</th></tr></thead>
        <tbody>${linhasDep}</tbody></table></div>
      <p class="legenda">"Parte desta empresa" é a fatia que esta empresa representa no total pago por esse deputado à cota (em todas as empresas e categorias).</p>

      <h3 class="sub-h">Quando pagou (mês a mês)</h3>
      ${barrasMes(porMes, brl)}

      <h3 class="sub-h">Categorias de despesa</h3>
      <div class="tabela-rolagem"><table><thead><tr><th>Categoria</th><th>Total</th><th>Parte</th></tr></thead><tbody>${linhasCat}</tbody></table></div>

      <h3 class="sub-h">Notas, da mais recente para a mais antiga</h3>
      <div class="tabela-rolagem"><table id="pag-notas"><thead><tr><th>Data</th><th>Valor</th><th>Deputado(a)</th><th>Partido/UF</th><th>Categoria</th><th>Nº do documento</th><th>Nota oficial</th></tr></thead><tbody></tbody></table></div>
      <div class="acoes"><button id="pag-mais" type="button">Mostrar mais</button></div>
      <p class="legenda">Ao lado de cada nota está o link para o documento na Câmara (PDF ou nota fiscal eletrônica), quando a Câmara publica. A página mostra o que foi registrado, não o motivo de cada despesa.</p>
      <p class="legenda">Cota parlamentar paga despesas do exercício do mandato, conforme as regras da Câmara. Receber pagamentos de uma empresa não indica irregularidade por si só.</p>`;
    desenharNotasFicha();
    document.getElementById("pag-mais").addEventListener("click", () => { mostrarFicha += 100; desenharNotasFicha(); });
  }

  function desenharNotasFicha() {
    const ord = notasFichaAtuais.slice().sort((a, b) => b[2] - a[2]);
    const vis = ord.slice(0, mostrarFicha);
    const corpo = vis.map((n) => {
      const [nome, partido, uf] = depInfo(n[1]);
      // Nota no formato do arquivo: [fornecedor, deputado, mmdd, centavos, categoria, nº documento, referência]
      const link = linkOficial(n[6], 2026);
      return `<tr><td>${dataBR(n[2], 2026)}</td><td>${brlExato(valorReais(n))}</td><td class="texto-longo">${esc(nome)}</td><td>${esc(partido)}/${esc(uf)}</td>
        <td class="texto-longo">${esc(PG.categorias[n[4]])}</td><td>${esc(n[5] != null ? n[5] : "")}</td><td>${link ? `<a href="${esc(link)}" target="_blank" rel="noopener">ver nota ↗</a>` : "—"}</td></tr>`;
    }).join("");
    document.querySelector("#pag-notas tbody").innerHTML = corpo;
    document.getElementById("pag-mais").hidden = ord.length <= mostrarFicha;
  }

  /* ---------- quem paga a lista atual ---------- */
  let listaAtual = [], mostrarQuem = 200, ordemQuem = "total";

  function renderQuem() {
    const sec = document.getElementById("quem-paga");
    if (!sec || !PG) return;
    const I = indice();
    const fis = new Set(listaAtual.map((r) => I.forn.get(r.c)).filter((x) => x !== undefined));
    const notas = [];
    PG.notas.forEach((n) => { if (fis.has(n[0])) notas.push(n); });
    const total = notas.reduce((s, n) => s + valorReais(n), 0);
    const porMes = Array(12).fill(0);
    notas.forEach((n) => { porMes[mes(n)] += valorReais(n); });
    const deps = agregarPorDeputado(notas);
    const busca = (document.getElementById("quem-busca").value || "").trim().toLowerCase();
    const nomesEmp = new Map(PG.fornecedores.map(([c, nome], i) => [i, nome]));

    document.getElementById("quem-resumo").innerHTML = `<strong>${num(deps.length)}</strong> deputado(s) pagaram <strong>${num(notas.length)}</strong> nota(s) a <strong>${num(fis.size)}</strong> empresa(s) da lista atual, somando <strong>${brl(total)}</strong> (2026).`;
    document.getElementById("quem-mes").innerHTML = notas.length ? barrasMes(porMes, brl) : "<p class='vazio'>Nenhuma nota destas empresas em 2026.</p>";

    let lista = deps.filter((d) => {
      if (!busca) return true;
      const [nome, partido, uf] = depInfo(d.id);
      return `${nome} ${partido} ${uf}`.toLowerCase().includes(busca);
    });
    if (ordemQuem === "notas") lista = lista.slice().sort((a, b) => b.notas - a.notas);
    if (ordemQuem === "nome") lista = lista.slice().sort((a, b) => depInfo(a.id)[0].localeCompare(depInfo(b.id)[0], "pt-BR"));
    const vis = lista.slice(0, mostrarQuem);
    const corpo = vis.map((d) => {
      const [nome, partido, uf] = depInfo(d.id);
      const top = [...d.empresas.entries()].sort((a, b) => b[1] - a[1])[0];
      const topNome = top ? (nomesEmp.get(top[0]) || "") : "";
      return `<tr><td class="texto-longo">${esc(nome)}</td><td>${esc(partido)}</td><td>${esc(uf)}</td>
        <td>${brl(d.total)}</td><td>${pct(d.total / total)}</td><td>${num(d.notas)}</td><td>${num(d.empresas.size)}</td>
        <td>${brl(d.total / d.notas)}</td><td class="texto-longo">${top ? `${esc(topNome)} <span class="legenda">(${pct(top[1] / d.total)} do valor deste deputado)</span>` : "—"}</td>
        <td>${dataBR(d.primeira, 2026)} a ${dataBR(d.ultima, 2026)}</td></tr>`;
    }).join("");
    document.querySelector("#quem-tab tbody").innerHTML = corpo || "<tr><td colspan='10' class='vazio'>Nenhum deputado com este filtro.</td></tr>";
    document.getElementById("quem-contagem").textContent = `Mostrando ${num(vis.length)} de ${num(lista.length)} deputado(s).`;
    document.getElementById("quem-mais").hidden = lista.length <= mostrarQuem;
  }

  function csvQuem() {
    const linhas = [...document.querySelectorAll("#quem-tab tbody tr")].map((tr) => [...tr.children].map((td) => td.textContent.trim()));
    const cab = ["Deputado(a)", "Partido", "UF", "Total pago", "Parte", "Notas", "Empresas", "Média por nota", "Empresa mais paga", "Período"];
    const esc2 = (v) => { const s = String(v == null ? "" : v); return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
    const texto = [cab, ...linhas].map((l) => l.map(esc2).join(";")).join("\n");
    const blob = new Blob(["﻿" + texto], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "quem-paga-2026.csv"; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function ligar() {
    if (!PG) {
      const sec = document.getElementById("quem-paga");
      if (sec) sec.innerHTML = "<h2>Quem paga estas empresas</h2><p class='vazio'>Falta dados/pagamentos_2026.js. Rode python3 atualizar.py --deputados CAMINHO.</p>";
      return;
    }
    document.addEventListener("forn:ficha", (e) => secaoFicha(e.detail.empresa));
    document.addEventListener("forn:lista", (e) => { listaAtual = e.detail.lista; renderQuem(); });
    document.getElementById("quem-busca").addEventListener("input", () => { mostrarQuem = 200; renderQuem(); });
    document.getElementById("quem-ordem").addEventListener("change", (e) => { ordemQuem = e.target.value; renderQuem(); });
    document.getElementById("quem-mais").addEventListener("click", () => { mostrarQuem += 200; renderQuem(); });
    document.getElementById("quem-csv").addEventListener("click", csvQuem);
  }

  ligar();
})();
