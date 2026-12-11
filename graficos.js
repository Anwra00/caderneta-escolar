// Gráficos feitos só com HTML/CSS: funcionam sem internet.
(function () {
  const dadosEl = document.getElementById("dados-painel");
  if (!dadosEl) return;
  const dados = JSON.parse(dadosEl.textContent);
  const fmt = (n) => n.toFixed(1).replace(".", ",");
  const esc = (t) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function barras(destino, itens, usarStatus) {
    const el = document.getElementById(destino);
    if (!el) return;
    el.innerHTML = itens.map((i) => {
      const cls = usarStatus ? (i.status === "ok" ? "" : i.status) : "marca";
      return `<div class="barra-linha">
        <span class="nome" title="${esc(i.label)}">${esc(i.label)}</span>
        <div class="trilho" role="img" aria-label="${esc(i.label)}: ${fmt(i.value)}">
          <div class="preench ${cls}" style="width:0" data-w="${i.value * 10}"></div>
          <div class="linha-limiar" style="left:${dados.limiar * 10}%"></div>
        </div>
        <span class="valor">${fmt(i.value)}</span></div>`;
    }).join("");
    requestAnimationFrame(() => el.querySelectorAll(".preench").forEach((b) => (b.style.width = b.dataset.w + "%")));
  }

  barras("grafico-estudantes", dados.estudantes, true);
  barras("grafico-disciplinas", dados.disciplinas, false);

  const rotulos = ["Abaixo de 4", "4 a 5,9", "6 a 7,9", "8 a 10"];
  const cores = ["var(--prioridade)", "var(--atencao)", "var(--ok)", "var(--marca)"];
  const max = Math.max(1, ...dados.faixas);
  const dist = document.getElementById("grafico-faixas");
  if (dist) {
    dist.innerHTML = dados.faixas.map((q, i) => `<div class="coluna">
      <b>${q}</b><div class="pilar" style="height:0;background:${cores[i]}" data-h="${(q / max) * 150}"></div>
      <small>${rotulos[i]}</small></div>`).join("");
    requestAnimationFrame(() => dist.querySelectorAll(".pilar").forEach((p) => (p.style.height = p.dataset.h + "px")));
  }
})();
