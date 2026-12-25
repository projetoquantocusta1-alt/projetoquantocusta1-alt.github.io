/* O que dava pra fazer? — lê dados/totais_hub.json (campo "dava", feito pelo Mensageiro) e referencias.js (custos). */
(async () => {
"use strict";
const $ = (s) => document.querySelector(s);
const nf = (v, d = 0) => (v || 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const curto = (v) => v >= 1e9 ? `R$ ${nf(v / 1e9, 2)} ${v < 2e9 ? "bilhão" : "bilhões"}` : v >= 1e6 ? `R$ ${nf(v / 1e6, 1)} ${v < 2e6 ? "milhão" : "milhões"}` : v >= 1e3 ? `R$ ${nf(v / 1e3)} mil` : `R$ ${nf(v)}`;
const MES = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
const GR = [["passagens", "Passagens aéreas"], ["combustivel", "Combustível"], ["divulgacao", "Divulgação do mandato"], ["alimentacao", "Alimentação"],
  ["hospedagem", "Hospedagem"], ["taxi", "Táxi e aplicativos (Uber), pedágio e estacionamento"], ["locomocao", "Locomoção: aluguel de veículos, fretamentos e passagens terrestres"],
  ["senado_junto", "Senado: locomoção, hospedagem, alimentação e combustível (juntos)"]];
const R = window.REFERENCIAS;
let D;
try { const r = await fetch("../dados/totais_hub.json", { cache: "no-cache" }); if (!r.ok) throw 0; D = (await r.json()).dava; } catch { D = null; }
if (!D || !D.anos || !R) { $("#dv-txt").textContent = "Os números ainda estão sendo preparados. Volte em alguns minutos."; return; }

const anos = Object.keys(D.anos).sort(), cheios = anos.filter((a) => D.anos[a].meses >= 12), usa = new Set(GR.map(([g]) => g));
let ano = cheios[cheios.length - 1] || anos[anos.length - 1], p = D.percentual;
const TODOS = "todos";   // soma de todos os anos (já em valores de hoje)
const val = (a, g, q) => a === TODOS ? anos.reduce((s, x) => s + (D.anos[x][q][g] || 0), 0) : D.anos[a][q][g] || 0, gasto = (a, g) => val(a, g, "deputados") + val(a, g, "senadores");
const base = (a) => GR.reduce((s, [g]) => s + (usa.has(g) ? gasto(a, g) : 0), 0);
const quando = (a) => a === TODOS ? `${anos[0]} a ${quando(anos[anos.length - 1])}` : D.anos[a].meses >= 12 ? a : `${a} (até ${MES[D.anos[a].meses]})`;

$("#dv-ano").innerHTML = `<option value="${TODOS}">Todos os anos</option>` + anos.slice().reverse().map((a) => `<option value="${a}">${quando(a)}</option>`).join("");
$("#dv-pct").value = Math.round(p * 100);
$("#dv-grupos").innerHTML = GR.map(([g, n]) => `<label class="dv-g"><input type="checkbox" data-g="${g}" checked><span class="dv-n">${n}</span><b class="num" data-v></b><span class="dv-tr"><i data-d></i><i data-s></i></span></label>`).join("");
const parcial = anos.find((a) => D.anos[a].meses < 12);
if (parcial) $("#dv-parcial").textContent = `${parcial} ainda não acabou: a barra mais clara vai até ${MES[D.anos[parcial].meses]}.`;

function pintar() {
  const B = base(ano), exc = B * p, pct = nf(p * 100) + "%";
  $("#dv-ano").value = ano; $("#dv-pct-rot").textContent = pct;
  $("#dv-selo").textContent = `${pct} do gasto ${ano === TODOS ? "de" : "em"} ${quando(ano)}`;
  $("#dv-valor").textContent = curto(exc);
  $("#dv-txt").textContent = B > 0 ? `Deputados federais e senadores gastaram ${curto(B)} com os itens marcados abaixo. ${pct} disso daria para:` : "Marque ao menos um item abaixo.";
  const n = (x) => (x >= 10 ? nf(Math.floor(x)) : nf(Math.floor(x * 10) / 10, 1));
  const T = { escola: ["escola de tempo integral, construída e funcionando 1 ano", "escolas de tempo integral, construídas e funcionando 1 ano"],
    ubs: ["posto de saúde (UBS), construído e funcionando 1 ano", "postos de saúde (UBS), construídos e funcionando 1 ano"],
    hospital: ["hospital de 100 leitos, construído e funcionando 1 ano", "hospitais de 100 leitos, construídos e funcionando 1 ano"] };
  $("#dv-itens").innerHTML = R.itens.filter((x) => T[x.id]).map((x) => { const q = exc / (x.construcao + x.ano_funcionando); return [n(q), T[x.id][q >= 2 ? 1 : 0]]; })
    .concat([[nf(Math.floor(exc / R.bolsa_familia.por_familia_ano)), "famílias a mais no Bolsa Família por 1 ano"]])
    .map(([v, r]) => `<div class="dava-item"><b class="num">${v}</b><span>${r}</span></div>`).join("");
  const mx = Math.max(1, ...GR.map(([g]) => gasto(ano, g)));
  document.querySelectorAll(".dv-g").forEach((el) => { const g = el.querySelector("input").dataset.g, v = gasto(ano, g);
    el.classList.toggle("fora", !usa.has(g)); el.querySelector("[data-v]").textContent = v > 0 ? curto(v) : "sem valor separado";
    el.querySelector("[data-d]").style.width = 100 * Math.max(0, val(ano, g, "deputados")) / mx + "%"; el.querySelector("[data-s]").style.width = 100 * Math.max(0, val(ano, g, "senadores")) / mx + "%";
    el.title = `Deputados: ${curto(val(ano, g, "deputados"))} · Senadores: ${curto(val(ano, g, "senadores"))}`; });
  const ma = Math.max(1, ...anos.map(base));
  $("#dv-anos").innerHTML = anos.map((a) => `<button type="button" data-a="${a}" class="${a === ano || ano === TODOS ? "sel" : ""}${D.anos[a].meses < 12 ? " parc" : ""}" aria-label="${quando(a)}: ${curto(base(a))}" aria-pressed="${a === ano}"><span class="dv-av num">${nf(base(a) / 1e6)}</span><i style="height:${Math.round(130 * base(a) / ma)}px"></i><span>${a.slice(2)}</span></button>`).join("");
}
$("#dv-ano").onchange = (e) => { ano = e.target.value; pintar(); };
$("#dv-pct").oninput = (e) => { p = e.target.value / 100; pintar(); };
$("#dv-grupos").onchange = (e) => { const g = e.target.dataset.g; e.target.checked ? usa.add(g) : usa.delete(g); pintar(); };
$("#dv-anos").onclick = (e) => { const b = e.target.closest("[data-a]"); if (!b) return; ano = b.dataset.a; pintar(); $(`#dv-anos [data-a="${ano}"]`).focus(); };
const lnk = ([t, u]) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t);
$("#dv-fontes").innerHTML = `<ul>${R.itens.map((x) => `<li><b>${esc(x.nome[0].toUpperCase() + x.nome.slice(1))}</b> (${esc(x.detalhe)}): R$ ${nf(x.construcao)} para construir + R$ ${nf(x.ano_funcionando)} por ano<ul>${x.fontes.map((f) => `<li>${lnk(f)}</li>`).join("")}</ul></li>`).join("")}<li><b>Bolsa Família</b>: R$ ${nf(R.bolsa_familia.por_familia_ano)} por família no ano (${esc(R.bolsa_familia.detalhe)}) — ${lnk(R.bolsa_familia.fonte)}</li></ul>`;
pintar();
})();
