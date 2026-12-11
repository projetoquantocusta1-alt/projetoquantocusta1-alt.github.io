/* Quanto Custa — hub. Só lê dados/totais_hub.json (feito pelo Mensageiro). */
(() => {
"use strict";
const $ = (s) => document.querySelector(s);
const nf = (v, d = 0) => (v || 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const brl = (v, d = 0) => "R$ " + nf(v, d);
const pl = (q, um, varios) => `${nf(q)} ${q === 1 ? um : varios}`;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const curto = (v) => { const a = Math.abs(v || 0);
  if (a >= 1e12) return "R$ " + nf(v / 1e12, 2) + (a < 2e12 ? " trilhão" : " trilhões");
  if (a >= 1e9) return "R$ " + nf(v / 1e9, 2) + (a < 2e9 ? " bilhão" : " bilhões");
  if (a >= 1e6) return "R$ " + nf(v / 1e6, a >= 1e8 ? 0 : 1) + (a < 2e6 ? " milhão" : " milhões");
  if (a >= 1e3) return "R$ " + nf(v / 1e3, 0) + " mil";
  return brl(v, 2); };
// valor por extenso para ler números grandes: 2.193.266.731 -> "≈ 2,19 bilhões de reais"
const porExtenso = (v) => { const a = Math.abs(v || 0);
  for (const [b, um, varios] of [[1e12, "trilhão", "trilhões"], [1e9, "bilhão", "bilhões"], [1e6, "milhão", "milhões"], [1e3, "mil", "mil"]]) {
    if (a < b) continue;
    const x = v / b, t = x.toLocaleString("pt-BR", { maximumFractionDigits: Math.abs(x) < 10 ? 2 : Math.abs(x) < 100 ? 1 : 0 });
    return b === 1e3 ? `≈ ${t} mil reais` : `≈ ${t} ${Math.abs(x) < 2 ? um : varios} de reais`; }
  return ""; };
const pct = (x) => nf(x * 100, 1) + "%";
const dataLocal = (iso) => { const [a, m, d] = iso.split("-").map(Number); return new Date(a, m - 1, d).getTime(); };

const ESF = {
  deputados: { cor: "var(--dep)", k: "Câmara dos Deputados", nome: "Deputados federais", ir: "Ver deputados, notas e presença" },
  senadores: { cor: "var(--sen)", k: "Senado Federal", nome: "Senadores", ir: "Ver senadores e cada nota" },
  municipios: { cor: "var(--mun)", k: "Prefeituras e câmaras", nome: "Prefeitos e vereadores", ir: "Ver minha cidade, nota a nota" },
};
// estados das prefeituras: o Ceará vem do TCE-CE; os outros, do Tesouro Nacional (SICONFI), cada um no seu repositório
const UF_NOME = { CE: "Ceará", BA: "Bahia", PE: "Pernambuco", PB: "Paraíba", RN: "Rio Grande do Norte", MA: "Maranhão", PI: "Piauí", AL: "Alagoas", SE: "Sergipe", GO: "Goiás", MT: "Mato Grosso", MS: "Mato Grosso do Sul", AC: "Acre", AM: "Amazonas", AP: "Amapá", PA: "Pará", RO: "Rondônia", RR: "Roraima", TO: "Tocantins" };
const UF_DO = { CE: "do Ceará", BA: "da Bahia", PE: "de Pernambuco", PB: "da Paraíba", RN: "do Rio Grande do Norte", MA: "do Maranhão", PI: "do Piauí", AL: "de Alagoas", SE: "de Sergipe", GO: "de Goiás", MT: "de Mato Grosso", MS: "de Mato Grosso do Sul", AC: "do Acre", AM: "do Amazonas", AP: "do Amapá", PA: "do Pará", RO: "de Rondônia", RR: "de Roraima", TO: "do Tocantins" };
const UF_EM = { CE: "no Ceará", BA: "na Bahia", PE: "em Pernambuco", PB: "na Paraíba", RN: "no Rio Grande do Norte", MA: "no Maranhão", PI: "no Piauí", AL: "em Alagoas", SE: "em Sergipe", GO: "em Goiás", MT: "em Mato Grosso", MS: "em Mato Grosso do Sul", AC: "no Acre", AM: "no Amazonas", AP: "no Amapá", PA: "no Pará", RO: "em Rondônia", RR: "em Roraima", TO: "no Tocantins" };
// completa os nomes de estados que podem entrar (SICONFI) mas ainda não estavam nos mapas acima
Object.assign(UF_NOME, { SP: "São Paulo", RJ: "Rio de Janeiro", ES: "Espírito Santo", MG: "Minas Gerais", PR: "Paraná", RS: "Rio Grande do Sul", SC: "Santa Catarina", DF: "Distrito Federal" });
Object.assign(UF_DO, { SP: "de São Paulo", RJ: "do Rio de Janeiro", ES: "do Espírito Santo", MG: "de Minas Gerais", PR: "do Paraná", RS: "do Rio Grande do Sul", SC: "de Santa Catarina", DF: "do Distrito Federal" });
Object.assign(UF_EM, { SP: "em São Paulo", RJ: "no Rio de Janeiro", ES: "no Espírito Santo", MG: "em Minas Gerais", PR: "no Paraná", RS: "no Rio Grande do Sul", SC: "em Santa Catarina", DF: "no Distrito Federal" });
// região de cada estado e quantos estados com municípios cada região tem (o DF não tem municípios)
const UF_REGIAO = { AC: "Norte", AM: "Norte", AP: "Norte", PA: "Norte", RO: "Norte", RR: "Norte", TO: "Norte", AL: "Nordeste", BA: "Nordeste", CE: "Nordeste", MA: "Nordeste", PB: "Nordeste", PE: "Nordeste", PI: "Nordeste", RN: "Nordeste", SE: "Nordeste", DF: "Centro-Oeste", GO: "Centro-Oeste", MT: "Centro-Oeste", MS: "Centro-Oeste", ES: "Sudeste", MG: "Sudeste", RJ: "Sudeste", SP: "Sudeste", PR: "Sul", RS: "Sul", SC: "Sul" };
const REGIAO_MUN_TOTAL = { "Nordeste": 9, "Norte": 7, "Centro-Oeste": 3, "Sudeste": 4, "Sul": 3 };
const ORDEM_REGIAO = ["Nordeste", "Norte", "Centro-Oeste", "Sudeste", "Sul"];
// resumo das regiões cobertas, ex.: "Nordeste e Norte completos; parte do Sudeste (São Paulo, Rio de Janeiro) e do Sul (Santa Catarina)"
function resumoRegioes(ufs) {
  const por = {};
  ufs.forEach((u) => { const r = UF_REGIAO[u]; if (r) (por[r] = por[r] || []).push(u); });
  const completos = [], parciais = [];
  ORDEM_REGIAO.forEach((r) => { const l = por[r]; if (!l) return;
    if (l.length >= (REGIAO_MUN_TOTAL[r] || 99)) completos.push(r);
    else parciais.push(`do ${r} (${eLista(l.map((u) => UF_NOME[u] || u))})`); });
  const c = completos.length ? `${eLista(completos)} ${completos.length > 1 ? "completos" : "completo"}` : "";
  const p = parciais.length ? `parte ${eLista(parciais)}` : "";
  return [c, p].filter(Boolean).join("; ");
}
const eLista = (l) => (l.length > 1 ? l.slice(0, -1).join(", ") + " e " + l[l.length - 1] : l[0] || "");
// esferas municipais pelo SICONFI presentes nos totais (municipios_ba, municipios_pe...)
const sicEsferas = (T) => Object.keys(T.esferas || {}).filter((k) => k.startsWith("municipios_")).map((k) => T.esferas[k]);

function valorAgora(c, t) {
  if (!c) return 0;
  const ini = dataLocal(c.inicio);
  return Math.min(c.teto || c.ja, c.ja + Math.max(0, (t - ini) / 1000) * (c.por_seg || 0));
}

// comparação entre esferas: quanto custa, por ano, uma unidade de cada uma
function comparar(T) {
  const d = T.esferas.deputados, s = T.esferas.senadores, m = T.esferas.municipios, it = [];
  if (d?.por_cadeira) it.push(`<b>1 deputado federal</b> ${curto(d.por_cadeira.valor)}/ano (${d.por_cadeira.ano})`);
  if (s?.por_cadeira) it.push(`<b>1 senador</b> ${curto(s.por_cadeira.valor)}/ano (${s.por_cadeira.ano}, sem a equipe do gabinete)`);
  if (m?.por_vereador && m?.vereadores) { const cam = (m.por_vereador.valor * m.vereadores) / m.total_municipios;
    it.push(`<b>1 câmara municipal do Ceará</b> ${curto(cam)}/ano em média (${m.por_vereador.ano}) · ${curto(m.por_vereador.valor)} por vereador`); }
  $("#comparar").innerHTML = it.length ? "Lado a lado: " + it.join(" · ") + ". Valores corrigidos pela inflação." : "";
}

// valores do ano em andamento em "valores de hoje" (IPCA), como nas barras e nos sites; o robô grava os valores da época
let FA = 1;
const hoje = (v) => (v || 0) * FA;
function fatorAno(T) {
  if (T.fator_ano) return T.fator_ano;
  const d = T.esferas?.deputados, h = (d?.historico || []).find((x) => x[0] === T.ano);
  return h && d.total_ano ? h[1] / d.total_ano : 1;   // dados antigos: total corrigido ÷ total da época
}
function contador(T) {
  // principal: Congresso Nacional; câmaras do Ceará num contador à parte (não misturar Brasil com um estado)
  const cs = ["deputados", "senadores"].map((k) => (T.contador || {})[k]).filter(Boolean);
  const cms = Object.keys(T.contador || {}).filter((k) => k.startsWith("municipios")).map((k) => T.contador[k]).filter(Boolean);
  const cm = cms.length ? cms : null;
  document.querySelectorAll(".ano").forEach((e) => (e.textContent = T.ano));
  const porSeg = hoje(cs.reduce((s, c) => s + (c.por_seg || 0), 0));
  $("#cont-rot .ano").textContent = T.ano;
  $("#cont-ritmo").innerHTML = porSeg ? `+ <b>${brl(porSeg, 2)}</b> por segundo · <b>${curto(porSeg * 86400)}</b> por dia` : "";
  const mun = T.esferas.municipios, sics = sicEsferas(T);
  $("#cont-nota").textContent = "Uma estimativa que corre em tempo real: soma o que já foi gasto e segue no ritmo do ano. Os valores são corrigidos pela inflação, para dar para comparar com outros anos.";
  if (cm && mun) {
    $("#cont-mun").hidden = false;
    $("#cont-mun-nota").textContent = `No Ceará, os gabinetes do prefeito e do vice ficam de fora desta conta: gastaram ${curto(hoje(mun.gabinetes_registrado_ano))} em ${T.ano}, mas aí dentro entram coisas como comunicação, cerimonial e outros programas.` +
      (mun.pago_ano && mun.registrado_ano > mun.pago_ano ? ` O contador sobe no ritmo do que já saiu de fato dos cofres (${curto(hoje(mun.pago_ano))}), e não do que foi só reservado no orçamento (${curto(hoje(mun.registrado_ano))}): a folha e os contratos são reservados de uma vez no começo do ano e pagos aos poucos.` : "") +
      (mun.cobertura < mun.total_municipios ? ` Ainda em coleta: ${mun.cobertura} de ${mun.total_municipios} cidades com dados de ${T.ano}.` : "") +
      (sics.length ? ` Ao todo são ${nf(1 + sics.length)} estados — o Ceará pelo Tribunal de Contas e os demais pelo Tesouro Nacional —, cobrindo ${resumoRegioes(["CE", ...sics.map((b) => b.uf)])}. Os dados do Tesouro são atualizados a cada dois meses; aqui o contador sobe no ritmo do que já foi entregue e conferido (o Tesouro não informa o que foi efetivamente pago) e não inclui os gabinetes.` : "");
    if (sics.length) $("#cont-mun-rot").innerHTML = `E com as <b>câmaras municipais de ${nf(1 + sics.length)} estados</b> (${nf(mun.total_municipios + sics.reduce((s, b) => s + b.total_municipios, 0))} cidades) em <span class="ano">${T.ano}</span>`;
  }
  const el = $("#contador");
  const ext = $("#contador-ext");
  const elM = $("#contador-mun"), extM = $("#contador-mun-ext");
  const passo = () => { const t = Date.now(), v = hoje(cs.reduce((s, c) => s + valorAgora(c, t), 0)); el.textContent = brl(v); ext.textContent = porExtenso(v);
    if (cm) { const vm = hoje(cm.reduce((s, c) => s + valorAgora(c, t), 0)); elM.textContent = brl(vm); extM.textContent = porExtenso(vm); }
    requestAnimationFrame(passo); };
  passo();
}

// nota: "descrição — fornecedor" → fornecedor em destaque, descrição embaixo (sem caixa alta)
function semCaixaAlta(t) {
  const letras = t.replace(/[^A-Za-zÀ-ÿ]/g, ""), maius = letras.replace(/[^A-ZÀ-Þ]/g, "").length;
  return letras.length > 8 && maius / letras.length > 0.6 ? t.charAt(0) + t.slice(1).toLowerCase() : t;
}
function notaTxt(oque, url) {
  const k = oque.lastIndexOf(" — "), forn = k >= 0 ? oque.slice(k + 3) : oque, desc = k >= 0 ? oque.slice(0, k).trim() : "";
  return `<a class="forn" href="${esc(url)}">${esc(forn)}</a>${desc ? `<span class="desc">${esc(semCaixaAlta(desc))}</span>` : ""}`;
}

// barrinhas de cada ano: primeiro e último ano embaixo; tocar (ou passar o mouse) numa barra mostra o ano e o valor
const BARRAS_DICA = "toque numa barra";
function barras(hist) {
  const h = (hist || []).slice(-12), mx = Math.max(...h.map((x) => x[1]), 1);
  if (!h.length) return "";
  const rot = ([a, v, completo]) => `${a}: ${curto(v)}${completo ? "" : " (até agora)"}`;
  return `<div class="barras-box"><div class="barras" role="img" aria-label="Custo por ano, corrigido pela inflação: ${esc(h.map(rot).join("; "))}">${h.map((x) =>
    `<i class="${x[2] ? "" : "parcial"}" style="height:${Math.max(4, (x[1] / mx) * 100)}%" data-r="${esc(rot(x))}"></i>`).join("")}</div>
    <div class="barras-anos" aria-hidden="true"><span>${h[0][0]}</span><span class="barras-leg">${BARRAS_DICA}</span><span>${h[h.length - 1][0]}</span></div></div>`;
}
function barrasMostra(i) {
  const box = i?.closest(".barras-box"); if (!box) return;
  box.querySelectorAll(".barras i.on").forEach((x) => x.classList.remove("on"));
  i.classList.add("on"); box.querySelector(".barras-leg").textContent = i.dataset.r;
}
document.addEventListener("click", (e) => barrasMostra(e.target.closest?.(".barras i")));
document.addEventListener("mouseover", (e) => barrasMostra(e.target.closest?.(".barras i")));

// soma, ano a ano, dois históricos [ano, valor, completo] (só os anos que os dois têm)
// soma as séries por ano; só ficam os anos presentes em todas
function somaHist(a, ...outras) {
  return outras.reduce((acc, b) => { const mb = new Map((b || []).map((h) => [h[0], h]));
    return acc.filter((h) => mb.has(h[0])).map(([ano, v, c]) => [ano, v + mb.get(ano)[1], c && mb.get(ano)[2]]); }, a || []);
}
// "Quem não prestou contas": prefeituras e câmaras que não enviaram as contas ou cujos números não fecham
const GRUPOS_PEND = [["nao_enviou", "Não enviaram as contas", "var(--pend-verm, #c4161c)", "v"],
  ["nao_fecha", "Os números não fecham", "#D69A32", "a"], ["anterior", "Anos anteriores", "#5B7189", "c"]];
let PEND_UF = "";
const PEND_ABERTO = new Set();   // grupos da lista "Quem não prestou contas" abertos com "mostrar mais"
function pendencias(T) {
  const P = T.pendencias, el = $("#pendencias");
  if (!el) return;
  const rcP = el.closest("details.recolhe");
  if (!P?.itens?.length) { el.hidden = true; if (rcP) rcP.hidden = true; return; }
  el.hidden = false; if (rcP) rcP.hidden = false;
  const n = (uf) => P.itens.filter((i) => !uf || i.uf === uf).reduce((s, i) => s + i.cidades.length, 0);
  const ufs = [...new Set(P.itens.map((i) => i.uf))], NOME = { ...UF_NOME, ...(P.nomes || {}) };
  const abas = [["", "Todos"], ...ufs.map((u) => [u, NOME[u] || u])].map(([u, r]) => `<button type="button" class="aba${PEND_UF === u ? " on" : ""}" data-pend-uf="${u}">${r} (${nf(n(u))})</button>`).join("");
  const LIM = 5;   // por grupo, mostra as primeiras; o resto abre no "mostrar mais"
  const grupos = GRUPOS_PEND.map(([g, tit, cor, cls]) => {
    const its = P.itens.filter((i) => i.grupo === g && (!PEND_UF || i.uf === PEND_UF));
    if (!its.length) return "";
    const aberto = PEND_ABERTO.has(g), vis = aberto ? its : its.slice(0, LIM), resto = its.length - vis.length;
    return `<div class="grupo"><div class="g-tit"><span class="bola" style="background:${cor}"></span>${tit}<span class="q num">${nf(its.reduce((s, i) => s + i.cidades.length, 0))}</span></div><ul>${
      vis.map((i) => `<li><span class="uf">${esc(i.uf)}</span><span class="cid">${esc(i.cidades.join(" · "))}<small>${esc(i.desc)}</small></span><span class="st ${cls}">${esc(i.etq)}</span></li>`).join("")}</ul>${
      resto > 0 ? `<button type="button" class="pend-mais" data-pend-mais="${g}">mostrar mais ${nf(resto)} ↓</button>` : ""}</div>`;
  }).join("");
  el.innerHTML = `<div class="p-cab"><h3>Quem não prestou contas em ${P.ano}</h3><p>Cidades que não enviaram as contas ao tribunal de contas ou ao Tesouro, ou cujos números não fecham. A obrigação de informar é de cada prefeitura e câmara.</p></div>
    <div class="abas">${abas}</div><div class="grupos">${grupos}</div>
    <div class="p-rod">Atualizado todo dia pelos robôs · fontes: Tribunal de Contas do Ceará e Tesouro Nacional · lista completa, ano a ano: ${ufs.map((u) => `<a href="${SITES.mun}${u === "CE" ? "#camaras" : `?uf=${u.toLowerCase()}#metodo`}">${NOME[u] || u}</a>`).join(" · ")} · nota de cada cidade: <a href="https://quantocustaum.com/indice/?aba=cidades">Índice de Governança</a></div>`;
  el.querySelectorAll("[data-pend-uf]").forEach((b) => (b.onclick = () => { PEND_UF = b.dataset.pendUf; PEND_ABERTO.clear(); pendencias(T); }));
  el.querySelectorAll("[data-pend-mais]").forEach((b) => (b.onclick = () => { PEND_ABERTO.add(b.dataset.pendMais); pendencias(T); }));
}
function cartao(id, x, T) {
  const e = ESF[id];
  if (!x) return `<article class="cartao" style="--c:${e.cor}"><div class="k">${e.k}</div><h3>${e.nome}</h3><p class="sub">Dados indisponíveis no momento.</p></article>`;
  let quem, inds, aviso = "", avisoDiv = "", partes = "", avisoBa = "", valorRot = `em ${x.ano}`, tag = e.tag;
  if (id === "deputados") {
    quem = `${nf(x.cadeiras)} deputados · desde ${x.desde}`;
    inds = [[`por deputado, por ano (${x.por_cadeira?.ano ?? "—"})`, x.por_cadeira ? curto(x.por_cadeira.valor) : "—"],
            [`faltas no Plenário em ${x.ano}`, x.faltas_plenario != null ? pct(x.faltas_plenario) : "—"]];
  } else if (id === "senadores") {
    quem = `${nf(x.cadeiras)} senadores · desde ${x.desde}`;
    inds = [[`cota parlamentar em ${x.ano}`, curto(hoje(x.cota_ano))], ["maior cota do ano", x.maior_cota ? `${curto(hoje(x.maior_cota.valor))}` : "—"]];
    if (x.maior_cota) inds[1][0] = `maior cota do ano · ${esc(x.maior_cota.nome)}`;
  } else {
    const comp = x.anos_completos || [], sics = sicEsferas(T), N = (b) => UF_NOME[b.uf] || b.uf;
    const nMun = x.total_municipios + sics.reduce((s, b) => s + (b.total_municipios || 0), 0), nVer = (x.vereadores || 0) + sics.reduce((s, b) => s + (b.vereadores || 0), 0);
    quem = `${nf(nMun)} municípios${sics.length ? ` de ${nf(1 + sics.length)} estados` : ""}${nVer ? ` · ${nf(nVer)} vereadores` : ""}`;
    tag = sics.length <= 2 ? eLista(["Ceará", ...sics.map(N)]) : `${nf(1 + sics.length)} estados`;
    valorRot = `o que as câmaras municipais separaram para gastar em ${x.ano}, já corrigido pela inflação`;
    // média por vereador de todos os estados (câmara ÷ vereadores), em vez de um quadro por estado
    const comVer = [x, ...sics].filter((e) => e.por_vereador && e.vereadores);
    const mediaVer = comVer.length ? comVer.reduce((s, e) => s + e.por_vereador.valor * e.vereadores, 0) / comVer.reduce((s, e) => s + e.vereadores, 0) : null;
    inds = [[`quanto cada vereador custa por ano, em média (o gasto da câmara dividido pelo número de vereadores)`, mediaVer ? curto(mediaVer) : "—"],
            [`gasto dos gabinetes do prefeito e do vice no Ceará em ${x.ano} (não entra no total acima; por enquanto só o Ceará tem esse dado)`, curto(hoje(x.gabinetes_registrado_ano))]];
    const ate = (b) => b.bimestre && b.bimestre < 6 ? `, até ${["", "fev", "abr", "jun", "ago", "out", "dez"][b.bimestre]}` : "";
    // a lista por estado (nomes + valores) foi retirada do cartão para deixá-lo limpo; o detalhe por estado fica na página das cidades
    const bm = sics.map((b) => b.bimestre).filter((v) => v && v < 6);
    if (sics.length) avisoBa = `<p class="aviso">${eLista(sics.map(N))}: os dados vêm do Tesouro Nacional e trazem só o total de cada câmara — ainda não dá para ver gasto por gasto, nem os gabinetes (isso fica ${sics.length > 1 ? "nos tribunais de contas desses estados, que o robô ainda não lê" : "no tribunal de contas desse estado, que o robô ainda não lê"}).${bm.length ? ` O valor de ${x.ano} já fica perto do ano inteiro, porque as câmaras reservam a folha e os contratos do ano logo no começo.` : ""}</p>`;
    const dv = x.divergencias || {}, tit = (n) => String(n || "").toLowerCase().replace(/(^|\s)(\p{L})/gu, (m) => m.toUpperCase());
    const sb = (dv.sem_balancete || []).map(([n]) => tit(n)), df = (dv.diferenca || []).map(([n]) => tit(n));
    const P = T.pendencias;
    if (P?.total) avisoDiv = `<a class="chamada-pend" href="#pendencias"><span class="n num">${nf(P.total)}</span><span>prefeituras e câmaras com contas faltando ou que não fecham em ${P.ano}. <b>Veja a lista ↓</b></span></a>`;
    else if (sb.length || df.length) avisoDiv = `<p class="aviso diverg">${sb.length ? `<b>Sem o balanço enviado ao Tribunal de Contas do Ceará em ${x.ano}:</b> câmara${sb.length > 1 ? "s" : ""} de ${esc(sb.join(", "))} (valor calculado somando as notas). ` : ""}${df.length ? `<b>As notas e o balanço não batem:</b> ${esc(df.join(", "))}. ` : ""}<a href="${x.url}#camaras">ver detalhes</a></p>`;
    const fal = Object.entries(x.faltam || {}).filter(([, l]) => l.length);
    if (x.em_coleta && !P?.total) aviso = `<p class="aviso">${x.cobertura < x.total_municipios ? `Ceará: ${nf(x.cobertura)} de ${nf(x.total_municipios)} cidades têm dados de ${x.ano}. ` : ""}${fal.length
      ? `Ceará, sem dados no TCE-CE: ${fal.map(([a, l]) => `${a} (${esc(l.map(tit).join(", "))})`).join("; ")}; o robô procura de novo todos os dias. ${comp.length ? `Por isso a série com todas as cidades começa em ${comp[0]}.` : ""}`
      : comp.length ? `Série completa: ${comp[0]}–${comp[comp.length - 1]}.` : ""}</p>`;
  }
  // municípios: o valor JÁ REGISTRADO (o mesmo do mapa); o estimado fica só no contador
  const sicM = id === "municipios" ? sicEsferas(T) : [];
  // informativo: do empenhado, quanto já foi efetivamente pago (Ceará) ou liquidado (SICONFI)
  const pagoLiq = id === "municipios" && x.cobertura ? hoje((x.pago_ano || 0) + sicM.reduce((s, b) => s + (b.liquidado_ano || 0), 0)) : 0;
  const valor = id === "municipios" ? (x.cobertura ? curto(hoje((x.registrado_ano ?? x.total_ano) + sicM.reduce((s, b) => s + (b.registrado_ano || 0), 0))) : "—") : curto((x.historico || []).find((h) => h[0] === x.ano)?.[1] ?? x.total_ano);   // deputados/senadores: o mesmo valor da barra e do site (valores de hoje)
  const hist = sicM.length ? somaHist(x.historico, ...sicM.map((b) => b.historico)) : x.historico;
  return `<article class="cartao" style="--c:${e.cor}">
    <div class="k"><span>${e.k}</span>${tag ? `<span class="tag">${tag}</span>` : ""}</div>
    <h3>${e.nome}</h3><p class="quem">${quem}</p>
    <div class="valor"><b class="num">${valor}</b><span>${valorRot}${x.meses && x.meses < 12 ? " (até agora)" : ""}</span></div>
    ${pagoLiq ? `<p class="valor-sub">desse valor, <b class="num">${curto(pagoLiq)}</b> já saíram de fato dos cofres</p>` : ""}
    ${partes}${barras(hist)}
    ${aviso}${avisoBa}${avisoDiv}
    <div class="inds">${inds.map(([r, v]) => `<div class="ind"><small>${r}</small><b class="num">${v}</b></div>`).join("")}</div>
    <a class="ir" href="${esc(x.url)}"><span>${e.ir}</span><span aria-hidden="true">→</span></a>
  </article>`;
}

let DAVA_PCT = null;
function dava(T) {
  const D = T.dava, R = window.REFERENCIAS;
  const rcV = $("#dava").closest("details.recolhe");
  if (!D || !R) { $("#dava").hidden = true; if (rcV) rcV.hidden = true; return; }
  if (rcV) rcV.hidden = false;
  const p = DAVA_PCT ?? D.percentual, exc = D.base * p;
  const n = (x) => (x >= 10 ? nf(Math.floor(x)) : x >= 1 ? nf(x, 1) : x >= 0.75 ? "quase 1" : nf(x, 1));
  $("#dava-valor").textContent = curto(exc);
  $("#dava-pct-rot").textContent = nf(p * 100) + "%";
  $("#dava-txt").textContent = `${nf(p * 100)}% do que deputados e senadores gastaram em ${D.ano} com transporte, alimentação, hospedagem e divulgação do mandato (${curto(D.base)}) daria para:`;
  const it = Object.fromEntries(R.itens.map((x) => [x.id, x]));
  // singular até "1,9" ("quase 1 hospital", "1,4 hospital"); plural a partir de 2
  const cards = [
    ["escola", "escola de tempo integral funcionando 1 ano", "escolas de tempo integral funcionando 1 ano"],
    ["ubs", "UBS construída e funcionando 1 ano", "UBS construídas e funcionando 1 ano"],
    ["hospital", "hospital de 100 leitos, construído e funcionando 1 ano", "hospitais de 100 leitos, construídos e funcionando 1 ano"],
  ].filter(([id]) => it[id]).map(([id, um, varios]) => { const q = exc / (it[id].construcao + it[id].ano_funcionando); return [n(q), q >= 2 ? varios : um]; });
  cards.push([nf(exc / R.bolsa_familia.por_familia_ano / 1000, 1) + " mil", "famílias a mais no Bolsa Família"]);
  $("#dava-itens").innerHTML = cards.map(([v, r]) => `<div class="dava-item"><b class="num">${v}</b><span>${r}</span></div>`).join("");
}

// ---------------------------------------------------------------- mapa por estado
const SITES = {
  dep: "https://quantocustaum.com/quanto-custa-deputados/",
  sen: "https://quantocustaum.com/quanto-custa-senadores/",
  mun: "https://quantocustaum.com/quanto-custa-municipios/",
};
const UF_ROT = { AC: [58, 228], AL: [626, 240, 583, 233], AP: [336, 62], AM: [150, 150], BA: [500, 290], CE: [538, 160], DF: [446, 318, 409, 330],
  ES: [556, 404, 520, 392], GO: [370, 352], MA: [446, 168], MT: [282, 282], MS: [302, 412], MG: [452, 374], PA: [330, 140], PB: [626, 192, 590, 193],
  PR: [352, 478], PE: [626, 216, 572, 213], PI: [482, 196], RJ: [520, 452, 492, 433], RN: [626, 168, 585, 174], RS: [314, 584], RO: [168, 254],
  RR: [188, 56], SC: [364, 530], SP: [400, 446], SE: [626, 264, 573, 247], TO: [402, 228] };
const ESTADO = { sel: "CE", dados: null };

function desenharMapa() {
  const M = window.MAPA_BR, D = ESTADO.dados; if (!M || !D) return;
  const ufs = Object.keys(M.ufs), val = Object.fromEntries(ufs.map((u) => [u, hoje(D.ufs[u]?.por_mes)]));
  const vs = Object.values(val).filter((v) => v > 0), mn = Math.min(...vs), mx = Math.max(...vs);
  $("#mapa").innerHTML = `<svg viewBox="${M.viewBox}" role="img" aria-label="Mapa do Brasil por estado">${ufs.map((u) => {
      const t = val[u] && mx > mn ? (val[u] - mn) / (mx - mn) : 0.3, c = [222 - 150 * t, 235 - 110 * t, 247 - 60 * t].map(Math.round);
      return `<path d="${M.ufs[u][1]}" data-uf="${u}" tabindex="0" class="${u === ESTADO.sel ? "sel" : ""}" style="fill:rgb(${c})"><title>${M.ufs[u][0]}${val[u] ? " · " + brl(val[u]) + " por político, por mês" : ""}</title></path>`; }).join("")}
    ${ufs.map((u) => { const p = UF_ROT[u]; return p.length > 2 ? `<line x1="${p[0] - 6}" y1="${p[1] - 4}" x2="${p[2]}" y2="${p[3]}" class="uf-linha"/>` : ""; }).join("")}
    ${ufs.map((u) => { const p = UF_ROT[u], t = val[u] && mx > mn ? (val[u] - mn) / (mx - mn) : 0.3;
      return `<text x="${p[0]}" y="${p[1]}" data-uf="${u}" class="uf-rot${p.length > 2 ? " fora" : (u === ESTADO.sel || t > 0.62 ? " claro" : "")}${u === ESTADO.sel ? " sel" : ""}">${u}</text>`; }).join("")}</svg>
    <p class="mapa-leg">Mais claro: ${brl(mn)} · mais escuro: ${brl(mx)} por político federal, por mês (diferença de ${nf((mx / mn - 1) * 100)}%). Deputados incluem a equipe do gabinete; senadores ainda não (o Senado não publica esse valor), por isso estados com mais senadores proporcionalmente aparecem mais claros.</p>`;
}

function painelUF() {
  const u = ESTADO.sel, x = ESTADO.dados?.ufs[u], M = window.MAPA_BR; if (!x || !M) return;
  const ano = ESTADO.dados.ano;
  const linha = (tag, cor, txt, v, cls = "") => `<tr><td>${tag ? `<span class="t" style="--c:${cor}">${tag}</span>` : ""}${txt}</td><td class="v ${cls}">${v}</td></tr>`;
  let rows = linha("DEP", "var(--dep)", `${nf(x.dep.n)} deputados federais`, curto(hoje(x.dep.custo))) +
             linha("SEN", "var(--sen)", x.sen.n > 3 ? `3 senadores <small class="sub">(${nf(x.sen.n)} passaram pelo cargo em ${ano}, contando suplentes que assumiram)</small>` : `${nf(x.sen.n)} senadores`, curto(hoje(x.sen.custo)));
  if (x.mun) {
    const m = x.mun, completo = m.com_dados >= m.total;
    rows += linha("MUN", "var(--mun)", `${nf(m.total)} câmaras municipais${completo ? "" : ` <small class="sub">(${m.fonte === "SICONFI" ? `${nf(m.com_dados)} de ${nf(m.total)} enviaram ao Tesouro` : `em coleta: ${nf(m.com_dados)} de ${nf(m.total)}`})</small>`}`, m.com_dados ? curto(hoje(m.custo)) : "—");
    if (m.gabinetes) rows += linha("", "", `Gabinetes do prefeito e do vice <small class="sub">(órgão inteiro, fora do custo dos políticos)</small>`, curto(hoje(m.gabinetes)));
    if (m.emendas != null) rows += linha("", "", "Emendas recebidas pelos municípios", m.com_dados ? curto(hoje(m.emendas)) : "—");
    if (m.fonte === "SICONFI") rows += linha("", "", `<span class="sub">Dados do Tesouro Nacional: ainda sem os gabinetes e as emendas deste estado.</span>`, "");
    if (x.por_habitante) rows += linha("", "", "Por habitante, no ano", brl(hoje(x.por_habitante), 2), "vermelho");
  } else {
    rows += linha("", "", `<span class="sub">Prefeitos e vereadores deste estado ainda não estão no projeto (por enquanto, ${eLista(Object.entries(ESTADO.dados.ufs).filter(([, v]) => v.mun).map(([u]) => UF_NOME[u] || u))}).</span>`, "");
  }
  rows += linha("", "", "Custo médio por político federal, por mês", x.por_mes ? brl(hoje(x.por_mes)) : "—");
  $("#uf-painel").innerHTML = `<div class="uf-cab"><small>Estado selecionado · ${ano} até agora · corrigido pela inflação</small><h3>${esc(M.ufs[u][0])}</h3></div>
    <table class="uf-linhas"><tbody>${rows}</tbody></table>
    <div class="uf-links"><a href="${SITES.dep}?uf=${u}&pag=deputados">Deputados de ${u} →</a><a class="sec2" href="${SITES.sen}?uf=${u}#senadores">Senadores de ${u} →</a>${x.mun ? `<a class="sec2" href="${SITES.mun}${u === "CE" ? "" : "?uf=" + u.toLowerCase()}">Cidades ${UF_DO[u] || u} →</a>` : ""}</div>`;
}

async function iniciarEstados() {
  try { const r = await fetch("dados/estados.json", { cache: "no-cache" }); if (!r.ok) throw 0; ESTADO.dados = await r.json(); }
  catch { $("#estados").hidden = true; return; }
  document.querySelectorAll(".ano-mapa").forEach((e) => (e.textContent = ESTADO.dados.ano));
  desenharMapa(); painelUF();
  const escolher = (u) => { if (!u || !ESTADO.dados.ufs[u]) return; ESTADO.sel = u; desenharMapa(); painelUF(); };
  $("#mapa").addEventListener("click", (e) => escolher(e.target.closest("[data-uf]")?.dataset.uf));
  $("#mapa").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolher(e.target.dataset?.uf); } });
}

