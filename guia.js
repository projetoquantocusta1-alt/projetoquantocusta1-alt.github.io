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

  let i = 0, passos = [], veu, foco, balao, onResize, scrollAntes;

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
    const ult = i === passos.length - 1;
    // 1) monta o conteúdo primeiro (para medir a altura certa do balão)
    balao.innerHTML = `<p class="gt-selo">Como usar · ${i + 1} de ${passos.length}</p>
      <h3>${p.tit}</h3><p class="gt-txt">${p.txt}</p>
      <div class="gt-bts">
        <button type="button" class="gt-pular">Pular tutorial</button>
        <span class="gt-nav">
          ${i > 0 ? '<button type="button" class="gt-voltar">Voltar</button>' : ""}
          <button type="button" class="gt-prox">${ult ? "Começar a usar" : "Próximo →"}</button>
        </span></div>`;
    balao.style.cssText = "position:fixed;visibility:hidden;left:0;top:0;";
    balao.querySelector(".gt-pular").onclick = fechar;
    balao.querySelector(".gt-prox").onclick = () => ult ? fechar() : avancar();
    const vb = balao.querySelector(".gt-voltar"); if (vb) vb.onclick = voltar;
    // 2) rola só se o alvo não estiver confortavelmente visível…
    const rc = el.getBoundingClientRect();
    if (rc.top < 72 || rc.bottom > window.innerHeight - 72) el.scrollIntoView({ block: "center", behavior: "instant" });
    // 3) …e só mede/posiciona no quadro seguinte, quando o layout já assentou
    requestAnimationFrame(() => requestAnimationFrame(() => { posicionar(); if (balao) balao.querySelector(".gt-prox").focus(); }));
    // reforço: reposiciona quando a fonte termina de carregar (evita destaque fora do lugar)
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => posicionar());
    setTimeout(posicionar, 350);
  }

  // mede o alvo AGORA e encaixa o foco + o balão (sempre inteiro na tela)
  function posicionar() {
    if (!veu || !foco || !balao) return;
    const el = alvo(passos[i]); if (!el) return;
    const r = el.getBoundingClientRect(), pad = 8, vw = window.innerWidth, vh = window.innerHeight;
    const x = Math.max(6, r.left - pad), y = Math.max(6, r.top - pad);
    const w = Math.min(vw - 12, r.width + pad * 2), h = r.height + pad * 2;
    foco.style.cssText = `position:fixed;left:${x}px;top:${y}px;width:${w}px;height:${h}px;`;
    const bw = Math.min(360, vw - 24), bh = balao.offsetHeight;
    const topVis = Math.max(0, y), botVis = Math.min(vh, y + h);
    let by;
    if (botVis + 12 + bh <= vh) by = botVis + 12;        // abaixo do alvo
    else if (topVis - 12 - bh >= 0) by = topVis - 12 - bh; // senão acima
    else by = vh - bh - 12;                                // senão preso ao rodapé
    by = Math.max(12, Math.min(by, vh - bh - 12));
    const bx = Math.max(12, Math.min(r.left, vw - bw - 12));
    balao.style.cssText = `position:fixed;left:${bx}px;top:${by}px;width:${bw}px;visibility:visible;`;
  }

  function avancar() { i++; if (i >= passos.length) return fechar(); pintar(); }
  function voltar() { if (i > 0) { i--; pintar(); } }

  function fechar() {
    if (veu) veu.remove(); veu = foco = balao = null;
    document.documentElement.style.scrollBehavior = scrollAntes || "";
    window.removeEventListener("resize", onResize);
    window.removeEventListener("scroll", onResize);
    document.removeEventListener("keydown", tecla);
    try { localStorage.setItem(CHAVE, "1"); } catch (e) { /* sem armazenamento */ }
  }
  function tecla(e) { if (e.key === "Escape") fechar(); else if (e.key === "ArrowRight" || e.key === "Enter") avancar(); else if (e.key === "ArrowLeft") voltar(); }

  function abrir(forcar) {
    if (!forcar) { try { if (localStorage.getItem(CHAVE)) return; } catch (e) { return; } }
    passos = PASSOS.filter(alvo);
    if (!passos.length) return;
    i = 0; if (!veu) montar();
    // desliga a rolagem suave do site enquanto o tour mede posições (senão o foco mede no meio da animação)
    scrollAntes = document.documentElement.style.scrollBehavior;
    document.documentElement.style.scrollBehavior = "auto";
    onResize = () => posicionar(); // reposiciona sem re-rolar
    window.addEventListener("resize", onResize);
    window.addEventListener("scroll", onResize, { passive: true });
    document.addEventListener("keydown", tecla);
    pintar();
  }

  window.guiaHub = abrir;
  document.addEventListener("click", (e) => { const a = e.target.closest && e.target.closest("[data-guia]"); if (a) { e.preventDefault(); abrir(true); } });
  // abre só depois que a fonte terminou de carregar (a troca de fonte é o que mais desloca o layout)
  const iniciar = () => {
    const go = () => setTimeout(() => abrir(false), 700);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(go); else go();
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
