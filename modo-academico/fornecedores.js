/* Fornecedores · Modo Acadêmico. Dados em dados/fornecedores.js (FORNECEDORES) e dados/dados.js (DADOS). */
(function () {
  "use strict";

  const FX = window.FORNECEDORES, D = window.DADOS;
  if (!FX || !D) {
    document.querySelector("main").insertAdjacentHTML("afterbegin", "<p class='vazio'>Falta dados/fornecedores.js ou dados/dados.js. Rode python3 atualizar.py.</p>");
    return;
  }

  /* ---------- formatação ---------- */
  const nf = (d) => new Intl.NumberFormat("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
  const nf0 = nf(0), nf1 = nf(1), nf2 = nf(2);
  const num = (v, d = 0) => (v == null || isNaN(v) ? "—" : (d === 0 ? nf0 : d === 1 ? nf1 : nf2).format(v));
  const pct = (v, d = 1) => (v == null || isNaN(v) ? "—" : (d === 1 ? nf1 : nf2).format(v * 100) + "%");
  const brl = (v) => {
    if (v == null || isNaN(v)) return "—";
    const a = Math.abs(v);
    if (a >= 1e9) return "R$ " + nf2.format(v / 1e9) + " bi";
    if (a >= 1e6) return "R$ " + nf2.format(v / 1e6) + " mi";
    return "R$ " + nf0.format(v);
  };
  const brlExato = (v) => "R$ " + nf2.format(v || 0);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const cnpjFmt = (c) => c.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, "$1.$2.$3/$4-$5");
  const semAcento = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  /* ---------- base ---------- */
  // Índice: CNPJ → [nome, dep, sen, mun, cidades (5 maiores: código, nome, valor), nº de cidades]
  const ROWS = Object.entries(FX.empresas).map(([c, v]) => {
    const [nome, dep, sen, mun, cids, ncid] = v;
    const d = dep || 0, s = sen || 0, m = mun || 0, tot = d + s + m;
    // "total" é a chave do seletor de esfera; "tot" é o mesmo valor, usado nas fatias
    return { c, nome, dep: d, sen: s, mun: m, tot, total: tot, cids: cids || [], ncid: ncid || 0, raiz: c.slice(0, 8), nSemAcento: semAcento(nome) };
  });

  // Destaque do Modo Acadêmico (mesmo critério de destaques.py): raiz do CNPJ
  const MULTI_LISTA = (D.destaques.multi_esfera || []).map((z) => z[0]);
  const MULTI_POS = new Map(MULTI_LISTA.map((raiz, i) => [raiz, i + 1]));
  ROWS.forEach((r) => {
    r.esferas = (r.dep > 0) + (r.sen > 0) + (r.mun > 0);
    r.multi = MULTI_POS.has(r.raiz);
    r.maiorEsfera = r.tot ? (r.dep >= r.sen && r.dep >= r.mun ? "dep" : r.sen >= r.mun ? "sen" : "mun") : null;
  });

  // Grupos de filiais: mesma raiz de CNPJ
  const POR_RAIZ = new Map();
  ROWS.forEach((r) => {
    if (!POR_RAIZ.has(r.raiz)) POR_RAIZ.set(r.raiz, []);
    POR_RAIZ.get(r.raiz).push(r);
  });
  ROWS.forEach((r) => { r.filiais = POR_RAIZ.get(r.raiz).length; });

  const TOTAIS = { total: 0, dep: 0, sen: 0, mun: 0 };
  ROWS.forEach((r) => { TOTAIS.total += r.tot; TOTAIS.dep += r.dep; TOTAIS.sen += r.sen; TOTAIS.mun += r.mun; });

  // Ranking global por esfera (posição e percentil na ficha)
  const RANK = {};
  ["total", "dep", "sen", "mun"].forEach((k) => {
    const ord = ROWS.filter((r) => r[k] > 0).sort((a, b) => b[k] - a[k]);
    RANK[k] = new Map(ord.map((r, i) => [r.c, i + 1]));
    RANK[k + "_n"] = ord.length;
  });

  /* ---------- estado ---------- */
  const F = { esfera: "total", min: 0, multi: "nao", busca: "", ordem: "valor" };
  const S = { mostrar: 100, lista: [] };

  function lerFiltros() {
    F.esfera = document.getElementById("f-esfera").value;
    F.min = Number(document.getElementById("f-min").value);
    F.multi = document.getElementById("f-multi").value;
    F.busca = document.getElementById("f-busca").value.trim();
    F.ordem = document.getElementById("f-ordem").value;
  }

  function filtrado() {
    const q = semAcento(F.busca);
    const digitos = F.busca.replace(/\D/g, "");
    return ROWS.filter((r) => {
      const v = r[F.esfera];
      if (!(v > 0) || v < F.min) return false;
      if (F.multi === "sim" && !r.multi) return false;
      if (q && !(r.nSemAcento.includes(q) || (digitos.length >= 3 && r.c.startsWith(digitos)) || (digitos.length >= 8 && r.c.includes(digitos)))) return false;
      return true;
    });
  }

  /* ---------- estatística ---------- */
  function gini(valores) {
    const x = valores.slice().sort((a, b) => a - b);
    const n = x.length, soma = x.reduce((s, v) => s + v, 0);
    if (!n || !soma) return null;
    let acc = 0;
    for (let i = 0; i < n; i++) acc += (i + 1) * x[i];
    return (2 * acc) / (n * soma) - (n + 1) / n;
  }

  function indicadores(rows) {
    const k = F.esfera;
    const vals = rows.map((r) => r[k]).sort((a, b) => b - a);
    const soma = vals.reduce((s, v) => s + v, 0);
    const topo = (n) => (soma ? vals.slice(0, n).reduce((s, v) => s + v, 0) / soma : null);
    const hhi = soma ? vals.reduce((s, v) => s + Math.pow((v / soma) * 100, 2), 0) : null;
    return {
      n: rows.length, soma, media: rows.length ? soma / rows.length : null,
      mediana: vals.length ? vals[Math.floor(vals.length / 2)] : null,
      gini: gini(vals), top10: topo(10), top100: topo(100), top1000: topo(1000), hhi,
      vals,
    };
  }

  const NOME_ESF = { total: "todas as esferas", dep: "Câmara dos Deputados", sen: "Senado Federal", mun: "prefeituras" };
  const NOME_CURTO = { dep: "Câmara", sen: "Senado", mun: "Prefeituras" };

  function cards(ind) {
    const lista = [
      ["Empresas no filtro", num(ind.n), `pagas por ${NOME_ESF[F.esfera]}`],
      ["Total pago no filtro", brl(ind.soma), `${pct(ind.soma / (TOTAIS[F.esfera] || 1))} de tudo que ${NOME_ESF[F.esfera]} pagou a fornecedores`],
      ["Mediana por empresa", brl(ind.mediana), "metade recebe mais, metade recebe menos"],
      ["Fatia das 10 maiores", pct(ind.top10), "do total do filtro"],
      ["Destaque (mais de uma esfera)", num(ROWS.filter((r) => r.multi).length), "empresas no destaque do Modo Acadêmico"],
    ];
    document.getElementById("cards").innerHTML = lista.map(([a, b, c]) =>
      `<div class="card"><div class="rotulo">${a}</div><div class="valor">${b}</div><div class="detalhe">${c}</div></div>`).join("");
  }

  function tabelaConcentracao(ind) {
    const linhas = [
      ["Índice de Gini", ind.gini == null ? "—" : nf2.format(ind.gini), ind.gini == null ? "" : ind.gini < 0.5 ? "distribuição mais equilibrada" : ind.gini < 0.8 ? "desigual" : "muito concentrada"],
      ["Participação das 10 maiores", pct(ind.top10), "fatia do total do filtro"],
      ["Participação das 100 maiores", pct(ind.top100), "fatia do total do filtro"],
      ["Participação das 1.000 maiores", pct(ind.top1000), "fatia do total do filtro"],
      ["HHI (0 a 10.000)", ind.hhi == null ? "—" : nf0.format(ind.hhi), ind.hhi == null ? "" : ind.hhi < 1500 ? "concentração baixa (escala)" : ind.hhi < 2500 ? "moderada (escala)" : "alta (escala)"],
      ["Média por empresa", brl(ind.media), `mediana ${brl(ind.mediana)}`],
      ["Empresas que somam 50% do total", num(empresasAte(ind, 0.5)), `de ${num(ind.n)} no filtro`],
      ["Empresas que somam 80% do total", num(empresasAte(ind, 0.8)), `de ${num(ind.n)} no filtro`],
    ];
    document.getElementById("tab-conc").innerHTML = `<thead><tr><th>Indicador</th><th>Valor</th><th>Leitura</th></tr></thead><tbody>${
      linhas.map(([a, b, c]) => `<tr><td class="texto-longo">${a}</td><td>${b}</td><td class="texto-longo">${c}</td></tr>`).join("")}</tbody>`;
  }

  function empresasAte(ind, alvo) {
    if (!ind.soma) return null;
    let s = 0;
    for (let i = 0; i < ind.vals.length; i++) {
      s += ind.vals[i];
      if (s / ind.soma >= alvo) return i + 1;
    }
    return ind.vals.length;
  }

  function pareto(ind) {
    const N = Math.min(500, ind.vals.length);
    if (!N) { document.getElementById("grafico-pareto").innerHTML = "<p class='vazio'>Sem empresas no filtro.</p>"; return; }
    const W = 760, H = 300, M = { l: 60, r: 16, t: 16, b: 36 };
    const acumulado = [];
    let s = 0;
    for (let i = 0; i < N; i++) { s += ind.vals[i]; acumulado.push(ind.soma ? s / ind.soma : 0); }
    const sx = (i) => M.l + (i / (N - 1 || 1)) * (W - M.l - M.r);
    const sy = (v) => H - M.b - v * (H - M.b - M.t);
    let g = "";
    [0, 0.25, 0.5, 0.75, 1].forEach((t) => {
      g += `<line class="eixo" x1="${M.l}" x2="${W - M.r}" y1="${sy(t)}" y2="${sy(t)}"/><text x="${M.l - 8}" y="${sy(t) + 4}" text-anchor="end">${pct(t, 0)}</text>`;
    });
    [1, 10, 50, 100, 250, 500].filter((t) => t <= N).forEach((t) => {
      g += `<text x="${sx(t - 1)}" y="${H - 12}" text-anchor="middle">${t}ª</text>`;
    });
    g += `<polyline class="linha" points="${acumulado.map((v, i) => `${sx(i)},${sy(v)}`).join(" ")}"/>`;
    g += `<text x="${(M.l + W - M.r) / 2}" y="${H}" text-anchor="middle">posição da empresa no ranking do filtro</text>`;
    document.getElementById("grafico-pareto").innerHTML = `<div class="grafico"><svg viewBox="0 0 ${W} ${H + 6}" role="img" aria-label="Curva de Pareto dos fornecedores">${g}</svg></div>`;
  }

  function faixas(ind) {
    const bins = new Map();
    ind.vals.forEach((v) => {
      const e = Math.floor(Math.log10(v));
      const b = bins.get(e) || { n: 0, soma: 0 };
      b.n++; b.soma += v; bins.set(e, b);
    });
    const linhas = [...bins.keys()].sort((a, b) => a - b).map((e) => {
      const b = bins.get(e);
      const rotulo = `R$ ${nf0.format(Math.pow(10, e))} a R$ ${nf0.format(Math.pow(10, e + 1) - 1)}`;
      return `<tr><td class="texto-longo">${rotulo}</td><td>${num(b.n)}</td><td>${pct(b.n / (ind.n || 1))}</td><td>${brl(b.soma)}</td><td>${pct(b.soma / (ind.soma || 1))}</td></tr>`;
    }).join("");
    document.getElementById("tab-faixas").innerHTML = `<thead><tr><th>Faixa de valor</th><th>Empresas</th><th>% das empresas</th><th>Total da faixa</th><th>% do total</th></tr></thead><tbody>${linhas || "<tr><td colspan='5' class='vazio'>Sem dados.</td></tr>"}</tbody>`;
  }

  /* ---------- tabela ---------- */
  function ordenar(rows) {
    const k = F.ordem;
    if (k === "nome") return rows.slice().sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
    if (k === "cid") return rows.slice().sort((a, b) => b.ncid - a.ncid || b[F.esfera] - a[F.esfera]);
    const campo = k === "valor" ? F.esfera : k;
    return rows.slice().sort((a, b) => b[campo] - a[campo]);
  }

  function tabela() {
    const rows = ordenar(S.lista);
    const vis = rows.slice(0, S.mostrar);
    document.getElementById("contagem").textContent = `Mostrando ${num(vis.length)} de ${num(rows.length)} empresas. Clique numa linha para abrir a ficha.`;
    const corpo = vis.map((r, i) => {
      const share = (v) => (r.tot ? pct(v / r.tot, 0) : "—");
      return `<tr class="clicavel" data-c="${r.c}">
        <td>${RANK[F.esfera].get(r.c) || i + 1}</td>
        <td class="texto-longo">${esc(r.nome)}${r.multi ? ' <span class="tag regular">mais de uma esfera</span>' : ""}${r.filiais > 1 ? ` <span class="legenda">· ${r.filiais} filiais</span>` : ""}</td>
        <td>${cnpjFmt(r.c)}</td>
        <td>${brl(r[F.esfera])}</td>
        <td>${brl(r.dep)}</td><td>${brl(r.sen)}</td><td>${brl(r.mun)}</td>
        <td>${num(r.ncid)}</td>
        <td>${r.maiorEsfera ? NOME_CURTO[r.maiorEsfera] : "—"}</td>
        <td>${share(r.dep)} / ${share(r.sen)} / ${share(r.mun)}</td>
      </tr>`;
    }).join("");
    document.getElementById("tab-emp").innerHTML = `<thead><tr>
      <th class="nao-ordena">Posição</th><th class="nao-ordena">Empresa</th><th class="nao-ordena">CNPJ</th>
      <th class="nao-ordena">Valor na esfera</th><th class="nao-ordena">Câmara</th><th class="nao-ordena">Senado</th><th class="nao-ordena">Prefeituras</th>
      <th class="nao-ordena">Cidades</th><th class="nao-ordena">Maior esfera</th><th class="nao-ordena">Parte Câmara / Senado / Prefeituras</th></tr></thead>
      <tbody>${corpo || "<tr><td colspan='10' class='vazio'>Nenhuma empresa com este filtro.</td></tr>"}</tbody>`;
    document.getElementById("mais").hidden = rows.length <= S.mostrar;
  }

  /* ---------- ficha ---------- */
  function ficha(c) {
    const r = ROWS.find((x) => x.c === c);
    if (!r) return;
    const box = document.getElementById("ficha");
    const pos = (k) => (r[k] > 0 ? `${num(RANK[k].get(r.c))}ª de ${num(RANK[k + "_n"])}` : "não recebeu");
    const perc = (k) => (r[k] > 0 ? pct(1 - (RANK[k].get(r.c) - 1) / RANK[k + "_n"], 1) : "—");
    const parteEsfera = (k) => (r[k] > 0 && TOTAIS[k] ? pct(r[k] / TOTAIS[k], 3) : "—");

    const barra = (v, cls, rot) => {
      const p = r.tot ? v / r.tot : 0;
      return `<div class="linha-barra"><span>${rot}</span><div class="trilho"><div class="preench ${cls}" style="width:${(p * 100).toFixed(2)}%"></div></div><span>${brl(v)} · ${pct(p)}</span></div>`;
    };

    // Cidades: participação na própria empresa e acumulado
    let acum = 0;
    const cids = r.cids.map(([sim, nomeCid, v]) => {
      acum += v;
      const link = `index.html?busca=${encodeURIComponent(nomeCid)}#transparencia`;
      return `<tr><td class="texto-longo"><a href="${link}" title="Ver a transparência das cidades com este nome">${esc(nomeCid)}</a></td>
        <td>${brl(v)}</td><td>${pct(v / (r.mun || 1))}</td><td>${pct(acum / (r.mun || 1))}</td>
        <td>${pct(v / (TOTAIS.mun || 1), 3)}</td></tr>`;
    }).join("");
    const resto = r.ncid - r.cids.length;
    const valorResto = r.mun - acum;

    // Filiais / grupo (mesma raiz)
    const grupo = (POR_RAIZ.get(r.raiz) || []).slice().sort((a, b) => b.tot - a.tot);
    const filiais = grupo.map((f) => `<tr class="clicavel" data-c="${f.c}"><td class="texto-longo">${esc(f.nome)}</td><td>${cnpjFmt(f.c)}</td>
      <td>${brl(f.tot)}</td><td>${brl(f.dep)}</td><td>${brl(f.sen)}</td><td>${brl(f.mun)}</td><td>${num(f.ncid)}</td></tr>`).join("");

    // Leitura automática
    const dom = r.maiorEsfera ? NOME_CURTO[r.maiorEsfera] : null;
    const domV = dom ? r[r.maiorEsfera] : 0;
    const leitura = [];
    if (r.tot) leitura.push(`Recebeu ${brl(r.tot)} no total. Posição ${pos("total")}, percentil ${perc("total")}.`);
    if (dom) leitura.push(`A maior parte veio de <strong>${dom}</strong> (${pct(domV / r.tot)}).`);
    if (r.mun > 0 && r.cids.length) leitura.push(`A cidade que mais pagou respondeu por ${pct(r.cids[0][2] / r.mun)} dos pagamentos municipais a esta empresa; as ${r.cids.length} maiores somam ${pct(acum / r.mun)}.`);
    if (r.filiais > 1) leitura.push(`Há ${r.filiais} CNPJs no mesmo grupo (mesma raiz). Juntos, o grupo recebeu ${brl(grupo.reduce((s, f) => s + f.tot, 0))}.`);
    leitura.push(r.multi
      ? `Está no destaque de empresas pagas por mais de uma esfera (posição ${MULTI_POS.get(r.raiz)} da lista). Esse destaque não diz o motivo dos pagamentos.`
      : r.esferas > 1
        ? "Recebe de mais de uma esfera, mas fica fora do destaque. O destaque exclui pagamentos esperados (serviços, bancos, órgãos) e só conta a Câmara e os gabinetes na esfera municipal."
        : "Recebe de uma só esfera.");

    box.hidden = false;
    document.getElementById("ficha-conteudo").innerHTML = `
      <h3 class="sub-h">${esc(r.nome)}</h3>
      <p class="legenda">CNPJ <strong>${cnpjFmt(r.c)}</strong> · raiz ${r.raiz} · ${r.filiais > 1 ? `${r.filiais} CNPJs no grupo` : "um CNPJ"} ·
        <button type="button" id="copiar">Copiar CNPJ</button>
        <a href="https://solucoes.receita.fazenda.gov.br/Servicos/cnpjreva/Cnpjreva_Solicitacao.asp" target="_blank" rel="noopener">Consultar na Receita Federal ↗</a>
        <span class="legenda">(abre o site da Receita; cole o CNPJ lá)</span></p>

      <div class="cards">
        <div class="card"><div class="rotulo">Total pago (soma das esferas)</div><div class="valor">${brl(r.tot)}</div><div class="detalhe">${brlExato(r.tot)}</div></div>
        <div class="card"><div class="rotulo">Posição no total</div><div class="valor">${pos("total")}</div><div class="detalhe">percentil ${perc("total")}</div></div>
        <div class="card"><div class="rotulo">Cidades</div><div class="valor">${num(r.ncid)}</div><div class="detalhe">${r.cids.length} maiores listadas abaixo</div></div>
        <div class="card"><div class="rotulo">Esferas pagadoras</div><div class="valor">${num(r.esferas)} de 3</div><div class="detalhe">Câmara, Senado e prefeituras</div></div>
      </div>

      <h3 class="sub-h">Leitura da ficha</h3>
      <ul class="leitura">${leitura.map((t) => `<li>${t}</li>`).join("")}</ul>

      <h3 class="sub-h">De onde veio o dinheiro</h3>
      ${barra(r.dep, "p-dep", "Câmara dos Deputados")}
      ${barra(r.sen, "p-sen", "Senado Federal")}
      ${barra(r.mun, "p-mun", "Prefeituras")}
      <div class="tabela-rolagem"><table>
        <thead><tr><th>Esfera</th><th>Valor</th><th>Posição entre fornecedores</th><th>Percentil</th><th>Parte do total da esfera</th></tr></thead>
        <tbody>
          <tr><td>Câmara dos Deputados</td><td>${brl(r.dep)}</td><td>${pos("dep")}</td><td>${perc("dep")}</td><td>${parteEsfera("dep")}</td></tr>
          <tr><td>Senado Federal</td><td>${brl(r.sen)}</td><td>${pos("sen")}</td><td>${perc("sen")}</td><td>${parteEsfera("sen")}</td></tr>
          <tr><td>Prefeituras</td><td>${brl(r.mun)}</td><td>${pos("mun")}</td><td>${perc("mun")}</td><td>${parteEsfera("mun")}</td></tr>
        </tbody></table></div>
      <p class="legenda">"Parte do total da esfera" é a fatia deste CNPJ em tudo o que a esfera pagou a fornecedores nos dados. Percentil 100% = o maior recebedor.</p>

      <h3 class="sub-h">Cidades que mais pagaram</h3>
      ${r.cids.length ? `<div class="tabela-rolagem"><table>
        <thead><tr><th>Cidade (nome no registro)</th><th>Valor</th><th>% dos pagamentos municipais a esta empresa</th><th>% acumulado</th><th>% de tudo que as prefeituras pagaram</th></tr></thead>
        <tbody>${cids}${resto > 0 ? `<tr><td class="texto-longo">Outras ${num(resto)} cidade(s)</td><td>${brl(valorResto)}</td><td>${pct(valorResto / (r.mun || 1))}</td><td>100%</td><td>${pct(valorResto / (TOTAIS.mun || 1), 3)}</td></tr>` : ""}</tbody></table></div>`
        : "<p class='vazio'>Nenhuma prefeitura registrou pagamento para esta empresa.</p>"}
      <p class="legenda">O nome da cidade vem do registro da prefeitura. Nos dados desta listagem não há o estado de cada cidade, então cidades homônimas de estados diferentes podem aparecer juntas. O link leva à transparência das cidades com esse nome.</p>

      <h3 class="sub-h">Grupo de CNPJs (mesma raiz)</h3>
      <div class="tabela-rolagem"><table>
        <thead><tr><th>Empresa</th><th>CNPJ</th><th>Total</th><th>Câmara</th><th>Senado</th><th>Prefeituras</th><th>Cidades</th></tr></thead>
        <tbody>${filiais}</tbody></table></div>
      <p class="legenda">Filiais têm CNPJs diferentes e a mesma raiz (os 8 primeiros dígitos). Toque numa linha para abrir a ficha daquela filial.</p>`;
    document.getElementById("copiar").addEventListener("click", () => {
      if (navigator.clipboard) navigator.clipboard.writeText(r.c);
      document.getElementById("copiar").textContent = "Copiado";
    });
    // Seção "quem pagou esta empresa" (pagamentos.js), com os pagamentos nota a nota
    document.getElementById("ficha-conteudo").insertAdjacentHTML("beforeend", '<div id="pag-ficha"></div>');
    document.dispatchEvent(new CustomEvent("forn:ficha", { detail: { empresa: r } }));
    box.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* ---------- render ---------- */
  function render() {
    lerFiltros();
    S.lista = filtrado();
    const ind = indicadores(S.lista);
    document.getElementById("resumo-filtro").textContent =
      `${num(ind.n)} empresas em ${NOME_ESF[F.esfera]}${F.min ? `, com pelo menos ${brl(F.min)}` : ""}${F.multi === "sim" ? ", só as do destaque" : ""}${F.busca ? `, busca "${F.busca}"` : ""}.`;
    cards(ind);
    tabelaConcentracao(ind);
    pareto(ind);
    faixas(ind);
    tabela();
    document.dispatchEvent(new CustomEvent("forn:lista", { detail: { lista: S.lista } }));
  }

  function csv() {
    const linhas = ordenar(S.lista).slice(0, 5000);
    const cab = ["Posição", "Empresa", "CNPJ", "Filiais", "Valor na esfera", "Câmara", "Senado", "Prefeituras", "Nº de cidades", "Maior esfera"];
    const dec = (v) => (v == null ? "" : String(Math.round(v * 100) / 100).replace(".", ","));
    const esc2 = (v) => { const s = String(v == null ? "" : v); return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
    const texto = [cab, ...linhas.map((r) => [RANK[F.esfera].get(r.c), r.nome, r.c, r.filiais, dec(r[F.esfera]), dec(r.dep), dec(r.sen), dec(r.mun), r.ncid, r.maiorEsfera ? NOME_CURTO[r.maiorEsfera] : ""])]
      .map((l) => l.map(esc2).join(";")).join("\n");
    const blob = new Blob(["﻿" + texto], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `fornecedores-${F.esfera}.csv`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function ligar() {
    document.getElementById("atualizado").textContent = `Dados gerados em ${FX.gerado_em} (cópia do site).`;
    ["f-esfera", "f-min", "f-multi", "f-ordem"].forEach((id) => document.getElementById(id).addEventListener("change", () => { S.mostrar = 100; render(); }));
    document.getElementById("f-busca").addEventListener("input", () => { S.mostrar = 100; render(); });
    document.getElementById("mais").addEventListener("click", () => { S.mostrar += 100; tabela(); });
    document.getElementById("csv").addEventListener("click", csv);
    // Clique em linha da tabela ou do grupo de filiais abre a ficha
    document.body.addEventListener("click", (e) => {
      const tr = e.target.closest("tr.clicavel");
      if (tr && tr.dataset.c) ficha(tr.dataset.c);
    });
    // Abre direto uma empresa: fornecedores.html#00586176000177
    if (location.hash && /^#\d{14}$/.test(location.hash)) ficha(location.hash.slice(1));
    render();
  }

  ligar();
})();