// ---------------------------------------------------------------- destaques (fase 3)
const COR_ESF = { DEP: "var(--dep)", SEN: "var(--sen)", MUN: "var(--mun)" };
const dataCurta = (iso) => (iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) : "");
const fmtCnpj = (c) => c.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, "$1.$2.$3/$4-$5");
let DEST = null;
async function carregarDestaques() {
  if (DEST) return DEST;
  try { const r = await fetch("dados/destaques.json", { cache: "no-cache" }); DEST = r.ok ? await r.json() : {}; } catch { DEST = {}; }
  return DEST;
}
async function iniciarDestaques() {
  const D = await carregarDestaques();
  if (!D.ano) { $("#destaques").hidden = true; return; }
  const ns = D.notas_semana || [];
  $("#top-notas").innerHTML = ns.length ? ns.map(([e, v, oque, quem, onde, data, url, qtd]) =>
    `<li><span class="o">${notaTxt(oque, url)}<span class="q"><span class="etq" style="--c:${COR_ESF[e]}">${e}</span>${esc(quem)} · ${esc(onde)}${data ? " · " + dataCurta(data) : ""}${qtd > 1 ? ` · <b>${qtd} notas iguais</b> de ${brl(v / qtd, 2)}` : ""}</span></span><span class="v num">${brl(v, 2)}</span></li>`).join("")
    : `<li class="sub">Sem notas publicadas nos últimos dias.</li>`;
  const J = D.janelas || {}, rot = { deputados: "deputados", senadores: "senadores", municipios: "municípios" };
  const jt = Object.entries(J).map(([k, [a, b]]) => `${rot[k]} de ${dataCurta(a)} a ${dataCurta(b)}`);
  if (jt.length) $("#top-notas-sub").textContent = `as maiores notas emitidas na última semana com dados publicados · ${jt.join(" · ")}`;
  const ms = D.multi_esfera || [];
  $("#multi").innerHTML = ms.length ? ms.slice(0, 5).map(([raiz, nome, c14, tot, dep, sen, mun, filiais]) => {
    const q = [dep[0] ? `<span class="etq" style="--c:var(--dep)">DEP</span>${pl(dep[1], "deputado", "deputados")}` : "",
               sen[0] ? `<span class="etq" style="--c:var(--sen)">SEN</span>${pl(sen[1], "senador", "senadores")}` : "",
               mun[0] ? `<span class="etq" style="--c:var(--mun)">MUN</span>${pl(mun[1], "prefeitura", "prefeituras")}${mun[2] ? ` · ${pl(mun[2], "câmara", "câmaras")}` : ""}` : ""].filter(Boolean).join(" · ");
    return `<li><span class="o"><button class="link" data-cnpj="${c14}">${esc(nome)}</button><span class="q">${q}${filiais > 1 ? ` · ${nf(filiais)} CNPJs (matriz e filiais)` : ""}</span></span><span class="v num">${curto(tot)}</span></li>`; }).join("")
    : `<li class="sub">Nenhuma empresa paga por mais de uma esfera em ${D.ano} até agora.</li>`;
}

