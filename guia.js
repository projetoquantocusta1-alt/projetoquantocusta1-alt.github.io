/* =====================================================================
   GUIA INTERATIVO — tour rápido da home do hub.
   Aponta onde ficam as coisas e o que o usuário acha ao clicar.
   - Abre sozinho na primeira visita (pode pular). Para rever: qualquer
     elemento com [data-guia] (ex.: o botão "Como usar o site").
   - Sem biblioteca; funciona no celular. Troque "versao" para reexibir
     a quem já viu.
   ===================================================================== */
(function () {
  "use strict";
  const VERSAO = 1;
  const CHAVE = `qchub_guia_${VERSAO}`;
  // Cada passo aponta um elemento da página. Se o elemento não existir, o passo é pulado.
  const PASSOS = [
    { sel: "#busca", tit: "Busca rápida", txt: "Digite um <b>político</b>, a sua <b>cidade</b> ou um <b>CNPJ</b> e vá direto ao que procura — sem precisar navegar." },
    { sel: "#cartoes", tit: "Escolha uma esfera", txt: "Deputados, senadores ou prefeituras e vereadores. Cada cartão abre <b>salários, cotas, gabinetes e cada nota fiscal</b> daquela esfera." },
    { sel: "#contador", tit: "O contador do ano", txt: "Este número <b>corre em tempo real</b>: é quanto o Congresso já custou neste ano, no ritmo do próprio gasto." },
    { sel: ".recolhe", tit: "Blocos para abrir", txt: "Aqui embaixo, <b>clicando</b>, você abre o mapa dos estados, a dívida das prefeituras, os destaques e quem não prestou contas." },
  ];

  let i = 0, passos = [], veu, foco, balao, onResize;

  function alvo(p) { const el = document.querySelector(p.sel); return el && el.offsetParent !== null ? el : null; }

  function montar() {
    veu = document.createElement("div"); veu.className = "gt-veu"; veu.id = "gt-veu";
    veu.setAttribute("role", "dialog"); veu.setAttribute("aria-modal", "true"); veu.setAttribute("aria-label", "Como usar o site");
    foco = document.createElement("div"); foco.className = "gt-foco";
    balao = document.createElement("div"); balao.className = "gt-balao";
    veu.appendChild(foco); veu.appendChild(balao); document.body.appendChild(veu);
    veu.addEventListener("click", (e) => { if (e.target === veu) { /* clicar fora não avança, para não fechar sem querer */ } });
  }

  function pintar() {
    const p = passos[i], el = alvo(p);
    if (!el) { return avancar(); }
    el.scrollIntoView({ block: "center", behavior: "auto" });
    const r = el.getBoundingClientRect(), pad = 8;
    const x = Math.max(6, r.left - pad), y = Math.max(6, r.top - pad);
    const w = Math.min(window.innerWidth - 12, r.width + pad * 2), h = r.height + pad * 2;
    foco.style.cssText = `position:fixed;left:${x}px;top:${y}px;width:${w}px;height:${h}px;`;
    const ult = i === passos.length - 1;
    balao.innerHTML = `<p class="gt-selo">Como usar · ${i + 1} de ${passos.length}</p>
      <h3>${p.tit}</h3><p class="gt-txt">${p.txt}</p>
      <div class="gt-bts">
        <button type="button" class="gt-pular">Pular tutorial</button>
        <span class="gt-nav">
          ${i > 0 ? '<button type="button" class="gt-voltar">Voltar</button>' : ""}
          <button type="button" class="gt-prox">${ult ? "Começar a usar" : "Próximo →"}</button>
        </span></div>`;
    // posiciona o balão sempre inteiro na tela: abaixo da parte visível do alvo,
    // senão acima, senão preso ao rodapé da janela. Nunca deixa os botões fora.
    balao.style.cssText = "position:fixed;visibility:hidden;left:0;top:0;";
    const vw = window.innerWidth, vh = window.innerHeight;
    const bw = Math.min(360, vw - 24), bh = balao.offsetHeight;
    const topVis = Math.max(0, y), botVis = Math.min(vh, y + h);
    let by;
    if (botVis + 12 + bh <= vh) by = botVis + 12;
    else if (topVis - 12 - bh >= 0) by = topVis - 12 - bh;
    else by = vh - bh - 12;
    by = Math.max(12, Math.min(by, vh - bh - 12));
    const bx = Math.max(12, Math.min(r.left, vw - bw - 12));
    balao.style.cssText = `position:fixed;left:${bx}px;top:${by}px;width:${bw}px;visibility:visible;`;
    balao.querySelector(".gt-pular").onclick = fechar;
    balao.querySelector(".gt-prox").onclick = () => ult ? fechar() : avancar();
    const vb = balao.querySelector(".gt-voltar"); if (vb) vb.onclick = voltar;
    balao.querySelector(ult ? ".gt-prox" : ".gt-prox").focus();
  }

  function avancar() { i++; if (i >= passos.length) return fechar(); pintar(); }
  function voltar() { if (i > 0) { i--; pintar(); } }

  function fechar() {
    if (veu) veu.remove(); veu = foco = balao = null;
    window.removeEventListener("resize", onResize);
    document.removeEventListener("keydown", tecla);
    try { localStorage.setItem(CHAVE, "1"); } catch (e) { /* sem armazenamento */ }
  }
  function tecla(e) { if (e.key === "Escape") fechar(); else if (e.key === "ArrowRight" || e.key === "Enter") avancar(); else if (e.key === "ArrowLeft") voltar(); }

  function abrir(forcar) {
    if (!forcar) { try { if (localStorage.getItem(CHAVE)) return; } catch (e) { return; } }
    passos = PASSOS.filter(alvo);
    if (!passos.length) return;
    i = 0; if (!veu) montar();
    onResize = () => pintar(); window.addEventListener("resize", onResize);
    document.addEventListener("keydown", tecla);
    pintar();
  }

  window.guiaHub = abrir;
  document.addEventListener("click", (e) => { const a = e.target.closest && e.target.closest("[data-guia]"); if (a) { e.preventDefault(); abrir(true); } });
  const iniciar = () => setTimeout(() => abrir(false), 800);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
