/* Modo Acadêmico · análises privadas sobre os dados do Quanto Custa?
   Sem bibliotecas externas. Os dados vêm de dados/dados.js (window.DADOS). */
(function () {
  "use strict";

  const D = window.DADOS;
  if (!D) {
    document.body.insertAdjacentHTML("afterbegin", "<p class='vazio'>Falta dados/dados.js. Rode python3 atualizar.py.</p>");
    return;
  }

  const REGIAO = {
    AC: "Norte", AM: "Norte", AP: "Norte", PA: "Norte", RO: "Norte", RR: "Norte", TO: "Norte",
    AL: "Nordeste", BA: "Nordeste", CE: "Nordeste", MA: "Nordeste", PB: "Nordeste", PE: "Nordeste",
    PI: "Nordeste", RN: "Nordeste", SE: "Nordeste",
    DF: "Centro-Oeste", GO: "Centro-Oeste", MT: "Centro-Oeste", MS: "Centro-Oeste",
    ES: "Sudeste", MG: "Sudeste", RJ: "Sudeste", SP: "Sudeste",
    PR: "Sul", RS: "Sul", SC: "Sul",
  };
  const REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"];

  const E = D.estados;
  const TR = (D.indice && D.indice.resumo_municipios) || {};
  const UFS = Object.keys(E.ufs).sort();

  const F = { regiao: "todas", uf: "todas", popMin: 0, cob: 0.8 };
  const estado = { ordem: "custoPc", dir: -1, eixoX: "pop", eixoY: "pcMun", munMostrados: 100 };
  const tabelaOrdem = { emp: { k: 2, dir: -1 }, hist: null };

  /* ---------- formatação ---------- */
  const nf = (d) => new Intl.NumberFormat("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
  const nf0 = nf(0), nf1 = nf(1), nf2 = nf(2);
  const num = (v, d = 0) => (v == null || isNaN(v) ? "—" : (d === 0 ? nf0 : d === 1 ? nf1 : nf2).format(v));
  const pct = (v) => (v == null || isNaN(v) ? "—" : nf1.format(v * 100) + "%");
  const brl = (v) => {
    if (v == null || isNaN(v)) return "—";
    const a = Math.abs(v);
    if (a >= 1e9) return "R$ " + nf2.format(v / 1e9) + " bi";
    if (a >= 1e6) return "R$ " + nf2.format(v / 1e6) + " mi";
    return "R$ " + nf0.format(v);
  };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* ---------- estatística ---------- */
  function ranks(a) {
    const idx = a.map((_, i) => i).sort((i, j) => a[i] - a[j]);
    const r = new Array(a.length);
    let i = 0;
    while (i < idx.length) {
      let j = i;
      while (j + 1 < idx.length && a[idx[j + 1]] === a[idx[i]]) j++;
      const media = (i + j) / 2 + 1;
      for (let k = i; k <= j; k++) r[idx[k]] = media;
      i = j + 1;
    }
    return r;
  }
  function pearson(x, y) {
    const n = x.length;
    if (n < 3) return null;
    const mx = x.reduce((s, v) => s + v, 0) / n, my = y.reduce((s, v) => s + v, 0) / n;
    let sxy = 0, sxx = 0, syy = 0;
    for (let i = 0; i < n; i++) {
      const dx = x[i] - mx, dy = y[i] - my;
      sxy += dx * dy; sxx += dx * dx; syy += dy * dy;
    }
    if (sxx === 0 || syy === 0) return null;
    return sxy / Math.sqrt(sxx * syy);
  }
  const spearman = (x, y) => pearson(ranks(x), ranks(y));

  /* ---------- linhas e variáveis ---------- */
  function linhas() {
    return UFS.map((uf) => {
      const x = E.ufs[uf], m = x.mun || {};
      const pop = m.populacao || null;
      const cob = m.total ? m.com_dados / m.total : null;
      const okCob = cob != null && cob >= F.cob;
      const depC = (x.dep && x.dep.custo) || 0, senC = (x.sen && x.sen.custo) || 0;
      const munC = m.custo || 0;
      return {
        uf, regiao: REGIAO[uf] || "Outra", pop, cob, okCob,
        nMun: m.total, nCom: m.com_dados, munC, depC, senC,
        nDep: x.dep ? x.dep.n : null, nSen: x.sen ? x.sen.n : null,
        pcMun: pop && okCob ? munC / pop : null,
        pcDep: pop ? depC / pop : null,
        pcSen: pop ? senC / pop : null,
        nota: TR[uf] ? TR[uf].media : null,
      };
    }).filter((r) => (F.regiao === "todas" || r.regiao === F.regiao)
      && (F.uf === "todas" || r.uf === F.uf)
      && (r.pop == null || r.pop >= F.popMin));
  }

  const VARS = [
    { k: "pop", rot: "População", get: (r) => r.pop, tick: (v) => v >= 1e6 ? nf1.format(v / 1e6) + " mi" : v >= 1e3 ? nf0.format(v / 1e3) + " mil" : nf0.format(v), log: true, fmt: (v) => num(v) },
    { k: "cob", rot: "Cobertura municipal (%)", get: (r) => (r.cob == null ? null : r.cob * 100), tick: (v) => nf0.format(v) + "%", fmt: (v) => num(v, 1) + "%" },
    { k: "pcMun", rot: "Custo municipal por habitante (R$)", get: (r) => r.pcMun, tick: (v) => nf0.format(v), fmt: (v) => brl(v) },
    { k: "pcDep", rot: "Deputados federais por habitante (R$)", get: (r) => r.pcDep, tick: (v) => nf0.format(v), fmt: (v) => brl(v) },
    { k: "pcSen", rot: "Senadores por habitante (R$)", get: (r) => r.pcSen, tick: (v) => nf1.format(v), fmt: (v) => brl(v) },
    { k: "nota", rot: "Nota média de transparência (0–100)", get: (r) => r.nota, tick: (v) => nf0.format(v), fmt: (v) => num(v, 1) },
    { k: "nMun", rot: "Nº de municípios do estado", get: (r) => r.nMun, tick: (v) => nf0.format(v), fmt: (v) => num(v) },
  ];
  const varPorK = (k) => VARS.find((v) => v.k === k);

  /* ---------- SVG ---------- */
  const W = 760, H = 380, M = { l: 70, r: 16, t: 16, b: 44 };
  const escala = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / ((d1 - d0) || 1)) * (r1 - r0);
  const linspace = (a, b, n) => Array.from({ length: n }, (_, i) => a + ((b - a) * i) / (n - 1));

  function dispersao(rows, vx, vy) {
    const pares = rows.map((r) => ({ uf: r.uf, x: vx.get(r), y: vy.get(r) }))
      .filter((p) => p.x != null && p.y != null && !isNaN(p.x) && !isNaN(p.y))
      .filter((p) => !vx.log || p.x > 0);
    if (pares.length < 3) return { svg: "<p class='vazio'>Poucos estados com estes dados para este filtro (mínimo 3).</p>", n: pares.length, r: null, rho: null };
    const tx = (v) => (vx.log ? Math.log10(v) : v);
    const xs = pares.map((p) => tx(p.x)), ys = pares.map((p) => p.y);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(0, ...ys), y1 = Math.max(...ys);
    const sx = escala(x0, x1, M.l, W - M.r), sy = escala(y0, y1, H - M.b, M.t);
    let g = "";
    linspace(y0, y1, 5).forEach((t) => {
      g += `<line class="eixo" x1="${M.l}" x2="${W - M.r}" y1="${sy(t)}" y2="${sy(t)}"/><text x="${M.l - 8}" y="${sy(t) + 4}" text-anchor="end">${vy.tick(t)}</text>`;
    });
    linspace(x0, x1, 5).forEach((t) => {
      const v = vx.log ? Math.pow(10, t) : t;
      g += `<text x="${sx(t)}" y="${H - M.b + 18}" text-anchor="middle">${vx.tick(v)}</text>`;
    });
    g += `<line class="eixo" x1="${M.l}" x2="${W - M.r}" y1="${H - M.b}" y2="${H - M.b}"/>`;
    g += `<line class="eixo" x1="${M.l}" x2="${M.l}" y1="${M.t}" y2="${H - M.b}"/>`;
    g += `<text x="${(M.l + W - M.r) / 2}" y="${H - 6}" text-anchor="middle">${esc(vx.rot)}${vx.log ? " (escala logarítmica)" : ""}</text>`;
    g += `<text transform="translate(16 ${(M.t + H - M.b) / 2}) rotate(-90)" text-anchor="middle">${esc(vy.rot)}</text>`;
    pares.forEach((p, i) => {
      const cx = sx(xs[i]), cy = sy(p.y);
      g += `<circle class="ponto" cx="${cx}" cy="${cy}" r="5"><title>${p.uf}: ${vx.fmt(p.x)} · ${vy.fmt(p.y)}</title></circle>`;
      g += `<text x="${cx + 7}" y="${cy + 4}" style="fill:#1d2330">${p.uf}</text>`;
    });
    const svg = `<div class="grafico"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Dispersão de ${esc(vx.rot)} por ${esc(vy.rot)}">${g}</svg></div>`;
    return { svg, n: pares.length, r: pearson(xs, ys), rho: spearman(xs, ys) };
  }

  function barrasHorizontais(itens, { max, cor, legenda }) {
    const altura = 22, gap = 6, mL = 56, mR = 80;
    const h = itens.length * (altura + gap) + 8;
    const w = 720;
    const sx = escala(0, max || 1, mL, w - mR);
    let g = "";
    itens.forEach((it, i) => {
      const y = 4 + i * (altura + gap);
      g += `<text x="${mL - 8}" y="${y + 15}" text-anchor="end">${esc(it.rotulo)}</text>`;
      g += `<rect class="barra" x="${mL}" y="${y}" width="${Math.max(1, sx(it.valor) - mL)}" height="${altura}" rx="3" fill="${cor || ""}"><title>${esc(it.rotulo)}: ${esc(it.texto)}</title></rect>`;
      g += `<text x="${sx(it.valor) + 6}" y="${y + 15}">${esc(it.texto)}</text>`;
    });
    return `<div class="grafico"><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(legenda)}">${g}</svg></div>`;
  }

  /* ---------- filtros ---------- */
  function preencherFiltros() {
    const selR = document.getElementById("f-regiao");
    selR.innerHTML = `<option value="todas">Todas</option>` + REGIOES.map((r) => `<option>${r}</option>`).join("");
    atualizarOpcoesUF();
  }
  function atualizarOpcoesUF() {
    const selU = document.getElementById("f-uf");
    const ufs = UFS.filter((u) => F.regiao === "todas" || REGIAO[u] === F.regiao);
    if (F.uf !== "todas" && !ufs.includes(F.uf)) F.uf = "todas";
    selU.innerHTML = `<option value="todas">Todos</option>` + ufs.map((u) => `<option value="${u}" ${u === F.uf ? "selected" : ""}>${u}</option>`).join("");
  }
  function lerFiltros() {
    F.regiao = document.getElementById("f-regiao").value;
    F.uf = document.getElementById("f-uf").value;
    F.popMin = Number(document.getElementById("f-pop").value);
    F.cob = Number(document.getElementById("f-cob").value);
  }

  /* ---------- visão geral ---------- */
  function visao(rows) {
    const soma = (f) => rows.reduce((s, r) => s + (f(r) || 0), 0);
    const pop = soma((r) => r.pop), mun = soma((r) => r.munC);
    const nCom = soma((r) => r.nCom), nMun = soma((r) => r.nMun);
    const cards = [
      ["Deputados federais", brl(soma((r) => r.depC)), `${num(soma((r) => r.nDep))} gastos registrados`],
      ["Senadores", brl(soma((r) => r.senC)), `${num(soma((r) => r.nSen))} gastos registrados`],
      ["Prefeituras (com dados)", brl(mun), `${num(nCom)} de ${num(nMun)} municípios`],
      ["Cobertura municipal", pct(nMun ? nCom / nMun : null), "municípios com dados / total"],
      ["Federal por habitante", brl(pop ? (soma((r) => r.depC) + soma((r) => r.senC)) / pop : null), `população de ${num(pop)} pessoas`],
    ];
    document.getElementById("cards").innerHTML = cards.map(([a, b, c]) =>
      `<div class="card"><div class="rotulo">${a}</div><div class="valor">${b}</div><div class="detalhe">${c}</div></div>`).join("");

    const top = rows.filter((r) => r.pcMun != null).sort((a, b) => b.pcMun - a.pcMun).slice(0, 15);
    document.getElementById("grafico-ranking").innerHTML = top.length
      ? barrasHorizontais(top.map((r) => ({ rotulo: r.uf, valor: r.pcMun, texto: brl(r.pcMun) })), { max: top[0].pcMun, legenda: "Custo municipal por habitante" })
      : "<p class='vazio'>Nenhum estado passa a cobertura mínima neste filtro.</p>";

    const t = D.totais.esferas;
    const linhasT = [
      ["Deputados federais · total do ano", brl(t.deputados.total_ano), `previsto para o ano: ${brl(t.deputados.previsto_ano)} · ${t.deputados.meses} meses com dados`],
      ["Senadores · total do ano", brl(t.senadores.total_ano), `previsto para o ano: ${brl(t.senadores.previsto_ano)}`],
      ["Municípios · total do ano", brl(t.municipios.total_ano), `cobertura do Tesouro: ${typeof t.municipios.cobertura === "number" ? pct(t.municipios.cobertura) : esc(t.municipios.cobertura)}`],
    ];
    document.getElementById("totais-oficiais").innerHTML = `<table><tbody>${linhasT.map(([a, b, c]) =>
      `<tr><td class="texto-longo">${a}<br><span class="legenda">${c}</span></td><td>${b}</td></tr>`).join("")}</tbody></table>`;
  }

  /* ---------- estados ---------- */
  const TOTAL_DEP = UFS.reduce((s, u) => s + ((E.ufs[u].dep && E.ufs[u].dep.custo) || 0), 0) || 1;
  const COLS_ESTADOS = [
    { k: "uf", rot: "UF", t: (r) => r.uf, s: (r) => r.uf },
    { k: "regiao", rot: "Região", t: (r) => r.regiao, s: (r) => r.regiao },
    { k: "pop", rot: "População", t: (r) => num(r.pop), s: (r) => r.pop },
    { k: "cob", rot: "Cobertura", t: (r) => pct(r.cob), s: (r) => r.cob },
    { k: "munC", rot: "Custo municipal", t: (r) => brl(r.munC), s: (r) => r.munC },
    { k: "pcMun", rot: "Municipal por hab.", t: (r) => brl(r.pcMun), s: (r) => r.pcMun },
    { k: "depC", rot: "Deputados", t: (r) => brl(r.depC), s: (r) => r.depC },
    { k: "senC", rot: "Senadores", t: (r) => brl(r.senC), s: (r) => r.senC },
    { k: "custoPc", rot: "Federal por hab.", t: (r) => (r.pop ? brl((r.depC + r.senC) / r.pop) : "—"), s: (r) => (r.pop ? (r.depC + r.senC) / r.pop : null) },
    { k: "nota", rot: "Nota média transp.", t: (r) => num(r.nota, 1), s: (r) => r.nota },
    { k: "parteDep", rot: "Parte da Câmara (nacional)", t: (r) => pct(r.depC / TOTAL_DEP, 2), s: (r) => r.depC / TOTAL_DEP },
    { k: "munMedio", rot: "Prefeituras por município com dados", t: (r) => (r.nCom ? brl(r.munC / r.nCom) : "—"), s: (r) => (r.nCom ? r.munC / r.nCom : null) },
    { k: "depPorDep", rot: "Câmara por deputado", t: (r) => (r.nDep ? brl(r.depC / r.nDep) : "—"), s: (r) => (r.nDep ? r.depC / r.nDep : null) },
  ];
  function ordenar(rows, col, dir) {
    return rows.slice().sort((a, b) => {
      const va = col.s(a), vb = col.s(b);
      if (va == null && vb == null) return 0;
      if (va == null) return 1;
      if (vb == null) return -1;
      return (typeof va === "string" ? va.localeCompare(vb, "pt-BR") : va - vb) * dir;
    });
  }
  let rowsEstadosAtuais = [];
  function tabelaEstados(rows) {
    const col = COLS_ESTADOS.find((c) => c.k === estado.ordem) || COLS_ESTADOS[8];
    const ord = ordenar(rows, col, estado.dir);
    rowsEstadosAtuais = ord;
    const cab = COLS_ESTADOS.map((c) => {
      const seta = c.k === estado.ordem ? (estado.dir > 0 ? " ▲" : " ▼") : "";
      return `<th data-col="${c.k}">${c.rot}${seta}</th>`;
    }).join("");
    const corpo = ord.map((r) => `<tr>${COLS_ESTADOS.map((c) => `<td>${c.t(r)}</td>`).join("")}</tr>`).join("");
    document.getElementById("tab-estados").innerHTML = `<thead><tr>${cab}</tr></thead><tbody>${corpo || "<tr><td colspan='10' class='vazio'>Nenhum estado com este filtro.</td></tr>"}</tbody>`;
  }

  function graficoDispersao(rows) {
    const vx = varPorK(estado.eixoX), vy = varPorK(estado.eixoY);
    const mapa = (v) => ({ get: (r) => v.get(r), log: !!v.log, tick: v.tick, fmt: v.fmt, rot: v.rot });
    const res = dispersao(rows, mapa(vx), mapa(vy));
    document.getElementById("grafico-dispersao").innerHTML = res.svg;
    const f = (x) => (x == null ? "—" : nf2.format(x).replace("-", "−"));
    let txt = "";
    if (res.n >= 3) {
      const forca = (v) => { const a = Math.abs(v); return a < 0.2 ? "fraca ou nenhuma" : a < 0.5 ? "moderada" : a < 0.8 ? "forte" : "muito forte"; };
      const sent = (v) => (v == null ? "" : v >= 0 ? "positiva (andam juntas)" : "negativa (uma sobe quando a outra cai)");
      txt = `Spearman ρ = <strong>${f(res.rho)}</strong> (${res.rho == null ? "—" : forca(res.rho) + ", " + sent(res.rho)}) · Pearson r = <strong>${f(res.r)}</strong> · n = ${res.n} estados. `
        + `<span class="legenda">Com poucos estados, um único ponto muda muito o resultado. Confira os pontos no gráfico antes de concluir.</span>`;
    }
    document.getElementById("resultado-dispersao").innerHTML = txt;
  }

  function matrizCorrelacao(rows) {
    const cab = VARS.map((v) => `<th class="nao-ordena" title="${esc(v.rot)}">${esc(v.k)}</th>`).join("");
    let corpo = "";
    VARS.forEach((a) => {
      corpo += `<tr><td class="texto-longo"><strong>${esc(a.k)}</strong> · ${esc(a.rot)}</td>`;
      VARS.forEach((b) => {
        if (a.k === b.k) { corpo += "<td>1</td>"; return; }
        const pares = rows.map((r) => [a.get(r), b.get(r)]).filter(([x, y]) => x != null && y != null && !isNaN(x) && !isNaN(y) && (!a.log || x > 0) && (!b.log || y > 0));
        const xs = pares.map(([x]) => (a.log ? Math.log10(x) : x)), ys = pares.map(([, y]) => (b.log ? Math.log10(y) : y));
        const rho = pares.length >= 3 ? spearman(xs, ys) : null;
        const cor = rho == null ? "" : rho > 0.5 ? "background:#dcefe3" : rho < -0.5 ? "background:#f6dedb" : "";
        corpo += `<td style="${cor}" title="n = ${pares.length}">${rho == null ? "—" : nf2.format(rho).replace("-", "−")}</td>`;
      });
      corpo += "</tr>";
    });
    document.getElementById("matriz").innerHTML = `<thead><tr><th class="nao-ordena">Variável</th>${cab}</tr></thead><tbody>${corpo}</tbody>`;
  }

  /* ---------- relações ---------- */
  function relacoes() {
    const minimo = Number(document.getElementById("rel-min").value);
    const multi = (D.destaques.multi_esfera || []).filter((z) => z[3] >= minimo);
    const top = multi.slice(0, 20);
    if (top.length) {
      const max = top[0][3];
      document.getElementById("grafico-divisao").innerHTML = `<div class="legenda-cores"><span><i class="cor-dep"></i>Deputados</span><span><i class="cor-sen"></i>Senadores</span><span><i class="cor-mun"></i>Prefeituras</span></div>` + (() => {
        const altura = 22, gap = 6, mL = 260, mR = 100, w = 760;
        const sx = escala(0, max, mL, w - mR);
        let g = "";
        top.forEach((z, i) => {
          const y = 4 + i * (altura + gap);
          let x = mL;
          const parts = [[z[4][0], "cor-dep"], [z[5][0], "cor-sen"], [z[6][0], "cor-mun"]];
          parts.forEach(([v, cls]) => {
            const wd = Math.max(0, sx(v) - mL);
            const cor = cls === "cor-dep" ? "#1f5f8b" : cls === "cor-sen" ? "#6d9bbf" : "#c18a12";
            g += `<rect x="${x}" y="${y}" width="${wd}" height="${altura}" fill="${cor}"><title>${esc(z[1])}: ${brl(v)}</title></rect>`;
            x += wd;
          });
          g += `<text x="${mL - 8}" y="${y + 15}" text-anchor="end">${esc(z[1].slice(0, 36))}</text>`;
          g += `<text x="${x + 6}" y="${y + 15}">${brl(z[3])}</text>`;
        });
        return `<div class="grafico"><svg viewBox="0 0 ${w} ${4 + top.length * (altura + gap)}" role="img" aria-label="Divisão do pagamento por esfera">${g}</svg></div>`;
      })();
    } else {
      document.getElementById("grafico-divisao").innerHTML = "<p class='vazio'>Nenhuma empresa com este valor mínimo.</p>";
    }

    const cab = ["Empresa", "CNPJ (raiz)", "Total", "Deputados", "Senadores", "Prefeituras", "Municípios", "CNPJs da empresa"];
    const corpo = multi.map((z) => `<tr>
      <td class="texto-longo">${esc(z[1])}</td><td>${esc(z[0])}</td><td>${brl(z[3])}</td>
      <td>${brl(z[4][0])}</td><td>${brl(z[5][0])}</td><td>${brl(z[6][0])}</td><td>${num(z[6][1])}</td><td>${num(z[7])}</td></tr>`).join("");
    document.getElementById("tab-multi").innerHTML = `<thead><tr>${cab.map((c) => `<th class="nao-ordena">${c}</th>`).join("")}</tr></thead><tbody>${corpo || "<tr><td colspan='8' class='vazio'>Nada com este filtro.</td></tr>"}</tbody>`;

    const q = document.getElementById("busca-emp").value.trim().toLowerCase().replace(/[^\d\p{L}\s]/gu, "");
    const emp = (D.destaques.empresas || []).filter((e) => {
      if (!q) return true;
      const nomeOk = e[1].toLowerCase().includes(q);
      const digitos = q.replace(/\D/g, "");
      return nomeOk || (digitos.length >= 3 && e[0].includes(digitos));
    });
    const LIM = 200;
    document.getElementById("contagem-emp").textContent = `Mostrando ${Math.min(LIM, emp.length)} de ${num(emp.length)} empresas${q ? " encontradas" : ""}.`;
    const ord = emp.slice().sort((a, b) => b[2] - a[2]).slice(0, LIM);
    const corpoE = ord.map((e) => `<tr><td class="texto-longo">${esc(e[1])}</td><td>${esc(e[0])}</td><td>${brl(e[2])}</td></tr>`).join("");
    document.getElementById("tab-emp").innerHTML = `<thead><tr><th class="nao-ordena">Empresa</th><th class="nao-ordena">CNPJ</th><th class="nao-ordena">Total pago</th></tr></thead><tbody>${corpoE || "<tr><td colspan='3' class='vazio'>Nenhuma empresa encontrada.</td></tr>"}</tbody>`;
  }

  /* ---------- série histórica ---------- */
  function historico() {
    const esf = document.getElementById("hist-esfera").value;
    const serie = (D.totais.esferas[esf] && D.totais.esferas[esf].historico) || [];
    const ano0 = serie.length ? serie[0][0] : 0, ano1 = serie.length ? serie[serie.length - 1][0] : 1;
    const max = Math.max(1, ...serie.map((s) => s[1]));
    const W2 = 760, H2 = 320, M2 = { l: 80, r: 16, t: 16, b: 36 };
    const sx = escala(ano0, ano1, M2.l, W2 - M2.r), sy = escala(0, max * 1.08, H2 - M2.b, M2.t);
    let g = "";
    linspace(0, max * 1.08, 5).forEach((t) => {
      g += `<line class="eixo" x1="${M2.l}" x2="${W2 - M2.r}" y1="${sy(t)}" y2="${sy(t)}"/><text x="${M2.l - 8}" y="${sy(t) + 4}" text-anchor="end">${brl(t)}</text>`;
    });
    serie.forEach((s) => {
      if (s[0] % 2 === 0 || s === serie[serie.length - 1]) g += `<text x="${sx(s[0])}" y="${H2 - 12}" text-anchor="middle">${s[0]}</text>`;
    });
    const completos = serie.filter((s) => s[2]);
    const ptsC = completos.map((s) => `${sx(s[0])},${sy(s[1])}`).join(" ");
    if (completos.length > 1) g += `<polyline class="linha" points="${ptsC}"/>`;
    const ultimoCompleto = completos[completos.length - 1];
    const parcial = serie.find((s) => !s[2]);
    if (ultimoCompleto && parcial) g += `<line class="linha tracejada" x1="${sx(ultimoCompleto[0])}" y1="${sy(ultimoCompleto[1])}" x2="${sx(parcial[0])}" y2="${sy(parcial[1])}"/>`;
    serie.forEach((s) => {
      g += `<circle class="ponto ${s[2] ? "" : "incompleto"}" cx="${sx(s[0])}" cy="${sy(s[1])}" r="5"><title>${s[0]}: ${brl(s[1])}${s[2] ? "" : " (ano em andamento)"}</title></circle>`;
    });
    document.getElementById("grafico-historico").innerHTML = `<div class="grafico"><svg viewBox="0 0 ${W2} ${H2}" role="img" aria-label="Gasto anual corrigido">${g}</svg></div>`;

    let res = "";
    if (completos.length >= 2) {
      const a = completos[0], b = completos[completos.length - 1];
      const anos = b[0] - a[0];
      const cagr = Math.pow(b[1] / a[1], 1 / anos) - 1;
      res = `Entre ${a[0]} e ${b[0]} (anos completos), o gasto corrigido variou ${brl(b[1] - a[1])}, em média ${pct(cagr)} ao ano (taxa anual composta). Mudanças de cadeira, de regra ou de número de parlamentares também mudam o total.`;
    }
    document.getElementById("resultado-historico").textContent = res;

    const linhasH = serie.map((s, i) => {
      const anterior = serie[i - 1];
      const var_ = anterior && s[2] && anterior[2] ? s[1] / anterior[1] - 1 : null;
      return `<tr><td>${s[0]}</td><td>${brl(s[1])}</td><td>${s[2] ? "sim" : "não (em andamento)"}</td><td>${var_ == null ? "—" : pct(var_)}</td></tr>`;
    }).reverse().join("");
    document.getElementById("tab-historico").innerHTML = `<thead><tr><th>Ano</th><th>Valor corrigido</th><th>Ano completo?</th><th>Variação sobre o ano anterior</th></tr></thead><tbody>${linhasH}</tbody>`;
  }

  /* ---------- transparência ---------- */
  function transparencia() {
    const ufsOk = new Set(linhas().map((r) => r.uf));
    const resumo = Object.entries(TR).filter(([uf]) => ufsOk.has(uf)).sort((a, b) => b[1].media - a[1].media);
    if (resumo.length) {
      const itens = resumo.map(([uf, v]) => {
        const altura = 18;
        return { uf, v, rotulo: uf, texto: `média ${num(v.media)}` };
      });
      const altura = 20, gap = 6, mL = 48, mR = 110, w = 760;
      const sx = escala(0, 100, mL, w - mR);
      let g = "";
      itens.forEach((it, i) => {
        const y = 4 + i * (altura + gap);
        g += `<text x="${mL - 8}" y="${y + 14}" text-anchor="end">${it.uf}</text>`;
        let x = mL;
        [["boa", "#2e7d4f"], ["regular", "#c18a12"], ["ruim", "#b03a2e"]].forEach(([k, cor]) => {
          const n = it.v[k] || 0, wd = (n / (it.v.n || 1)) * (sx(100) - mL);
          if (wd > 0) g += `<rect x="${x}" y="${y}" width="${wd}" height="${altura}" fill="${cor}"><title>${it.uf} · ${k}: ${n} de ${it.v.n}</title></rect>`;
          x += wd;
        });
        g += `<text x="${sx(100) + 8}" y="${y + 14}">${it.texto} · ${it.v.n} municípios</text>`;
      });
      document.getElementById("grafico-transp").innerHTML = `<div class="legenda-cores"><span><i class="faixa-boa"></i>Boa</span><span><i class="faixa-regular"></i>Regular</span><span><i class="faixa-ruim"></i>Ruim</span></div><div class="grafico"><svg viewBox="0 0 ${w} ${4 + itens.length * (altura + gap)}" role="img" aria-label="Faixas de transparência por estado">${g}</svg></div>`;
    } else {
      document.getElementById("grafico-transp").innerHTML = "<p class='vazio'>Sem municípios para este filtro.</p>";
    }
    munTabela();
  }

  // Decomposição da nota: critérios e pesos oficiais do Índice (indice.pesos.municipios)
  function detalheNota(m) {
    const pesos = (D.indice && D.indice.pesos && D.indice.pesos.municipios) || [];
    if (!pesos.length) return "";
    const soma = (m.pts || []).reduce((s, v) => s + (v || 0), 0);
    const linhas = pesos.map((p, i) => {
      const pts = (m.pts && m.pts[i]) || 0;
      return `<tr><td class="texto-longo">${esc(p[1])}</td><td>${num(p[2])}</td><td>${num(pts, 1)}</td><td>${pct(p[2] ? pts / p[2] : 0, 0)}</td><td class="texto-longo">${esc(p[3])}</td></tr>`;
    }).join("");
    return `<div class="tabela-rolagem"><table><thead><tr><th>Critério</th><th>Peso</th><th>Pontos</th><th>Atingido</th><th>O que mede</th></tr></thead>
      <tbody>${linhas}<tr><td><strong>Nota</strong></td><td>${num(pesos.reduce((s, p) => s + p[2], 0))}</td><td><strong>${num(soma, 1)}</strong></td><td></td><td class="texto-longo">Soma dos pontos dos critérios.</td></tr></tbody></table></div>`;
  }

  let munFiltrados = [];
  function munTabela(resetar) {
    if (resetar) estado.munMostrados = 100;
    const faixa = document.getElementById("tr-faixa").value;
    const q = document.getElementById("tr-busca").value.trim().toLowerCase();
    const ufsOk = new Set(linhas().map((r) => r.uf));
    const lista = ((D.indice && D.indice.municipios) || []).filter((m) =>
      ufsOk.has(m.uf) && (!faixa || m.faixa === faixa) && (!q || m.nome.toLowerCase().includes(q)));
    munFiltrados = lista.sort((a, b) => a.nota - b.nota || a.nome.localeCompare(b.nome, "pt-BR"));
    const visiveis = munFiltrados.slice(0, estado.munMostrados);
    document.getElementById("contagem-mun").textContent = `Mostrando ${visiveis.length} de ${num(munFiltrados.length)} municípios. Clique numa linha para ver as provas.`;
    const corpo = visiveis.map((m, i) => `
      <tr class="clicavel" data-i="${i}"><td class="texto-longo">${esc(m.nome)}</td><td>${m.uf}</td><td>${num(m.nota)}</td>
      <td><span class="tag ${m.faixa}">${esc(m.faixa)}</span></td></tr>
      <tr class="prova-linha" id="prova-${i}" hidden><td colspan="4">${detalheNota(m)}${(m.provas || []).map(([f, t]) => `<div class="prova"><span class="tag ${f}">${f}</span> ${esc(t)}</div>`).join("") || "<span class='vazio'>Sem provas registradas.</span>"}</td></tr>`).join("");
    document.getElementById("tab-mun").innerHTML = `<thead><tr><th class="nao-ordena">Cidade</th><th class="nao-ordena">UF</th><th class="nao-ordena">Nota</th><th class="nao-ordena">Faixa</th></tr></thead><tbody>${corpo || "<tr><td colspan='4' class='vazio'>Nenhuma cidade encontrada.</td></tr>"}</tbody>`;
    document.getElementById("tr-mais").hidden = munFiltrados.length <= estado.munMostrados;
  }

  /* ---------- render e eventos ---------- */
  function render() {
    lerFiltros();
    atualizarOpcoesUF();
    const rows = linhas();
    const ufsTexto = F.uf !== "todas" ? F.uf : F.regiao !== "todas" ? F.regiao : "Brasil";
    document.getElementById("resumo-filtro").textContent =
      `Mostrando ${rows.length} de ${UFS.length} estados (${ufsTexto}). Custo por habitante só conta estados com pelo menos ${Math.round(F.cob * 100)}% dos municípios com dados.`;
    visao(rows);
    tabelaEstados(rows);
    graficoDispersao(rows);
    matrizCorrelacao(rows);
    relacoes();
    historico();
    transparencia();
  }

  function ativarAba(id) {
    document.querySelectorAll(".aba").forEach((b) => {
      const on = b.dataset.aba === id;
      b.classList.toggle("ativa", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll(".painel").forEach((p) => p.classList.toggle("ativo", p.id === id));
  }

  function csv(nome, cab, linhasCSV) {
    const esc2 = (v) => { const s = v == null ? "" : String(v); return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
    const texto = [cab, ...linhasCSV].map((l) => l.map(esc2).join(";")).join("\n");
    const blob = new Blob(["﻿" + texto], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = nome; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function ligar() {
    document.getElementById("atualizado").textContent = `Dados gerados em ${D.gerado_em} (cópia do site quantocustaum.com).`;
    preencherFiltros();
    ["f-regiao", "f-uf", "f-pop", "f-cob"].forEach((id) => document.getElementById(id).addEventListener("change", render));
    document.querySelectorAll(".aba").forEach((b) => b.addEventListener("click", () => ativarAba(b.dataset.aba)));

    document.getElementById("tab-estados").addEventListener("click", (e) => {
      const th = e.target.closest("th[data-col]");
      if (!th) return;
      const k = th.dataset.col;
      estado.dir = estado.ordem === k ? -estado.dir : -1;
      estado.ordem = k;
      tabelaEstados(linhas());
    });
    ["eixo-x", "eixo-y"].forEach((id) => {
      const sel = document.getElementById(id);
      sel.innerHTML = VARS.map((v) => `<option value="${v.k}">${v.rot}</option>`).join("");
    });
    document.getElementById("eixo-x").value = estado.eixoX;
    document.getElementById("eixo-y").value = estado.eixoY;
    document.getElementById("eixo-x").addEventListener("change", (e) => { estado.eixoX = e.target.value; render(); });
    document.getElementById("eixo-y").addEventListener("change", (e) => { estado.eixoY = e.target.value; render(); });

    document.getElementById("csv-estados").addEventListener("click", () => {
      csv("estados.csv", COLS_ESTADOS.map((c) => c.rot),
        rowsEstadosAtuais.map((r) => COLS_ESTADOS.map((c) => c.s(r) == null ? "" : (typeof c.s(r) === "number" ? String(Math.round(c.s(r) * 1000) / 1000).replace(".", ",") : c.s(r)))));
    });

    document.getElementById("rel-min").addEventListener("change", relacoes);
    document.getElementById("busca-emp").addEventListener("input", relacoes);
    document.getElementById("hist-esfera").addEventListener("change", historico);
    document.getElementById("tr-faixa").addEventListener("change", () => munTabela(true));
    document.getElementById("tr-busca").addEventListener("input", () => munTabela(true));
    document.getElementById("tr-mais").addEventListener("click", () => { estado.munMostrados += 100; munTabela(); });
    document.getElementById("tab-mun").addEventListener("click", (e) => {
      const tr = e.target.closest("tr.clicavel");
      if (!tr) return;
      const p = document.getElementById("prova-" + tr.dataset.i);
      if (p) p.hidden = !p.hidden;
    });

    // Links vindos de fornecedores.html: ?busca=NOME#transparencia
    const params = new URLSearchParams(location.search);
    if (params.get("busca")) document.getElementById("tr-busca").value = params.get("busca");
    if (location.hash === "#transparencia") ativarAba("transparencia");
    render();
  }

  ligar();
})();