// ficha rápida de uma empresa (índice de CNPJ do Mensageiro)
const GRUPOS = {};
async function cnpjGrupo(pref) {
  if (!GRUPOS[pref]) GRUPOS[pref] = fetch(`dados/cnpj/${pref}.json`, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  return GRUPOS[pref];
}
async function abrirEmpresa(c14) {
  const g = await cnpjGrupo(c14.slice(0, 2)), x = g[c14], ano = (await carregarDestaques()).ano || "";
  const corpo = $("#empresa-corpo");
  if (!x) { corpo.innerHTML = `<h3>${fmtCnpj(c14)}</h3><p class="sub">Este CNPJ não recebeu da cota de deputados e senadores nem das prefeituras do Ceará em ${ano}.</p>`; }
  else {
    const [nome, dep, sen, mun, cidades, nCid] = x;
    const linha = (etq, cor, txt, v, lk) => `<tr><td><span class="etq" style="--c:${cor}">${etq}</span>${txt}${v && lk ? `<a href="${lk}">ver notas →</a>` : ""}</td><td class="v">${v ? brl(v, 2) : "—"}</td></tr>`;
    corpo.innerHTML = `<p class="sub">Empresa · ${ano}</p><h3>${esc(nome)}</h3><p class="sub">CNPJ ${fmtCnpj(c14)}</p>
      <table><tbody>
      ${linha("DEP", "var(--dep)", "Cota dos deputados federais", dep, `${SITES.dep}?ano=${ano}#forn-${c14}`)}
      ${linha("SEN", "var(--sen)", "Cota dos senadores", sen, `${SITES.sen}?ano=${ano}#forn-${c14}`)}
      ${linha("MUN", "var(--mun)", `Prefeituras do Ceará${nCid ? ` (${pl(nCid, "cidade", "cidades")})` : ""}`, mun, "")}
      ${cidades.map(([sim, cid, v]) => `<tr><td style="padding-left:18px"><a href="${SITES.mun}#municipio/${sim}" style="margin:0">${esc(cid)}</a></td><td class="v">${brl(v, 2)}</td></tr>`).join("")}
      </tbody></table>
      <p class="sub">Valores de ${ano} até agora, como publicados. O cadastro da empresa na Receita Federal (sócios, abertura, situação) está na ficha do fornecedor nos sites de deputados e senadores.</p>`;
  }
  $("#empresa").showModal();
}

// ---------------------------------------------------------------- busca
const TIPOS = { E: ["EMPRESA", "#5B6B7E"], D: ["DEP", "var(--dep)"], S: ["SEN", "var(--sen)"], P: ["PREF", "var(--mun)"], V: ["VER", "var(--mun)"], C: ["CIDADE", "#5B6B7E"] };
const ORDEM = { D: 0, S: 1, C: 2, P: 3, V: 4, E: 5 };
const norm = (s) => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
let BUSCA = null;
async function carregarBusca() {
  if (BUSCA) return BUSCA;
  try { const r = await fetch("dados/busca.json", { cache: "no-cache" }); BUSCA = (await r.json()).map((x) => [...x, norm(x[1] + " " + x[2])]); }
  catch { BUSCA = []; }
  // empresas: as maiores do ano (busca por nome); por CNPJ, a busca usa o índice completo
  const D = await carregarDestaques();
  (D.empresas || []).forEach(([c, nome]) => BUSCA.push(["E", nome, fmtCnpj(c), c, norm(nome + " " + c)]));
  return BUSCA;
}
function link(x) {
  if (x[0] === "E") return "#";
  if (x[0] === "D") return `${SITES.dep}?ano=total#dep-${x[3]}`;
  if (x[0] === "S") return `${SITES.sen}?ano=${x[4]}#sen-${x[3]}`;
  return `${SITES.mun}#municipio/${x[3]}`;
}
async function buscar() {
  const q = norm($("#busca-q").value.trim()), ul = $("#busca-lista");
  if (q.length < 2) { ul.hidden = true; return []; }
  const dig = q.replace(/\D/g, "");
  if (dig.length >= 8 && dig.length >= q.replace(/[\s./-]/g, "").length - 1) {          // CNPJ
    const g = await cnpjGrupo(dig.slice(0, 2));
    const r = Object.entries(g).filter(([c]) => c.startsWith(dig)).slice(0, 12).map(([c, x]) => ["E", x[0], fmtCnpj(c), c]);
    ul.innerHTML = r.length ? r.map((x, i) => `<li><a href="#" data-cnpj="${x[3]}" class="${i ? "" : "ativo"}"><span class="t" style="--c:#5B6B7E">CNPJ</span><span>${esc(x[1])}<small>${x[2]}</small></span></a></li>`).join("")
      : `<li class="vazio">Nenhum pagamento a este CNPJ em ${(await carregarDestaques()).ano || "este ano"} nas três esferas.</li>`;
    ul.hidden = false;
    return r;
  }
  const L = await carregarBusca(), ps = q.split(/\s+/);
  const nomeN = (x) => x[x.length - 1];
  const r = L.filter((x) => ps.every((p) => nomeN(x).includes(p)))
    .sort((a, b) => (norm(b[1]).startsWith(q) - norm(a[1]).startsWith(q)) || ORDEM[a[0]] - ORDEM[b[0]] || (a[2].startsWith("vice") - b[2].startsWith("vice")) || a[1].localeCompare(b[1])).slice(0, 12);
  ul.innerHTML = r.length ? r.map((x, i) => { const [t, c] = TIPOS[x[0]];
      return `<li><a href="${link(x)}"${x[0] === "E" ? ` data-cnpj="${x[3]}"` : ""} class="${i ? "" : "ativo"}"><span class="t" style="--c:${c}">${t}</span><span>${esc(x[1])}<small>${esc(x[2])}</small></span></a></li>`; }).join("")
    : `<li class="vazio">Nada encontrado. Tente o nome de urna ou o nome da cidade.</li>`;
  ul.hidden = false;
  return r;
}

function divida(T) {
  const D = T.divida, sec = $("#divida-hub");
  if (!sec) return;
  const rcD = sec.closest("details.recolhe");
  if (!D || !D.com_divida) { sec.hidden = true; if (rcD) rcD.hidden = true; return; }
  sec.hidden = false; if (rcD) rcD.hidden = false;
  $("#divida-kpis").innerHTML = [
    [curto(D.total_dcl), "devidos pelas prefeituras", `dívida líquida somada · ${nf(D.com_divida)} cidades de ${D.estados} estado${D.estados > 1 ? "s" : ""}`],
    [nf(D.acima), D.acima === 1 ? "prefeitura acima do teto legal" : "prefeituras acima do teto legal", "devem mais de 120% da receita de um ano"],
    [nf(D.em_alerta), "em alerta", "perto do teto (108% da receita ou mais)"],
  ].map(([v, r, o]) => `<div class="d-ind"><b class="num">${v}</b><span class="d-r">${esc(r)}</span><span class="d-o">${esc(o)}</span></div>`).join("");
  $("#divida-rod").innerHTML = `Dívida consolidada líquida (o que a prefeitura deve a longo prazo, menos o dinheiro em caixa), do <b>RGF</b> entregue ao Tesouro Nacional (SICONFI). Os estados entram à medida que o robô coleta. <a class="saiba-mais" href="${SITES.mun}#divida">Ver a dívida de cada prefeitura, o ranking e os limites legais →</a>`;
}

async function iniciar() {
  let T;
  try {
    const r = await fetch("dados/totais_hub.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    T = await r.json();
  } catch {
    $("#contador").textContent = "—";
    $("#cont-nota").textContent = "Os totais ainda estão sendo preparados pelo robô. Volte em alguns minutos.";
    $("#cartoes").innerHTML = Object.keys(ESF).map((k) => cartao(k, null)).join("");
    return;
  }
  FA = fatorAno(T);
  contador(T);
  comparar(T);
  const sl = $("#dava-pct"); if (sl) { if (T.dava) sl.value = Math.round(T.dava.percentual * 100); sl.oninput = () => { DAVA_PCT = sl.value / 100; dava(T); }; }
  $("#cartoes").innerHTML = ["deputados", "senadores", "municipios"].map((k) => cartao(k, T.esferas[k], T)).join("");
  pendencias(T);
  divida(T);
  dava(T);
  const at = Object.entries(T.esferas).map(([k, v]) => v.atualizado_em ? `${ESF[k]?.nome || (k.startsWith("municipios_") ? `Prefeituras ${UF_DO[v.uf] || v.uf}` : k)}: ${new Date(v.atualizado_em).toLocaleString("pt-BR")}` : "").filter(Boolean);
  $("#atualizacao").textContent = `Totais reunidos em ${new Date(T.gerado_em).toLocaleString("pt-BR")}. Última atualização de cada site — ${at.join(" · ")}.`;
}

$("#busca-q").addEventListener("input", buscar);
$("#busca-q").addEventListener("focus", () => { carregarBusca(); if ($("#busca-q").value.trim().length >= 2) buscar(); });
$("#busca").addEventListener("submit", async (e) => { e.preventDefault(); const ativo = document.querySelector("#busca-lista a.ativo");
  if (ativo) { ativo.click(); return; }
  const r = await buscar(); if (r.length) document.querySelector("#busca-lista a")?.click(); });
document.addEventListener("click", (e) => {
  const c = e.target.closest("[data-cnpj]"); if (!c) return;
  e.preventDefault(); $("#busca-lista").hidden = true; abrirEmpresa(c.dataset.cnpj);
});
$("#empresa-fechar").onclick = () => $("#empresa").close();
$("#empresa").addEventListener("click", (e) => { if (e.target.id === "empresa") $("#empresa").close(); });
document.addEventListener("click", (e) => { if (!e.target.closest("#busca")) $("#busca-lista").hidden = true; });
$("#busca-q").addEventListener("keydown", (e) => {
  const as = [...document.querySelectorAll("#busca-lista a")]; if (!as.length || !["ArrowDown", "ArrowUp"].includes(e.key)) return;
  e.preventDefault(); let i = as.findIndex((a) => a.classList.contains("ativo")); as[i]?.classList.remove("ativo");
  i = (i + (e.key === "ArrowDown" ? 1 : -1) + as.length) % as.length; as[i].classList.add("ativo"); as[i].scrollIntoView({ block: "nearest" });
});
iniciar();
iniciarEstados();
iniciarDestaques();
})();


// "Como calculamos" fica recolhido; abre sozinho quando se chega por #metodo (menu "Metodologia" ou link)
(function () {
  const box = document.getElementById("metodo-box"); if (!box) return;
  const abrir = () => { if (location.hash === "#metodo") box.open = true; };
  abrir(); window.addEventListener("hashchange", abrir);
  document.addEventListener("click", (e) => { const a = e.target.closest && e.target.closest('a[href$="#metodo"]');
    if (a && a.getAttribute("href").replace(/^.*#/, "#") === "#metodo" && a.pathname === location.pathname) box.open = true; });
})();
