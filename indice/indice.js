/* Índice de Transparência e Governança Pública — lê dados/indice.json (gerado pelo robo/indice.py) */
"use strict";
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nf = (v, d = 0) => (v || 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const norm = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const COR = { boa: "#23966B", regular: "#D69A32", ruim: "#c4161c", sem: "#B8C3CF" };
const FX = { boa: "boa", regular: "regular", ruim: "ruim", sem: "sem nota" };
let NOME_UF = { CE: "Ceará", BA: "Bahia" };
const SITE = "https://quantocustaum.com/";
const S = { d: null, aba: "assembleias", uf: "", busca: "", ordem: "pior", limite: 50, sel: null };

const barra = (n, f) => `<div class="ix-barra"><i style="width:${n ?? 0}%;background:${COR[f]}"></i></div>`;
const legenda = () => `<div class="ix-leg"><span><i style="background:${COR.boa}"></i>Boa (80 a 100)</span><span><i style="background:${COR.regular}"></i>Regular (50 a 79)</span><span><i style="background:${COR.ruim}"></i>Ruim (menos de 50)</span>${S.aba === "assembleias" ? `<span><i style="background:${COR.sem}"></i>Ainda sem nota</span>` : ""}</div>`;
const circ = (n, f) => `<div class="ix-circ" style="background:conic-gradient(${COR[f]} 0 ${n}%,rgba(255,255,255,.15) ${n}% 100%)"><span>${n ?? "—"}</span></div>`;
const dataBR = (s) => { const [a, m, d] = String(s).slice(0, 10).split("-"); return `${d}/${m}/${a}`; };

// ------------------------------------------------------------------ Assembleias
function listaAssembleias() {
  const A = S.d.assembleias;
  const linhas = A.avaliadas.map((a, i) => `<tr data-id="${a.id}" class="${S.sel === a.id ? "ativo" : ""}" tabindex="0"><td class="ix-pos">${i + 1}</td>
    <td class="ix-org"><b>${esc(a.sigla)}</b><small>${esc(a.nome)}</small></td>
    <td><div class="ix-nota">${barra(a.nota, a.faixa)}<span class="ix-num">${a.nota ?? "—"}</span></div></td>
    <td class="ix-col-fx"><span class="ix-fx ${a.faixa}">${FX[a.faixa]}</span></td></tr>`).join("");
  const sem = A.sem_nota.map((g) => `<div class="ix-sn"><b>${esc(g.titulo)}:</b> ${esc(g.orgaos.join(" · "))}<p>${esc(g.explica)}</p></div>`).join("");
  return `<div class="ix-cab"><h2>Assembleias Legislativas</h2><span>toque numa linha para ver a ficha</span></div>${legenda()}
    <table><thead><tr><th>#</th><th>Órgão</th><th>Nota</th><th class="ix-col-fx">Faixa</th></tr></thead><tbody>${linhas}</tbody></table>
    <div class="ix-semnota"><h3>Ainda sem nota</h3>${sem}</div>`;
}

function fichaAssembleia(id) {
  const a = S.d.assembleias.avaliadas.find((x) => x.id === id) || S.d.assembleias.avaliadas[0];
  if (!a) return "";
  const P = Object.fromEntries(S.d.pesos.assembleias.map(([c, nome, peso, txt]) => [c, { nome, peso, txt }]));
  const crit = a.criterios.map(([c, p, peso]) => {
    const f = p == null ? "sem" : p / peso >= 0.8 ? "boa" : p / peso >= 0.5 ? "regular" : "ruim";
    return `<div class="ix-cr"><span>${esc(P[c].nome)} <span class="peso">· peso ${peso}</span></span>${barra(p == null ? 0 : (100 * p) / peso, f)}<span class="v">${p == null ? "fora" : `${p}/${peso}`}</span></div>`;
  }).join("");
  const tag = (c, p, peso) => p == null ? ["fora", "fora da conta"] : p >= peso ? ["bom", "bom"] : p / peso >= 0.5 ? ["atencao", "atenção"] : ["ruim", "ruim"];
  const provas = a.criterios.map(([c, p, peso, prova]) => { const [cls, rot] = tag(c, p, peso);
    return `<li><span class="ix-tag ${cls}">${rot}</span><b>${esc(P[c].nome)}:</b> ${esc(prova)}</li>`; }).join("");
  const fora = a.fora_da_conta.length ? ` · ${a.fora_da_conta.length === 1 ? "1 critério ainda fora da conta" : a.fora_da_conta.length + " critérios ainda fora da conta"}` : "";
  return `<div class="ix-f-cab">${circ(a.nota, a.faixa)}<div><h3>${esc(a.sigla)} · ${esc(NOME_UF[a.uf] || a.uf)}</h3><p>${FX[a.faixa][0].toUpperCase() + FX[a.faixa].slice(1)} · avaliada em ${dataBR(a.avaliado_em)}; a pontualidade é conferida todo dia${fora}</p></div></div>
    <div class="ix-crit">${crit}</div>
    <div class="ix-prov"><h4>As provas</h4><ul>${provas}</ul></div>
    <div class="ix-f-links"><a href="${SITE}quanto-custa-deputados-estaduais/?uf=${a.id}">Ver os gastos dos deputados →</a><a href="${esc(a.fonte)}" rel="noopener">Fonte oficial →</a></div>`;
}

// ------------------------------------------------------------------ municípios
function filtrados() {
  const q = norm(S.busca);
  let ms = S.d.municipios.filter((m) => (!S.uf || m.uf === S.uf) && (!q || norm(m.nome).includes(q)));
  if (S.ordem === "melhor") ms = [...ms].sort((a, b) => b.nota - a.nota || a.nome.localeCompare(b.nome, "pt-BR"));
  else if (S.ordem === "nome") ms = [...ms].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
  return ms;
}
const chave = (m) => `${m.uf}-${m.id}`;

function listaMunicipios() {
  const R = S.d.resumo_municipios[S.uf || "todos"] || {};
  const ms = filtrados(), C = S.d.em_conferencia || {};
  const conf = S.uf ? C[S.uf] || 0 : Object.values(C).reduce((s, n) => s + n, 0);
  const linhas = ms.slice(0, S.limite).map((m, i) => `<tr data-id="${chave(m)}" class="${S.sel === chave(m) ? "ativo" : ""}" tabindex="0"><td class="ix-pos">${S.ordem === "nome" ? "" : i + 1}</td>
    <td class="ix-org"><b>${esc(m.nome)}</b><small>${esc(NOME_UF[m.uf])}</small></td>
    <td><div class="ix-nota">${barra(m.nota, m.faixa)}<span class="ix-num">${m.nota}</span></div></td>
    <td class="ix-col-fx"><span class="ix-fx ${m.faixa}">${FX[m.faixa]}</span></td></tr>`).join("");
  return `<div class="ix-cab"><h2>Prefeituras e câmaras${S.uf ? " · " + NOME_UF[S.uf] : ""}</h2><span>12 perguntas sobre as contas</span></div>
    <div class="ix-resumo"><div><small>cidades</small><b>${nf(R.n)}</b></div><div><small>nota média</small><b>${R.media ?? "—"}</b></div>
      <div><small>regular</small><b style="color:#8a5a12">${nf(R.regular)}</b></div><div><small>ruim</small><b style="color:#8a2a22">${nf(R.ruim)}</b></div></div>
    ${conf ? `<p class="ix-nota-rod"><b>${nf(conf)} cidades estão com a nota suspensa.</b> O robô está conferindo de novo, no registro de entregas do Tesouro, se elas entregaram os relatórios. Elas voltam à lista assim que a conferência terminar.</p>` : ""}
    ${legenda()}
    <div class="ix-ferr"><input id="m-busca" type="search" placeholder="Procurar cidade" value="${esc(S.busca)}" aria-label="Procurar cidade">
      <select id="m-ordem" aria-label="Ordem"><option value="pior"${S.ordem === "pior" ? " selected" : ""}>Piores notas primeiro</option><option value="melhor"${S.ordem === "melhor" ? " selected" : ""}>Melhores notas primeiro</option><option value="nome"${S.ordem === "nome" ? " selected" : ""}>Ordem alfabética</option></select></div>
    ${ms.length ? `<table><thead><tr><th>#</th><th>Cidade</th><th>Nota</th><th class="ix-col-fx">Faixa</th></tr></thead><tbody>${linhas}</tbody></table>` : `<p class="ix-nota-rod">Nenhuma cidade com esse nome${conf ? " (ela pode estar com a nota suspensa)" : ""}.</p>`}
    ${ms.length > S.limite ? `<button type="button" class="ix-mais" id="m-mais">Mostrar mais ${nf(Math.min(50, ms.length - S.limite))} (de ${nf(ms.length)})</button>` : ""}
    <p class="ix-nota-rod">A nota mede as <b>contas</b> que a prefeitura entrega ao Tesouro Nacional. O portal de transparência de cada cidade ainda não é avaliado, e a nota não diz se o gasto foi bom ou honesto.</p>`;
}

function fichaMunicipio(k) {
  const m = S.d.municipios.find((x) => chave(x) === k) || filtrados()[0];
  if (!m) return `<p class="ix-carregando">Nenhuma cidade selecionada.</p>`;
  const P = S.d.pesos.municipios, Q = S.d.perguntas, prova = Object.fromEntries(m.provas.map(([q, t, txt]) => [q, txt]));
  const crit = P.map(([, nome, peso], i) => { const p = m.pts[i], f = p / peso >= 0.8 ? "boa" : p / peso >= 0.5 ? "regular" : "ruim";
    return `<div class="ix-cr"><span>${esc(nome)}</span>${barra((100 * p) / peso, f)}<span class="v">${nf(p, p % 1 ? 1 : 0)}/${peso}</span></div>`; }).join("")
    + (m.desc ? `<div class="ix-cr"><span>Desconto por retificação</span><span></span><span class="v">−${m.desc}</span></div>` : "");
  const rot = (r) => r === 1 ? ["bom", "sim"] : r ? ["atencao", "em parte"] : ["ruim", "não"];
  const temas = P.map(([, nome, , txt], t) => `<h4>${esc(nome)}</h4><p class="ix-tema">${esc(txt)}</p><ul>${Q.map((q, i) => { if (q[0] !== t) return ""; const [cls, r] = rot(m.r[i]);
    return `<li><span class="ix-tag ${cls}">${r}</span><b>${esc(q[1])}</b><small>${esc(prova[i] ?? q[2])}</small></li>`; }).join("")}</ul>`).join("");
  const ex = S.d.ranking.exercicio, corte = esc(S.d.ranking.corte);
  const ret = m.ret == null ? "" : `<h4>Correções</h4><p class="ix-tema">Quantas vezes os relatórios bimestrais foram refeitos?</p><ul><li><span class="ix-tag ${m.desc ? "atencao" : "fora"}">${m.desc ? `−${m.desc}` : "0"}</span><b>${m.ret === "nenhuma" ? "Nenhuma retificação" : `${m.ret} retificações`} em ${ex}</b><small>${m.desc ? `Desconto de ${m.desc} pontos na nota.` : "Sem desconto na nota: até duas correções não tiram pontos."} Contagem do Tesouro até ${corte}.</small></li>${m.mud ? `<li><span class="ix-tag fora">valor</span><b>O gasto de ${ex} mudou depois que guardamos o valor</b><small>De R$ ${nf(m.mud[1], 2)} para R$ ${nf(m.mud[2], 2)} (${m.mud[2] > m.mud[1] ? "+" : "−"}${nf(Math.abs(100 * (m.mud[2] / m.mud[1] - 1)), 2)}%), no relatório entregue em ${dataBR(m.mud[0])}. Não muda a nota.</small></li>` : ""}</ul>`;
  const link = `${SITE}quanto-custa-municipios/${m.uf === "CE" ? "" : `?uf=${m.uf.toLowerCase()}`}#municipio/${m.id}`;
  return `<div class="ix-f-cab">${circ(m.nota, m.faixa)}<div><h3>${esc(m.nome)} · ${m.uf}</h3><p>${FX[m.faixa][0].toUpperCase() + FX[m.faixa].slice(1)} · contas de ${S.d.ranking.exercicio}, como estavam no Tesouro em ${esc(S.d.ranking.corte)}</p></div></div>
    <div class="ix-crit">${crit}</div>
    <div class="ix-prov ix-perg">${temas}${ret}</div>
    <div class="ix-f-links"><a href="${link}">Ver os gastos da cidade →</a><a href="${esc(S.d.ranking.fonte)}" rel="noopener">Fonte: Tesouro Nacional →</a></div>`;
}

// ------------------------------------------------------------------ como a nota é feita
function como() {
  const D = S.d, ass = S.aba === "assembleias";
  const pesos = (ass ? D.pesos.assembleias : D.pesos.municipios).map(([, nome, peso, txt]) => `<div class="ix-peso"><b>${esc(nome)} <span>${peso}</span></b><p>${esc(txt)}</p></div>`).join("");
  const limites = ass ? [
    "Os robôs do projeto já coletam cinco Assembleias: Ceará, Bahia, Rio Grande do Norte, Minas Gerais e Santa Catarina. Por enquanto só Ceará e Bahia têm nota; as outras três ainda aguardam avaliação.",
    "Quando o site de uma Assembleia não responde ao robô, isso ainda não vira nota zero: o bloqueio pode ser só para robôs, e não para o cidadão. Vamos conferir de outra forma antes.",
    "Um critério que ainda não deu para verificar fica fora da conta (aparece como \"fora\"), e a nota é calculada sobre os outros, na mesma proporção.",
    "Os pontos de cada critério vêm das dificuldades reais que o robô encontrou e estão escritos nas provas. Só a pontualidade é recalculada sozinha todo dia; os outros critérios são revistos quando a Assembleia muda o site.",
  ] : [
    `Dez perguntas usam as verificações do Ranking do Siconfi, do Tesouro Nacional, sobre as contas de ${D.ranking.exercicio}. Duas (anos anteriores e gasto da câmara) vêm dos robôs do Quanto Custa, com dados do Tesouro ou, no Ceará, do TCE-CE. Os pesos e a nota são nossos, não do Tesouro.`,
    `As verificações do Tesouro são uma foto de ${D.ranking.corte}. Se a prefeitura corrigiu as contas depois dessa data, a melhora só aparece na próxima edição do ranking, que é anual.`,
    "Quando falta um documento, não dá para comparar os números. A resposta vale zero, mas a ficha diz que faltou o documento, e não que o número está errado. Por isso, quem não entrega a declaração anual perde pontos em mais de uma pergunta.",
    "As contas são preenchidas pela própria prefeitura. Números iguais em dois documentos mostram coerência, mas não provam que o valor é verdadeiro. Uma diferença também não prova irregularidade: pode ser erro de preenchimento, e às vezes é de centavos.",
    "A nota não avalia se o gasto foi bom ou honesto, nem o portal de transparência da cidade. Acessibilidade e facilidade de achar a informação ainda serão medidas.",
    "Corrigir um erro é bom, por isso as duas primeiras correções não descontam. O desconto é para relatórios refeitos muitas vezes. Ele conta quantas correções houve, e não o tamanho de cada uma: o robô começou a guardar as mudanças de valor em dezembro de 2026.",
    "Município novo, sem ranking do Tesouro, fica sem nota.",
  ];
  return `<h2>Como a nota é feita</h2>
    <p>${ass ? "Oito critérios, que somam 100 pontos. Cada ponto perdido tem uma prova escrita na ficha. A Assembleia pode corrigir o problema, e a nota sobe na revisão seguinte." : `São 12 perguntas, quatro em cada tema, todas com o mesmo peso. "Sim" vale 1 ponto; "em parte" (metade ou mais) vale meio; "não" vale zero. A nota é a soma dos pontos, transformada numa escala de 0 a 100. Depois sai o desconto por retificação: até duas correções nos relatórios bimestrais do ano não tiram nada; 3 ou 4 tiram 2 pontos; 5 ou 6 tiram 4; 7 ou mais tiram 6.`}</p>
    ${ass ? `<div class="ix-pesos">${pesos}</div>` : D.pesos.municipios.map(([, nome, , txt], t) => `<div class="ix-tq"><h3>${esc(nome)}</h3><p>${esc(txt)}</p>${D.perguntas.filter((q) => q[0] === t).map((q) => `<div class="ix-cr"><span>${esc(q[1])}</span>${barra(q[3], "boa")}<span class="v">${q[3]}%</span></div>`).join("")}</div>`).join("") + `<p class="ix-tq-rod">A porcentagem mostra quantas das ${nf(D.municipios.length)} cidades responderam "sim".</p>`}
    <div class="ix-limites"><h3>Limites desta prévia</h3><ul>${limites.map((t) => `<li>${t}</li>`).join("")}</ul></div>`;
}

// ------------------------------------------------------------------ tela
function desenhar() {
  const ass = S.aba === "assembleias";
  document.querySelectorAll(".ix-aba").forEach((b) => b.classList.toggle("on", b.dataset.aba === S.aba));
  $("#f-uf-rot").hidden = ass;
  $("#lista").innerHTML = ass ? listaAssembleias() : listaMunicipios();
  $("#ficha").innerHTML = ass ? fichaAssembleia(S.sel) : fichaMunicipio(S.sel);
  $("#como").innerHTML = como();
  const busca = $("#m-busca");
  if (busca) busca.oninput = () => { S.busca = busca.value; S.limite = 50; redesenharLista(); };
  const ordem = $("#m-ordem");
  if (ordem) ordem.onchange = () => { S.ordem = ordem.value; S.limite = 50; desenhar(); };
  const mais = $("#m-mais");
  if (mais) mais.onclick = () => { S.limite += 50; desenhar(); };
}
// ao digitar, redesenha só a lista e devolve o foco à caixa de busca
function redesenharLista() {
  const pos = $("#m-busca")?.selectionStart;
  desenhar();
  const b = $("#m-busca"); if (b) { b.focus(); if (pos != null) b.setSelectionRange(pos, pos); }
}
function escolher(id) {
  if (!id) return;
  S.sel = id;
  document.querySelectorAll("#lista tbody tr").forEach((t) => t.classList.toggle("ativo", t.dataset.id === id));
  $("#ficha").innerHTML = S.aba === "assembleias" ? fichaAssembleia(id) : fichaMunicipio(id);
  if (matchMedia("(max-width: 860px)").matches) $("#ficha").scrollIntoView({ behavior: "smooth", block: "start" });
}
function lerEndereco() {
  // NOME_UF já inclui os estados do índice
  const u = new URL(location);
  S.aba = u.searchParams.get("aba") === "cidades" ? "municipios" : "assembleias";
  const uf = (u.searchParams.get("uf") || "").toUpperCase();
  S.uf = NOME_UF[uf] ? uf : "";
  $("#f-uf").value = S.uf;
}
function gravarEndereco() {
  const u = new URL(location);
  u.searchParams.delete("aba"); u.searchParams.delete("uf");
  if (S.aba === "municipios") { u.searchParams.set("aba", "cidades"); if (S.uf) u.searchParams.set("uf", S.uf.toLowerCase()); }
  history.replaceState(null, "", u);
}

async function iniciar() {
  try {
    const r = await fetch("../dados/indice.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    S.d = await r.json();
  } catch {
    $("#lista").innerHTML = `<p class="ix-carregando">Não foi possível carregar o índice agora. Tente de novo em alguns minutos.</p>`;
    return;
  }
  NOME_UF = { ...NOME_UF, ...(S.d.nomes_uf || {}) };
  // o filtro de estado mostra só os estados que já têm cidades no índice
  const ufs = [...new Set(S.d.municipios.map((m) => m.uf))].sort((a, b) => (NOME_UF[a] || a).localeCompare(NOME_UF[b] || b, "pt-BR"));
  $("#f-uf").innerHTML = `<option value="">Todos</option>` + ufs.map((u) => `<option value="${u}">${esc(NOME_UF[u] || u)}</option>`).join("");
  lerEndereco();
  desenhar();
  const fontes = [...new Set(Object.values(S.d.fontes || {}))];
  $("#atual").textContent = `Notas recalculadas em ${new Date(S.d.gerado_em).toLocaleString("pt-BR")}. Fontes: robôs do Quanto Custa, ${fontes.join(" e ")} e os portais das Assembleias.`;
  document.querySelectorAll(".ix-aba").forEach((b) => (b.onclick = () => { S.aba = b.dataset.aba; S.sel = null; S.limite = 50; gravarEndereco(); desenhar(); }));
  $("#f-uf").onchange = (e) => { S.uf = e.target.value; S.sel = null; S.limite = 50; gravarEndereco(); desenhar(); };
  $("#lista").addEventListener("click", (e) => escolher(e.target.closest("tbody tr")?.dataset.id));
  $("#lista").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { const t = e.target.closest("tbody tr"); if (t) { e.preventDefault(); escolher(t.dataset.id); } } });
}
iniciar();
