"""Caderneta Escolar - sistema de acompanhamento de desempenho (Flask + SQLite).

ARQUIVO ÚNICO: banco de dados, rotas, HTML, CSS e JavaScript estão todos aqui dentro.
Como rodar:   pip install flask    e depois    python app.py
Abra http://127.0.0.1:5000 no navegador. O banco (caderneta.db) é criado sozinho.
"""
import os
import random
import sqlite3
from datetime import date

from flask import Flask, Response, flash, g, redirect, render_template, request, url_for
from jinja2 import DictLoader

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "caderneta.db")

MEDIA_MINIMA = 6.0
FREQUENCIA_MINIMA = 75.0

app = Flask(__name__, static_folder=None)
app.secret_key = "caderneta-escolar-chave-de-estudo"

# ================================================================ BANCO, CSS, JS e PÁGINAS (tudo neste arquivo)
SCHEMA = r'''CREATE TABLE IF NOT EXISTS escola (
    id   INTEGER PRIMARY KEY CHECK (id = 1),
    nome TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turmas (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT NOT NULL UNIQUE,
    turno TEXT
);
CREATE TABLE IF NOT EXISTS professores (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT NOT NULL,
    email TEXT
);
CREATE TABLE IF NOT EXISTS disciplinas (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    nome         TEXT NOT NULL UNIQUE,
    professor_id INTEGER REFERENCES professores(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS estudantes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nome      TEXT NOT NULL,
    matricula TEXT NOT NULL UNIQUE,
    turma_id  INTEGER NOT NULL REFERENCES turmas(id) ON DELETE RESTRICT
);
CREATE TABLE IF NOT EXISTS notas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudante_id  INTEGER NOT NULL REFERENCES estudantes(id)  ON DELETE CASCADE,
    disciplina_id INTEGER NOT NULL REFERENCES disciplinas(id) ON DELETE CASCADE,
    bimestre      INTEGER NOT NULL CHECK (bimestre BETWEEN 1 AND 4),
    valor         REAL    NOT NULL CHECK (valor BETWEEN 0 AND 10),
    UNIQUE (estudante_id, disciplina_id, bimestre)
);
CREATE TABLE IF NOT EXISTS frequencias (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudante_id  INTEGER NOT NULL REFERENCES estudantes(id)  ON DELETE CASCADE,
    disciplina_id INTEGER NOT NULL REFERENCES disciplinas(id) ON DELETE CASCADE,
    bimestre      INTEGER NOT NULL CHECK (bimestre BETWEEN 1 AND 4),
    aulas_dadas   INTEGER NOT NULL CHECK (aulas_dadas > 0),
    presencas     INTEGER NOT NULL CHECK (presencas >= 0),
    UNIQUE (estudante_id, disciplina_id, bimestre)
);
'''

CSS = r'''/* Paleta (regra 60-30-10)
   60%  neutros lavanda: fundo e cartões
   30%  índigo (cor da marca) e violeta-claro: menu, botões, gráficos
   10%  amarelo (complementar do índigo): destaque principal
   Semáforo: verde = em dia · laranja = atenção · rosa-vermelho = prioridade */
:root {
  --fundo: #f5f4fb;
  --cartao: #ffffff;
  --tinta: #1e1b3a;
  --suave: #67648c;
  --linha: #e6e4f3;
  --marca: #3d348b;
  --marca-2: #7678ed;
  --marca-clara: #ebeafc;
  --botao: #3d348b;
  --botao-texto: #ffffff;
  --sol: #f7b801;
  --ok: #0e7357;       --ok-fundo: #ddf4ec;       --ok-f: #22b07d;
  --atencao: #a65500;  --atencao-fundo: #ffebd0;  --atencao-f: #f18701;
  --prioridade: #c41e45; --prioridade-fundo: #fde3e9; --prioridade-f: #e63e5c;
  --sombra: 0 10px 30px rgba(61, 52, 139, .08);
  --serif: "Fraunces", Georgia, "Times New Roman", serif;
  --sans: "Plus Jakarta Sans", "Segoe UI", system-ui, -apple-system, sans-serif;
  color-scheme: light;
}
@media (prefers-color-scheme: dark) {
  :root {
    --fundo: #14122b; --cartao: #1e1b3e; --tinta: #ecebfa; --suave: #a4a1cc; --linha: #2e2a5a;
    --marca: #aeaaf8; --marca-clara: #2b2766; --botao: #7678ed; --botao-texto: #14122b;
    --ok: #4fd3a3; --ok-fundo: #12372d; --atencao: #ffb45e; --atencao-fundo: #3d2a10;
    --prioridade: #ff8da3; --prioridade-fundo: #43202b; --sombra: 0 10px 30px rgba(0, 0, 0, .3);
    color-scheme: dark;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--fundo); color: var(--tinta); font-family: var(--sans); font-size: 16px; line-height: 1.55; display: flex; min-height: 100vh; }
a { color: var(--marca); }
h1, h2, h3, p { margin: 0; }
h1 { font-family: var(--serif); font-size: 2rem; font-weight: 700; line-height: 1.15; }
h2 { font-size: 1.1rem; font-weight: 800; line-height: 1.25; }
:focus-visible { outline: 3px solid var(--sol); outline-offset: 2px; border-radius: 8px; }

/* menu lateral */
.lateral { width: 264px; flex-shrink: 0; background: var(--cartao); border-right: 1px solid var(--linha); padding: 26px 16px; position: sticky; top: 0; height: 100vh; overflow-y: auto; display: flex; flex-direction: column; gap: 22px; }
.marca { display: flex; align-items: center; gap: 12px; padding: 0 8px; text-decoration: none; color: var(--tinta); }
.marca-logo { width: 46px; height: 46px; flex-shrink: 0; border-radius: 16px; background: var(--sol); color: #3d348b; display: grid; place-items: center; font-family: var(--serif); font-weight: 700; font-size: 1.5rem; }
.marca b { font-family: var(--serif); font-size: 1.08rem; line-height: 1.2; display: block; }
.marca small { color: var(--suave); font-size: .8rem; }
.grupo { display: grid; gap: 3px; }
.grupo > span { font-size: .8rem; font-weight: 700; color: var(--suave); padding: 0 14px 4px; }
.grupo a { display: flex; align-items: center; gap: 12px; padding: 10px 14px; border-radius: 14px; color: var(--tinta); text-decoration: none; font-weight: 600; font-size: .95rem; }
.grupo a:hover { background: var(--marca-clara); }
.grupo a.ativo { background: var(--marca); color: #fff; }
@media (prefers-color-scheme: dark) { .grupo a.ativo { background: var(--marca-2); color: #14122b; } }
.grupo svg, .icone svg { width: 20px; height: 20px; flex-shrink: 0; }
.nota-lateral { margin-top: auto; font-size: .8rem; color: var(--suave); padding: 12px 14px; background: var(--fundo); border-radius: 14px; }

/* área principal */
main { flex: 1; min-width: 0; padding: 30px clamp(16px, 3.5vw, 44px) 64px; max-width: 1240px; }
.topo { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }
.topo p { color: var(--suave); margin-top: 6px; max-width: 60ch; }
.cartao { background: var(--cartao); border: 1px solid var(--linha); border-radius: 22px; padding: 24px; box-shadow: var(--sombra); }
.cartao > .sub { color: var(--suave); font-size: .92rem; margin: 4px 0 18px; }
.grade { display: grid; grid-template-columns: repeat(12, 1fr); gap: 20px; align-items: start; }
.c4 { grid-column: span 4; } .c5 { grid-column: span 5; } .c6 { grid-column: span 6; } .c7 { grid-column: span 7; } .c8 { grid-column: span 8; } .c12 { grid-column: span 12; }
.pilha { display: grid; gap: 20px; }
@media (max-width: 1000px) { .c4, .c5, .c6, .c7, .c8 { grid-column: span 12; } }

/* faixa de boas-vindas (o momento de destaque da página) */
.hero { position: relative; overflow: hidden; background: linear-gradient(125deg, #3d348b 0%, #5448c9 58%, #7678ed 100%); color: #fff; border-radius: 30px; padding: 38px 42px; display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; flex-wrap: wrap; margin-bottom: 24px; }
.hero::before { content: ""; position: absolute; width: 330px; height: 330px; border-radius: 50%; background: var(--sol); right: -100px; top: -170px; }
.hero::after { content: ""; position: absolute; width: 210px; height: 210px; border-radius: 50%; border: 36px solid rgba(255, 255, 255, .11); left: 38%; bottom: -130px; }
.hero > * { position: relative; z-index: 1; }
.hero h1 { font-size: clamp(1.8rem, 4vw, 2.7rem); }
.hero p { color: #dcdaff; margin-top: 8px; }
.hero form { display: flex; gap: 10px; flex-wrap: wrap; }
.hero select { background: rgba(255, 255, 255, .16); color: #fff; border: 2px solid rgba(255, 255, 255, .35); width: auto; min-width: 190px; }
.hero select option { color: #1e1b3a; }
.hero .botao { background: var(--sol); color: #3d348b; }

/* números do painel */
.numeros { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 20px; }
.numero { background: var(--cartao); border: 1px solid var(--linha); border-radius: 22px; padding: 20px; box-shadow: var(--sombra); display: grid; gap: 12px; }
.icone { width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center; background: var(--marca-clara); color: var(--marca); }
.icone.sol { background: #fff3c4; color: #8a6500; }
.icone.verde { background: var(--ok-fundo); color: var(--ok); }
.icone.rosa { background: var(--prioridade-fundo); color: var(--prioridade); }
@media (prefers-color-scheme: dark) { .icone.sol { background: #3d3410; color: #f7b801; } }
.numero strong { font-family: var(--serif); font-size: 2.3rem; line-height: 1; display: block; }
.numero span { color: var(--suave); font-size: .9rem; }
.numero small { display: block; color: var(--suave); font-size: .8rem; margin-top: 2px; }
.numero.alerta strong { color: var(--prioridade); }

/* gráficos */
.barra-linha { display: grid; grid-template-columns: minmax(96px, 180px) 1fr 40px; gap: 12px; align-items: center; margin: 10px 0; font-size: .92rem; }
.barra-linha .nome { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
.trilho { position: relative; height: 14px; background: var(--fundo); border-radius: 99px; }
.preench { height: 100%; border-radius: 99px; background: var(--ok-f); min-width: 6px; transition: width .7s ease; }
.preench.atencao { background: var(--atencao-f); } .preench.prioridade { background: var(--prioridade-f); } .preench.marca { background: var(--marca-2); }
.linha-limiar { position: absolute; top: -5px; bottom: -5px; border-left: 2px dashed var(--suave); }
.barra-linha .valor { font-weight: 800; text-align: right; }
.colunas { display: flex; align-items: flex-end; gap: 14px; height: 200px; }
.coluna { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 6px; }
.coluna .pilar { width: 100%; max-width: 64px; border-radius: 14px 14px 5px 5px; min-height: 5px; transition: height .7s ease; }
.coluna b { font-size: 1.05rem; } .coluna small { color: var(--suave); text-align: center; font-size: .78rem; line-height: 1.2; }
.rosca-bloco { display: flex; align-items: center; gap: 22px; flex-wrap: wrap; }
.rosca { width: 150px; height: 150px; border-radius: 50%; flex-shrink: 0; display: grid; place-items: center; background: conic-gradient(var(--ok-f) 0 var(--a), var(--atencao-f) var(--a) var(--b), var(--prioridade-f) var(--b) 100%); }
.rosca.vazia { background: var(--fundo); }
.rosca-centro { width: 100px; height: 100px; border-radius: 50%; background: var(--cartao); display: grid; place-content: center; text-align: center; line-height: 1.1; }
.rosca-centro b { font-family: var(--serif); font-size: 1.9rem; } .rosca-centro span { font-size: .75rem; color: var(--suave); }
.legenda-lista { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; flex: 1; min-width: 170px; }
.legenda-lista li { display: grid; grid-template-columns: 14px 1fr auto; gap: 4px 10px; align-items: center; }
.legenda-lista small { grid-column: 2 / 4; color: var(--suave); font-size: .78rem; margin-top: -4px; }
.ponto { width: 12px; height: 12px; border-radius: 50%; background: var(--ok-f); }
.ponto.atencao { background: var(--atencao-f); } .ponto.prioridade { background: var(--prioridade-f); }

/* pessoas */
.avatar { width: 40px; height: 40px; border-radius: 50%; display: inline-grid; place-items: center; font-weight: 800; font-size: .85rem; flex-shrink: 0; }
.av0 { background: #ebeafc; color: #3d348b; } .av1 { background: #fff3c4; color: #7a5a00; } .av2 { background: #ddf4ec; color: #0e7357; }
.av3 { background: #ffe3cf; color: #a24b00; } .av4 { background: #fde3e9; color: #b01b40; }
@media (prefers-color-scheme: dark) { .av0 { background: #2b2766; color: #cfcdfc; } .av1 { background: #3d3410; color: #f7d15a; } .av2 { background: #12372d; color: #7fe0bd; } .av3 { background: #44290f; color: #ffc38c; } .av4 { background: #43202b; color: #ffa7b8; } }
.pessoa { display: flex; align-items: center; gap: 12px; }
.pessoa a { font-weight: 700; color: var(--tinta); text-decoration: none; } .pessoa a:hover { text-decoration: underline; }
.pessoa small { display: block; color: var(--suave); }
.lista-acomp { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
.lista-acomp li { display: flex; justify-content: space-between; gap: 12px; align-items: center; padding: 14px 16px; border-radius: 18px; background: var(--fundo); flex-wrap: wrap; border-left: 6px solid var(--atencao-f); }
.lista-acomp li.prioridade { border-left-color: var(--prioridade-f); }
.lista-acomp .dica-acao { color: var(--suave); font-size: .85rem; margin-top: 2px; }
.chips { display: flex; gap: 8px; flex-wrap: wrap; }
.etiqueta { display: inline-block; padding: 3px 12px; border-radius: 99px; font-size: .82rem; font-weight: 700; background: var(--marca-clara); color: var(--marca); white-space: nowrap; }
.etiqueta.ok { background: var(--ok-fundo); color: var(--ok); } .etiqueta.atencao { background: var(--atencao-fundo); color: var(--atencao); }
.etiqueta.prioridade { background: var(--prioridade-fundo); color: var(--prioridade); } .etiqueta.sem-dados { background: var(--fundo); color: var(--suave); }

/* cartões de turma */
.cartoes-turma { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
.turma-card { display: grid; gap: 14px; padding: 20px; border-radius: 20px; border: 1px solid var(--linha); background: var(--cartao); text-decoration: none; color: var(--tinta); box-shadow: var(--sombra); border-top: 6px solid var(--marca-2); }
.turma-card:hover { border-top-color: var(--sol); }
.turma-card h3 { font-family: var(--serif); font-size: 1.3rem; }
.turma-card .mini { display: flex; gap: 18px; color: var(--suave); font-size: .85rem; }
.turma-card .mini b { display: block; color: var(--tinta); font-size: 1.1rem; }

/* primeiros passos */
.passos { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; counter-reset: passo; }
.passos li { counter-increment: passo; display: flex; align-items: center; gap: 14px; padding: 14px 16px; border-radius: 16px; background: var(--fundo); }
.passos li::before { content: counter(passo); width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; background: var(--marca-clara); color: var(--marca); font-weight: 800; flex-shrink: 0; }
.passos li.feito::before { content: "✓"; background: var(--ok-f); color: #fff; }
.passos li.feito { opacity: .7; } .passos a { font-weight: 700; margin-left: auto; white-space: nowrap; }

/* formulários e botões */
.formulario { display: grid; gap: 16px; }
.campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 16px; }
label { display: grid; gap: 6px; font-weight: 700; font-size: .92rem; }
input, select, textarea { font: inherit; padding: 11px 14px; border-radius: 14px; border: 2px solid var(--linha); background: var(--cartao); color: var(--tinta); width: 100%; }
textarea { resize: vertical; min-height: 110px; }
input:focus, select:focus, textarea:focus { border-color: var(--marca-2); outline: none; box-shadow: 0 0 0 4px var(--marca-clara); }
.dica { font-weight: 500; color: var(--suave); font-size: .82rem; }
.botao { font: inherit; font-weight: 700; border: 0; border-radius: 14px; padding: 12px 22px; cursor: pointer; background: var(--botao); color: var(--botao-texto); text-decoration: none; display: inline-flex; align-items: center; gap: 8px; justify-self: start; }
.botao svg { width: 18px; height: 18px; }
.botao:hover { filter: brightness(1.12); }
.botao.sol { background: var(--sol); color: #3d348b; } .botao.suave { background: var(--marca-clara); color: var(--marca); }
.botao.perigo { background: transparent; color: var(--prioridade); padding: 7px 10px; border-radius: 10px; } .botao.perigo:hover { background: var(--prioridade-fundo); filter: none; }
.botao.pequeno { padding: 7px 12px; font-size: .88rem; border-radius: 10px; }
form.linha { display: flex; gap: 8px; align-items: center; }
form.linha select { width: auto; padding: 7px 10px; border-radius: 10px; }

/* tabelas */
.rolagem { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: .95rem; }
th { text-align: left; font-size: .85rem; color: var(--suave); font-weight: 700; padding: 10px 12px; border-bottom: 2px solid var(--linha); white-space: nowrap; }
td { padding: 12px; border-bottom: 1px solid var(--linha); vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; } tbody tr:hover { background: var(--fundo); }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.baixa { color: var(--prioridade); font-weight: 800; } .boa { color: var(--ok); font-weight: 800; }
.acoes { display: flex; gap: 4px; justify-content: flex-end; }

/* diário de classe */
.diario-topo { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin-bottom: 18px; }
.diario input.in-nota, .diario input.in-pres { max-width: 110px; text-align: center; font-weight: 700; }
.diario input.baixa { border-color: var(--prioridade-f); background: var(--prioridade-fundo); color: var(--prioridade); }
.freq-prev { display: inline-block; min-width: 52px; text-align: center; font-weight: 800; color: var(--suave); }
.barra-salvar { position: sticky; bottom: 0; display: flex; gap: 12px; flex-wrap: wrap; align-items: center; justify-content: space-between; margin: 18px -24px -24px; padding: 16px 24px; background: var(--cartao); border-top: 1px solid var(--linha); border-radius: 0 0 22px 22px; }

/* avisos e vazios */
.mensagens { display: grid; gap: 10px; margin-bottom: 20px; }
.msg { padding: 14px 18px; border-radius: 16px; font-weight: 600; border-left: 6px solid; }
.msg.ok { background: var(--ok-fundo); color: var(--ok); border-color: var(--ok-f); } .msg.erro { background: var(--prioridade-fundo); color: var(--prioridade); border-color: var(--prioridade-f); }
.vazio { text-align: center; padding: 34px 16px; color: var(--suave); display: grid; gap: 8px; justify-items: center; }
.vazio h3 { color: var(--tinta); font-family: var(--serif); font-size: 1.35rem; }
.filtros { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; align-items: end; margin-bottom: 18px; }
.boas-vindas { margin: auto; max-width: 560px; width: 100%; }
.boas-vindas .hero { flex-direction: column; align-items: flex-start; margin-bottom: 0; border-radius: 30px 30px 0 0; padding-bottom: 46px; }
.boas-vindas .cartao { border-radius: 0 0 30px 30px; }
body.sem-menu main { display: grid; align-items: center; max-width: none; }

@media (max-width: 860px) {
  body { flex-direction: column; }
  .lateral { width: 100%; height: auto; position: static; flex-direction: row; align-items: center; padding: 12px; gap: 6px; overflow-x: auto; border-right: 0; border-bottom: 1px solid var(--linha); }
  .marca small, .marca b, .nota-lateral, .grupo > span { display: none; }
  .grupo { display: flex; gap: 4px; } .grupo a span { display: none; } .grupo a.ativo span { display: inline; } .grupo a { padding: 10px 12px; white-space: nowrap; }
  .hero { padding: 28px 24px; } .barra-lista { display: none; }
  .barra-linha { grid-template-columns: 96px 1fr 38px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
'''

JS = r'''// Interações do sistema (sem bibliotecas externas: funciona sem internet).
(function () {
  document.querySelectorAll("[data-autosubmit]").forEach(function (el) {
    el.addEventListener("change", function () { el.form.submit(); });
  });

  // ---- gráficos do painel
  var dadosEl = document.getElementById("dados-painel");
  if (dadosEl) {
    var dados = JSON.parse(dadosEl.textContent);
    var fmt = function (n) { return n.toFixed(1).replace(".", ","); };
    var esc = function (t) { return t.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
    var barras = function (destino, itens, usarStatus) {
      var el = document.getElementById(destino);
      if (!el) return;
      el.innerHTML = itens.map(function (i) {
        var cls = usarStatus ? (i.status === "ok" ? "" : i.status) : "marca";
        return '<div class="barra-linha"><span class="nome" title="' + esc(i.label) + '">' + esc(i.label) + '</span>' +
          '<div class="trilho" role="img" aria-label="' + esc(i.label) + ': ' + fmt(i.value) + '">' +
          '<div class="preench ' + cls + '" style="width:0" data-w="' + i.value * 10 + '"></div>' +
          '<div class="linha-limiar" style="left:' + dados.limiar * 10 + '%"></div></div>' +
          '<span class="valor">' + fmt(i.value) + '</span></div>';
      }).join("");
      requestAnimationFrame(function () { el.querySelectorAll(".preench").forEach(function (b) { b.style.width = b.dataset.w + "%"; }); });
    };
    barras("grafico-estudantes", dados.estudantes, true);
    barras("grafico-disciplinas", dados.disciplinas, false);
    var rotulos = ["Abaixo de 4", "4 a 5,9", "6 a 7,9", "8 a 10"];
    var cores = ["var(--prioridade-f)", "var(--atencao-f)", "var(--ok-f)", "var(--marca-2)"];
    var max = Math.max.apply(null, [1].concat(dados.faixas));
    var dist = document.getElementById("grafico-faixas");
    if (dist) {
      dist.innerHTML = dados.faixas.map(function (q, i) {
        return '<div class="coluna"><b>' + q + '</b><div class="pilar" style="height:0;background:' + cores[i] + '" data-h="' + (q / max) * 140 + '"></div><small>' + rotulos[i] + '</small></div>';
      }).join("");
      requestAnimationFrame(function () { dist.querySelectorAll(".pilar").forEach(function (p) { p.style.height = p.dataset.h + "px"; }); });
    }
  }

  // ---- diário de classe
  var diario = document.getElementById("diario");
  if (diario) {
    var aulas = diario.querySelector("[name=aulas_dadas]");
    var notaMin = parseFloat(diario.dataset.notaMin), freqMin = parseFloat(diario.dataset.freqMin);
    var atualizar = function () {
      var a = parseInt(aulas.value, 10) || 0;
      diario.querySelectorAll("tr[data-linha]").forEach(function (tr) {
        var nota = tr.querySelector(".in-nota"), pres = tr.querySelector(".in-pres"), fq = tr.querySelector(".freq-prev");
        pres.max = a || "";
        var n = parseFloat(nota.value.replace(",", "."));
        nota.classList.toggle("baixa", !isNaN(n) && n < notaMin);
        var p = parseInt(pres.value, 10);
        if (a > 0 && !isNaN(p)) {
          var pct = Math.round(100 * p / a);
          fq.textContent = pct + "%";
          fq.className = "freq-prev " + (pct < freqMin ? "baixa" : "boa");
          pres.classList.toggle("baixa", pct < freqMin || p > a);
        } else { fq.textContent = "–"; fq.className = "freq-prev"; pres.classList.remove("baixa"); }
      });
    };
    diario.addEventListener("input", atualizar);
    var todos = document.getElementById("todos-presentes");
    if (todos) todos.addEventListener("click", function () {
      diario.querySelectorAll(".in-pres").forEach(function (i) { i.value = aulas.value; });
      atualizar();
    });
    atualizar();
  }
})();
'''

TEMPLATES = {
    '_macros.html': r'''{% macro icone(nome) %}<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{{ ICONES[nome]|safe }}</svg>{% endmacro %}
{% macro avatar(nome, id) %}<span class="avatar av{{ id % 5 }}" aria-hidden="true">{{ nome|iniciais }}</span>{% endmacro %}
{% macro situacao(status) %}<span class="etiqueta {{ status }}">{{ STATUS_ROTULO[status] }}</span>{% endmacro %}
''',
    '_tabela_lancamentos.html': r'''{% set lista = lancamentos %}
<div class="rolagem">
<table>
  <thead><tr><th>Estudante</th><th>Turma</th><th>Disciplina</th><th>Bim.</th><th class="num">Nota</th><th class="num">Presenças</th><th class="num">Freq.</th><th></th></tr></thead>
  <tbody>
  {% for r in lista %}
    <tr>
      <td><a href="{{ url_for('estudante', estudante_id=r.est_id) }}">{{ r.nome }}</a></td>
      <td>{{ r.turma }}</td>
      <td>{{ r.disciplina }}</td>
      <td>{{ r.bimestre }}º</td>
      <td class="num {{ ('baixa' if r.nota < MEDIA_MINIMA else 'boa') if r.nota is not none }}">{{ r.nota|num }}</td>
      <td class="num">{% if r.presencas is not none %}{{ r.presencas }}/{{ r.aulas_dadas }}{% else %}–{% endif %}</td>
      <td class="num {{ ('baixa' if r.freq < FREQUENCIA_MINIMA else 'boa') if r.freq is not none }}">{{ r.freq|num(0) }}{% if r.freq is not none %}%{% endif %}</td>
      <td>
        <form method="post" action="{{ url_for('excluir_lancamento') }}" onsubmit="return confirm('Remover este lançamento?')">
          <input type="hidden" name="estudante_id" value="{{ r.est_id }}"><input type="hidden" name="disciplina_id" value="{{ r.disc_id }}"><input type="hidden" name="bimestre" value="{{ r.bimestre }}">
          <input type="hidden" name="voltar" value="{{ request.full_path.rstrip('?') }}">
          <button class="botao perigo pequeno" type="submit">Remover</button>
        </form>
      </td>
    </tr>
  {% endfor %}
  </tbody>
</table>
</div>
''',
    'base.html': r'''{% from "_macros.html" import icone %}
{% set ep = request.endpoint %}
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block titulo %}Painel{% endblock %}{% if escola_nome %} · {{ escola_nome }}{% endif %}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{{ url_for('estilo') }}">
</head>
<body class="{{ '' if escola_nome else 'sem-menu' }}">
  {% if escola_nome %}
  <aside class="lateral">
    <a class="marca" href="{{ url_for('painel') }}">
      <span class="marca-logo">{{ escola_nome[0]|upper }}</span>
      <span><b>{{ escola_nome }}</b><small>Caderneta escolar</small></span>
    </a>
    <nav class="grupo" aria-label="Dia a dia">
      <span>Dia a dia</span>
      <a href="{{ url_for('painel') }}" class="{{ 'ativo' if ep == 'painel' }}">{{ icone('painel') }}<span>Painel</span></a>
      <a href="{{ url_for('lancar') }}" class="{{ 'ativo' if ep == 'lancar' }}">{{ icone('lancar') }}<span>Lançar notas</span></a>
      <a href="{{ url_for('consultar') }}" class="{{ 'ativo' if ep == 'consultar' }}">{{ icone('consultar') }}<span>Consultar</span></a>
    </nav>
    <nav class="grupo" aria-label="Cadastros">
      <span>Cadastros</span>
      <a href="{{ url_for('turmas') }}" class="{{ 'ativo' if ep in ('turmas', 'turma') }}">{{ icone('turmas') }}<span>Turmas</span></a>
      <a href="{{ url_for('estudantes') }}" class="{{ 'ativo' if ep in ('estudantes', 'estudante', 'editar_estudante') }}">{{ icone('estudantes') }}<span>Estudantes</span></a>
      <a href="{{ url_for('professores') }}" class="{{ 'ativo' if ep == 'professores' }}">{{ icone('professores') }}<span>Professores</span></a>
      <a href="{{ url_for('disciplinas') }}" class="{{ 'ativo' if ep == 'disciplinas' }}">{{ icone('disciplinas') }}<span>Disciplinas</span></a>
      <a href="{{ url_for('escola') }}" class="{{ 'ativo' if ep == 'escola' }}">{{ icone('escola') }}<span>Minha escola</span></a>
    </nav>
    <p class="nota-lateral">Em ferramentas de IA, use apenas dados fictícios.</p>
  </aside>
  {% endif %}
  <main>
    {% with mensagens = get_flashed_messages(with_categories=true) %}
      {% if mensagens %}<div class="mensagens" role="status">{% for cat, texto in mensagens %}<div class="msg {{ cat }}">{{ texto }}</div>{% endfor %}</div>{% endif %}
    {% endwith %}
    {% block conteudo %}{% endblock %}
  </main>
  <script src="{{ url_for('javascript') }}"></script>
</body>
</html>
''',
    'bem_vindo.html': r'''{% extends "base.html" %}
{% block titulo %}Bem-vindo{% endblock %}
{% block conteudo %}
<div class="boas-vindas">
  <div class="hero">
    <h1>Vamos começar!</h1>
    <p>Dê um nome à sua escola. Ele aparece no menu e no painel, e você pode mudar depois.</p>
  </div>
  <div class="cartao">
    <form class="formulario" method="post">
      <label>Nome da escola
        <input name="nome" required autofocus maxlength="80" placeholder="Ex.: Escola Técnica Horizonte">
      </label>
      <button class="botao sol" type="submit">Entrar no sistema</button>
    </form>
  </div>
</div>
{% endblock %}
''',
    'consultar.html': r'''{% extends "base.html" %}
{% block titulo %}Consultar{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Consultar lançamentos</h1><p>Filtre por nome, turma, disciplina ou bimestre.</p></div></div>
<div class="cartao">
  <form class="filtros" method="get">
    <label>Nome do estudante <input name="busca" value="{{ f.busca }}" placeholder="Buscar pelo nome"></label>
    <label>Turma <select name="turma"><option value="">Todas</option>{% for t in turmas %}<option value="{{ t.id }}" {{ 'selected' if f.turma == t.id }}>{{ t.nome }}</option>{% endfor %}</select></label>
    <label>Disciplina <select name="disciplina"><option value="">Todas</option>{% for d in disciplinas %}<option value="{{ d.id }}" {{ 'selected' if f.disciplina == d.id }}>{{ d.nome }}</option>{% endfor %}</select></label>
    <label>Bimestre <select name="bimestre"><option value="">Todos</option>{% for b in (1, 2, 3, 4) %}<option value="{{ b }}" {{ 'selected' if f.bimestre == b }}>{{ b }}º</option>{% endfor %}</select></label>
    <button class="botao" type="submit">Filtrar</button>
  </form>
  {% if linhas %}
    {% set lancamentos = linhas %}
    {% include "_tabela_lancamentos.html" %}
    <p class="dica" style="margin-top:14px">{{ linhas|length }} lançamento{{ 's' if linhas|length != 1 }} encontrado{{ 's' if linhas|length != 1 }}.</p>
  {% else %}
  <div class="vazio"><h3>Nenhum lançamento encontrado</h3><p>Ajuste os filtros ou lance novas notas no diário.</p><a class="botao" href="{{ url_for('lancar') }}">Lançar notas</a></div>
  {% endif %}
</div>
{% endblock %}
''',
    'disciplinas.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone %}
{% block titulo %}Disciplinas{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Disciplinas</h1><p>Crie as disciplinas e escolha o professor responsável por cada uma.</p></div></div>
<div class="grade">
  <section class="cartao c4">
    <h2>Nova disciplina</h2><p class="sub">Ex.: Matemática</p>
    <form class="formulario" method="post">
      <label>Nome <input name="nome" required placeholder="Geografia"></label>
      <label>Professor responsável
        <select name="professor_id"><option value="">Definir depois</option>{% for p in professores %}<option value="{{ p.id }}">{{ p.nome }}</option>{% endfor %}</select>
      </label>
      <button class="botao" type="submit">{{ icone('mais') }}Cadastrar disciplina</button>
    </form>
  </section>
  <section class="cartao c8">
    <h2>Disciplinas cadastradas</h2><p class="sub">Troque o professor direto na tabela.</p>
    {% if lista %}
    <div class="rolagem"><table>
      <thead><tr><th>Disciplina</th><th>Professor responsável</th><th></th></tr></thead>
      <tbody>
      {% for d in lista %}
        <tr>
          <td><b>{{ d.nome }}</b></td>
          <td>
            <form class="linha" method="post" action="{{ url_for('trocar_professor', disciplina_id=d.id) }}">
              <select name="professor_id" aria-label="Professor de {{ d.nome }}">
                <option value="">Sem professor</option>
                {% for p in professores %}<option value="{{ p.id }}" {{ 'selected' if p.id == d.professor_id }}>{{ p.nome }}</option>{% endfor %}
              </select>
              <button class="botao suave pequeno" type="submit">Salvar</button>
            </form>
          </td>
          <td><form method="post" action="{{ url_for('excluir_disciplina', disciplina_id=d.id) }}" onsubmit="return confirm('Remover {{ d.nome|e }} e suas notas?')"><button class="botao perigo pequeno" type="submit">Remover</button></form></td>
        </tr>
      {% endfor %}
      </tbody>
    </table></div>
    {% else %}<div class="vazio"><h3>Nenhuma disciplina ainda</h3><p>Cadastre a primeira no formulário ao lado.</p></div>{% endif %}
  </section>
</div>
{% endblock %}
''',
    'escola.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone %}
{% block titulo %}Minha escola{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Minha escola</h1><p>O nome aparece no menu, no painel e no título da página.</p></div></div>
<div class="grade">
  <section class="cartao c6">
    <h2>Nome da escola</h2><p class="sub">Altere quando quiser.</p>
    <form class="formulario" method="post">
      <label>Nome <input name="nome" required maxlength="80" value="{{ escola_nome }}"></label>
      <button class="botao" type="submit">Salvar nome</button>
    </form>
  </section>
  <section class="cartao c6">
    <h2>Quer testar com exemplos?</h2>
    <p class="sub">Carrega 2 turmas, 3 professores, 4 disciplinas e 14 estudantes fictícios com notas. Só funciona enquanto não houver estudantes cadastrados.</p>
    <form method="post" action="{{ url_for('dados_ficticios') }}"><button class="botao suave" type="submit">Carregar dados fictícios</button></form>
  </section>
</div>
{% endblock %}
''',
    'estudante.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone, avatar, situacao %}
{% block titulo %}{{ e.nome }}{% endblock %}
{% block conteudo %}
<div class="topo">
  <div class="pessoa" style="gap:16px">
    <span class="avatar av{{ e.id % 5 }}" style="width:64px;height:64px;font-size:1.3rem">{{ e.nome|iniciais }}</span>
    <div><h1>{{ e.nome }}</h1><p>Matrícula {{ e.matricula }} · <a href="{{ url_for('turma', turma_id=e.turma_id) }}">{{ e.turma }}</a></p></div>
  </div>
  <div class="chips">{{ situacao(e.status) }}<a class="botao suave pequeno" href="{{ url_for('editar_estudante', estudante_id=e.id) }}">Editar</a></div>
</div>
<section class="numeros">
  <div class="numero"><div class="icone sol">{{ icone('estrela') }}</div><div><strong>{{ e.media|num }}</strong><span>Média geral</span></div></div>
  <div class="numero"><div class="icone verde">{{ icone('calendario') }}</div><div><strong>{{ e.freq|num(0) }}{% if e.freq is not none %}%{% endif %}</strong><span>Frequência</span></div></div>
</section>
{% if e.motivos %}<div class="msg erro" style="margin-bottom:20px">Indicadores baixos: {{ e.motivos|join(' e ') }}. Sugestão: {{ e.sugestao|lower }}.</div>{% endif %}
{% if por_disc %}
<div class="grade">
  <div class="c5 pilha">
    <section class="cartao">
      <h2>Média por disciplina</h2><p class="sub">A linha tracejada é a média mínima.</p>
      {% for d in por_disc %}
      <div class="barra-linha"><span class="nome">{{ d.disciplina }}</span>
        <div class="trilho"><div class="preench {{ 'prioridade' if d.media < MEDIA_MINIMA }}" style="width:{{ d.media * 10 }}%"></div><div class="linha-limiar" style="left:{{ MEDIA_MINIMA * 10 }}%"></div></div>
        <span class="valor">{{ d.media|num }}</span></div>
      {% endfor %}
    </section>
    <section class="cartao">
      <h2>Evolução por bimestre</h2><p class="sub">A média está subindo ou caindo?</p>
      {% for b in por_bim %}
      <div class="barra-linha"><span class="nome">{{ b.bimestre }}º bimestre</span>
        <div class="trilho"><div class="preench marca" style="width:{{ b.media * 10 }}%"></div><div class="linha-limiar" style="left:{{ MEDIA_MINIMA * 10 }}%"></div></div>
        <span class="valor">{{ b.media|num }}</span></div>
      {% endfor %}
    </section>
  </div>
  <section class="cartao c7">
    <h2>Lançamentos</h2><p class="sub">Notas e presenças registradas.</p>
    {% include "_tabela_lancamentos.html" %}
  </section>
</div>
{% else %}
<div class="cartao vazio"><h3>Sem lançamentos ainda</h3><p>Lance as primeiras notas no diário da turma.</p><a class="botao" href="{{ url_for('lancar', turma_id=e.turma_id) }}">Lançar notas</a></div>
{% endif %}
{% endblock %}
''',
    'estudante_editar.html': r'''{% extends "base.html" %}
{% block titulo %}Editar estudante{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Editar estudante</h1><p>Mude o nome, a matrícula ou passe o estudante para outra turma. As notas são mantidas.</p></div></div>
<section class="cartao" style="max-width:560px">
  <form class="formulario" method="post">
    <label>Nome completo <input name="nome" required value="{{ e.nome }}"></label>
    <label>Matrícula <input name="matricula" required value="{{ e.matricula }}"></label>
    <label>Turma
      <select name="turma_id" required>{% for t in turmas %}<option value="{{ t.id }}" {{ 'selected' if t.id == e.turma_id }}>{{ t.nome }}</option>{% endfor %}</select>
    </label>
    <div class="chips"><button class="botao" type="submit">Salvar alterações</button><a class="botao suave" href="{{ url_for('estudante', estudante_id=e.id) }}">Cancelar</a></div>
  </form>
</section>
{% endblock %}
''',
    'estudantes.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone, avatar, situacao %}
{% block titulo %}Estudantes{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Estudantes</h1><p>Cadastre cada estudante em uma turma. A matrícula é gerada automaticamente se você deixar em branco.</p></div></div>
<div class="grade">
  <section class="cartao c4">
    <h2>Novo estudante</h2><p class="sub">Use nomes fictícios nos testes.</p>
    {% if turmas %}
    <form class="formulario" method="post">
      <label>Nome completo <input name="nome" required placeholder="Maria Souza"></label>
      <label>Turma
        <select name="turma_id" required>
          <option value="" disabled {{ 'selected' if not filtro }}>Escolha a turma…</option>
          {% for t in turmas %}<option value="{{ t.id }}" {{ 'selected' if filtro == t.id }}>{{ t.nome }}</option>{% endfor %}
        </select>
      </label>
      <label>Matrícula <input name="matricula" placeholder="Deixe em branco para gerar"><span class="dica">Opcional</span></label>
      <button class="botao" type="submit">{{ icone('mais') }}Cadastrar estudante</button>
    </form>
    {% else %}
    <div class="vazio"><h3>Crie uma turma primeiro</h3><p>Todo estudante pertence a uma turma.</p><a class="botao" href="{{ url_for('turmas') }}">Criar turma</a></div>
    {% endif %}
  </section>
  <section class="cartao c8">
    <div class="topo" style="margin-bottom:8px">
      <h2>Lista de estudantes</h2>
      <form method="get"><select name="turma" data-autosubmit aria-label="Filtrar por turma" style="width:auto">
        <option value="">Todas as turmas</option>
        {% for t in turmas %}<option value="{{ t.id }}" {{ 'selected' if filtro == t.id }}>{{ t.nome }}</option>{% endfor %}
      </select></form>
    </div>
    {% if lista %}
    <div class="rolagem"><table>
      <thead><tr><th>Estudante</th><th>Matrícula</th><th class="num">Média</th><th class="num">Freq.</th><th>Situação</th><th></th></tr></thead>
      <tbody>
      {% for e in lista %}
        <tr>
          <td><div class="pessoa">{{ avatar(e.nome, e.id) }}<div><a href="{{ url_for('estudante', estudante_id=e.id) }}">{{ e.nome }}</a><small>{{ e.turma }}</small></div></div></td>
          <td>{{ e.matricula }}</td>
          <td class="num">{{ e.media|num }}</td>
          <td class="num">{{ e.freq|num(0) }}{% if e.freq is not none %}%{% endif %}</td>
          <td>{{ situacao(e.status) }}</td>
          <td><div class="acoes">
            <a class="botao suave pequeno" href="{{ url_for('editar_estudante', estudante_id=e.id) }}">Editar</a>
            <form method="post" action="{{ url_for('excluir_estudante', estudante_id=e.id) }}" onsubmit="return confirm('Remover {{ e.nome|e }} e todos os lançamentos?')"><button class="botao perigo pequeno" type="submit">Remover</button></form>
          </div></td>
        </tr>
      {% endfor %}
      </tbody>
    </table></div>
    {% else %}<div class="vazio"><h3>Nenhum estudante ainda</h3><p>Use o formulário para cadastrar o primeiro.</p></div>{% endif %}
  </section>
</div>
{% endblock %}
''',
    'lancar.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone, avatar %}
{% block titulo %}Lançar notas{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Diário de classe</h1><p>Escolha a turma, a disciplina e o bimestre. Depois lance a nota e as presenças de todos os estudantes de uma vez.</p></div></div>

{% if not turmas or not disciplinas %}
<div class="cartao vazio">
  <h3>Antes de lançar, falta cadastrar</h3>
  <p>{% if not turmas %}uma turma{% endif %}{% if not turmas and not disciplinas %} e {% endif %}{% if not disciplinas %}uma disciplina{% endif %}.</p>
  <div class="chips">
    {% if not turmas %}<a class="botao" href="{{ url_for('turmas') }}">Criar turma</a>{% endif %}
    {% if not disciplinas %}<a class="botao" href="{{ url_for('disciplinas') }}">Cadastrar disciplina</a>{% endif %}
  </div>
</div>
{% else %}
<section class="cartao" style="margin-bottom:20px">
  <form class="filtros" method="get" style="margin:0">
    <label>Turma
      <select name="turma_id" data-autosubmit>
        <option value="" {{ 'selected' if not turma_id }} disabled>Escolha…</option>
        {% for t in turmas %}<option value="{{ t.id }}" {{ 'selected' if turma_id == t.id }}>{{ t.nome }}</option>{% endfor %}
      </select>
    </label>
    <label>Disciplina
      <select name="disciplina_id" data-autosubmit>
        <option value="" {{ 'selected' if not disc_id }} disabled>Escolha…</option>
        {% for d in disciplinas %}<option value="{{ d.id }}" {{ 'selected' if disc_id == d.id }}>{{ d.nome }}</option>{% endfor %}
      </select>
    </label>
    <label>Bimestre
      <select name="bimestre" data-autosubmit>{% for b in (1, 2, 3, 4) %}<option value="{{ b }}" {{ 'selected' if bim == b }}>{{ b }}º bimestre</option>{% endfor %}</select>
    </label>
  </form>
</section>

{% if turma_id and disc_id %}
  {% if linhas %}
  <section class="cartao">
    <form method="post" id="diario" class="diario" data-nota-min="{{ MEDIA_MINIMA }}" data-freq-min="{{ FREQUENCIA_MINIMA }}">
      <input type="hidden" name="turma_id" value="{{ turma_id }}">
      <input type="hidden" name="disciplina_id" value="{{ disc_id }}">
      <input type="hidden" name="bimestre" value="{{ bim }}">
      <div class="diario-topo">
        <label>Aulas dadas no bimestre <input type="number" name="aulas_dadas" min="1" required value="{{ aulas }}"><span class="dica">Vale para toda a turma</span></label>
        <div style="align-self:end"><button type="button" class="botao suave" id="todos-presentes">{{ icone('check') }}Marcar todos presentes</button></div>
      </div>
      <div class="rolagem"><table>
        <thead><tr><th>Estudante</th><th class="num">Nota (0 a 10)</th><th class="num">Presenças</th><th class="num">Frequência</th></tr></thead>
        <tbody>
        {% for l in linhas %}
          <tr data-linha>
            <td><div class="pessoa">{{ avatar(l.nome, l.id) }}<b>{{ l.nome }}</b></div></td>
            <td class="num"><input class="in-nota" type="number" name="nota_{{ l.id }}" min="0" max="10" step="0.1" inputmode="decimal" value="{{ l.nota_txt }}" aria-label="Nota de {{ l.nome }}"></td>
            <td class="num"><input class="in-pres" type="number" name="pres_{{ l.id }}" min="0" step="1" inputmode="numeric" value="{{ l.pres_txt }}" aria-label="Presenças de {{ l.nome }}"></td>
            <td class="num"><span class="freq-prev">–</span></td>
          </tr>
        {% endfor %}
        </tbody>
      </table></div>
      <div class="barra-salvar">
        <span class="dica">Notas abaixo de {{ MEDIA_MINIMA|num }} e frequência abaixo de {{ FREQUENCIA_MINIMA|num(0) }}% ficam em rosa. Lançar de novo atualiza o valor anterior.</span>
        <button class="botao sol" type="submit">{{ icone('check') }}Salvar diário</button>
      </div>
    </form>
  </section>
  {% else %}
  <div class="cartao vazio"><h3>Esta turma ainda não tem estudantes</h3><p>Adicione os estudantes para poder lançar as notas.</p><a class="botao" href="{{ url_for('turma', turma_id=turma_id) }}">Adicionar estudantes</a></div>
  {% endif %}
{% else %}
  <div class="cartao vazio"><h3>Escolha a turma e a disciplina</h3><p>A lista de estudantes aparece aqui para você preencher.</p></div>
{% endif %}
{% endif %}
{% endblock %}
''',
    'painel.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone, avatar %}
{% block titulo %}Painel{% endblock %}
{% block conteudo %}
<section class="hero">
  <div>
    <h1>{{ escola_nome }}</h1>
    <p>Painel de acompanhamento · {{ turma_sel.nome if turma_sel else 'todas as turmas' }}</p>
  </div>
  <form method="get">
    {% if turmas %}
    <select name="turma" aria-label="Escolher turma" data-autosubmit>
      <option value="">Todas as turmas</option>
      {% for t in turmas %}<option value="{{ t.id }}" {{ 'selected' if turma_sel and turma_sel.id == t.id }}>{{ t.nome }}</option>{% endfor %}
    </select>
    {% endif %}
    <a class="botao" href="{{ url_for('lancar') }}">{{ icone('lancar') }}Lançar notas</a>
  </form>
</section>

<section class="numeros" aria-label="Resumo">
  <div class="numero"><div class="icone">{{ icone('estudantes') }}</div><div><strong>{{ total }}</strong><span>Estudantes</span></div></div>
  <div class="numero"><div class="icone sol">{{ icone('estrela') }}</div><div><strong>{{ media_geral|num }}</strong><span>Média geral</span><small>Mínimo esperado: {{ MEDIA_MINIMA|num }}</small></div></div>
  <div class="numero"><div class="icone verde">{{ icone('calendario') }}</div><div><strong>{{ freq_media|num(0) }}{% if freq_media is not none %}%{% endif %}</strong><span>Frequência média</span><small>Mínimo esperado: {{ FREQUENCIA_MINIMA|num(0) }}%</small></div></div>
  <div class="numero {{ 'alerta' if acomp }}"><div class="icone rosa">{{ icone('alerta') }}</div><div><strong>{{ acomp|length }}</strong><span>Em acompanhamento</span></div></div>
</section>

{% if not tem_dados %}
<div class="grade">
  <section class="cartao c7">
    <h2>Primeiros passos</h2><p class="sub">Siga a ordem e em poucos minutos o painel estará completo.</p>
    <ol class="passos">
      <li class="feito">Dar nome à escola<a href="{{ url_for('escola') }}">Ver</a></li>
      <li class="{{ 'feito' if contagens.turmas }}">Criar uma turma<a href="{{ url_for('turmas') }}">Abrir</a></li>
      <li class="{{ 'feito' if contagens.professores }}">Cadastrar professores<a href="{{ url_for('professores') }}">Abrir</a></li>
      <li class="{{ 'feito' if contagens.disciplinas }}">Cadastrar disciplinas<a href="{{ url_for('disciplinas') }}">Abrir</a></li>
      <li class="{{ 'feito' if contagens.estudantes }}">Adicionar estudantes à turma<a href="{{ url_for('estudantes') }}">Abrir</a></li>
      <li class="{{ 'feito' if contagens.notas }}">Lançar notas no diário<a href="{{ url_for('lancar') }}">Abrir</a></li>
    </ol>
  </section>
  <section class="cartao c5 vazio">
    <h3>Só quer ver funcionando?</h3>
    <p>Carregue exemplos fictícios e explore o painel agora.</p>
    <form method="post" action="{{ url_for('dados_ficticios') }}"><button class="botao sol" type="submit">Carregar dados fictícios</button></form>
  </section>
</div>
{% else %}
<div class="grade">
  <section class="cartao c7">
    <h2>Média de cada estudante</h2>
    <p class="sub">A linha tracejada marca a média mínima ({{ MEDIA_MINIMA|num }}).</p>
    <div id="grafico-estudantes"></div>
  </section>

  <section class="cartao c5">
    <h2>Situação da turma</h2>
    <p class="sub">As cores seguem um semáforo: verde, laranja e rosa-vermelho.</p>
    <div class="rosca-bloco">
      <div class="rosca" style="--a:{{ pa }}%;--b:{{ pb }}%"><div class="rosca-centro"><b>{{ n_dados }}</b><span>estudantes</span></div></div>
      <ul class="legenda-lista">
        <li><i class="ponto"></i><span>Em dia</span><b>{{ cont.ok }}</b><small>Média e frequência dentro do esperado</small></li>
        <li><i class="ponto atencao"></i><span>Atenção</span><b>{{ cont.atencao }}</b><small>Um dos dois indicadores está baixo</small></li>
        <li><i class="ponto prioridade"></i><span>Prioridade</span><b>{{ cont.prioridade }}</b><small>Média e frequência baixas</small></li>
      </ul>
    </div>
  </section>

  <section class="cartao c7">
    <h2>Acompanhamento pedagógico</h2>
    <p class="sub">Quem precisa de uma atenção a mais, com uma sugestão de próximo passo.</p>
    {% if acomp %}
    <ul class="lista-acomp">
      {% for a in acomp %}
      <li class="{{ a.status }}">
        <div class="pessoa">{{ avatar(a.nome, a.id) }}<div><a href="{{ url_for('estudante', estudante_id=a.id) }}">{{ a.nome }}</a><small>{{ a.turma }}</small><div class="dica-acao">{{ a.sugestao }}</div></div></div>
        <div class="chips">{% for m in a.motivos %}<span class="etiqueta {{ a.status }}">{{ m }}</span>{% endfor %}</div>
      </li>
      {% endfor %}
    </ul>
    {% else %}<p class="vazio">Nenhum estudante precisa de acompanhamento agora. 🎉</p>{% endif %}
  </section>

  <div class="c5 pilha">
    <section class="cartao"><h2>Como as médias se distribuem</h2><p class="sub">Quantos estudantes em cada faixa.</p><div class="colunas" id="grafico-faixas"></div></section>
    <section class="cartao"><h2>Média por disciplina</h2><p class="sub">Onde a turma vai melhor e onde pior.</p><div id="grafico-disciplinas"></div></section>
  </div>

  {% if not turma_sel and turmas|length > 1 %}
  <section class="cartao c12">
    <h2>Turmas</h2><p class="sub">Clique em uma turma para ver o painel só dela.</p>
    <div class="cartoes-turma">
      {% for t in turmas %}
      <a class="turma-card" href="{{ url_for('painel', turma=t.id) }}">
        <h3>{{ t.nome }}</h3>
        <div class="mini"><span><b>{{ t.qtd }}</b>estudantes</span><span><b>{{ t.media|num }}</b>média</span><span><b>{{ t.freq|num(0) }}{% if t.freq is not none %}%{% endif %}</b>frequência</span></div>
      </a>
      {% endfor %}
    </div>
  </section>
  {% endif %}
</div>
<script type="application/json" id="dados-painel">{{ dados|tojson }}</script>
{% endif %}
{% endblock %}
''',
    'professores.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone, avatar %}
{% block titulo %}Professores{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Professores</h1><p>Cadastre o corpo docente. Depois, vincule cada professor às suas disciplinas.</p></div></div>
<div class="grade">
  <section class="cartao c4">
    <h2>Novo professor</h2><p class="sub">Use dados fictícios nos testes.</p>
    <form class="formulario" method="post">
      <label>Nome completo <input name="nome" required placeholder="Prof. Carlos Lima"></label>
      <label>E-mail <input name="email" type="email" placeholder="carlos@escola.exemplo"><span class="dica">Opcional</span></label>
      <button class="botao" type="submit">{{ icone('mais') }}Cadastrar professor</button>
    </form>
  </section>
  <section class="cartao c8">
    <h2>Corpo docente</h2><p class="sub">{{ lista|length }} professor{{ 'es' if lista|length != 1 }} cadastrado{{ 's' if lista|length != 1 }}.</p>
    {% if lista %}
    <div class="rolagem"><table>
      <thead><tr><th>Professor</th><th>E-mail</th><th>Disciplinas</th><th></th></tr></thead>
      <tbody>
      {% for p in lista %}
        <tr>
          <td><div class="pessoa">{{ avatar(p.nome, p.id) }}<b>{{ p.nome }}</b></div></td>
          <td>{{ p.email or '–' }}</td>
          <td>{% if p.disciplinas %}{{ p.disciplinas }}{% else %}<a href="{{ url_for('disciplinas') }}">Vincular disciplina</a>{% endif %}</td>
          <td><form method="post" action="{{ url_for('excluir_professor', professor_id=p.id) }}" onsubmit="return confirm('Remover {{ p.nome|e }}?')"><button class="botao perigo pequeno" type="submit">Remover</button></form></td>
        </tr>
      {% endfor %}
      </tbody>
    </table></div>
    {% else %}<div class="vazio"><h3>Nenhum professor ainda</h3><p>Cadastre o primeiro no formulário ao lado.</p></div>{% endif %}
  </section>
</div>
{% endblock %}
''',
    'turma.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone, avatar, situacao %}
{% block titulo %}{{ t.nome }}{% endblock %}
{% block conteudo %}
<div class="topo">
  <div><h1>{{ t.nome }}</h1><p>{{ t.turno or 'Turno não informado' }} · {{ alunos|length }} estudante{{ 's' if alunos|length != 1 }}</p></div>
  <div class="chips">
    <a class="botao sol" href="{{ url_for('lancar', turma_id=t.id) }}">{{ icone('lancar') }}Lançar notas</a>
    <a class="botao suave" href="{{ url_for('painel', turma=t.id) }}">{{ icone('painel') }}Ver painel</a>
  </div>
</div>
<div class="grade">
  <section class="cartao c8">
    <h2>Estudantes da turma</h2><p class="sub">Clique no nome para ver o boletim completo.</p>
    {% if alunos %}
    <div class="rolagem"><table>
      <thead><tr><th>Estudante</th><th>Matrícula</th><th class="num">Média</th><th class="num">Freq.</th><th>Situação</th><th></th></tr></thead>
      <tbody>
      {% for e in alunos %}
        <tr>
          <td><div class="pessoa">{{ avatar(e.nome, e.id) }}<a href="{{ url_for('estudante', estudante_id=e.id) }}">{{ e.nome }}</a></div></td>
          <td>{{ e.matricula }}</td>
          <td class="num">{{ e.media|num }}</td>
          <td class="num">{{ e.freq|num(0) }}{% if e.freq is not none %}%{% endif %}</td>
          <td>{{ situacao(e.status) }}</td>
          <td><div class="acoes">
            <a class="botao suave pequeno" href="{{ url_for('editar_estudante', estudante_id=e.id) }}">Editar</a>
            <form method="post" action="{{ url_for('excluir_estudante', estudante_id=e.id) }}" onsubmit="return confirm('Remover {{ e.nome|e }} e todos os lançamentos?')">
              <input type="hidden" name="voltar" value="{{ url_for('turma', turma_id=t.id) }}">
              <button class="botao perigo pequeno" type="submit">Remover</button>
            </form></div></td>
        </tr>
      {% endfor %}
      </tbody>
    </table></div>
    {% else %}<div class="vazio"><h3>Turma vazia</h3><p>Adicione estudantes ao lado: um por vez ou vários de uma vez.</p></div>{% endif %}
  </section>
  <div class="c4 pilha">
    <section class="cartao">
      <h2>Adicionar um estudante</h2><p class="sub">A matrícula é gerada sozinha.</p>
      <form class="formulario" method="post" action="{{ url_for('estudantes') }}">
        <input type="hidden" name="turma_id" value="{{ t.id }}">
        <input type="hidden" name="voltar" value="{{ url_for('turma', turma_id=t.id) }}">
        <label>Nome completo <input name="nome" required placeholder="Maria Souza"></label>
        <button class="botao" type="submit">{{ icone('mais') }}Adicionar</button>
      </form>
    </section>
    <section class="cartao">
      <h2>Adicionar vários de uma vez</h2><p class="sub">Escreva um nome por linha.</p>
      <form class="formulario" method="post" action="{{ url_for('adicionar_lote', turma_id=t.id) }}">
        <textarea name="nomes" placeholder="Maria Souza&#10;João Lima&#10;Ana Paula"></textarea>
        <button class="botao suave" type="submit">{{ icone('mais') }}Adicionar todos</button>
      </form>
    </section>
    <form method="post" action="{{ url_for('excluir_turma', turma_id=t.id) }}" onsubmit="return confirm('Excluir a turma {{ t.nome|e }}?')">
      <button class="botao perigo" type="submit">{{ icone('lixo') }}Excluir esta turma</button>
    </form>
  </div>
</div>
{% endblock %}
''',
    'turmas.html': r'''{% extends "base.html" %}
{% from "_macros.html" import icone %}
{% block titulo %}Turmas{% endblock %}
{% block conteudo %}
<div class="topo"><div><h1>Turmas</h1><p>Crie as turmas da escola. Depois, abra cada uma para adicionar os estudantes.</p></div></div>
<div class="grade">
  <section class="cartao c4">
    <h2>Nova turma</h2><p class="sub">Ex.: 1º DS - A</p>
    <form class="formulario" method="post">
      <label>Nome da turma <input name="nome" required maxlength="40" placeholder="1º DS - A"></label>
      <label>Turno
        <select name="turno"><option value="">Não informar</option><option>Manhã</option><option>Tarde</option><option>Noite</option><option>Integral</option></select>
      </label>
      <button class="botao" type="submit">{{ icone('mais') }}Criar turma</button>
    </form>
  </section>
  <section class="cartao c8">
    <h2>Turmas da escola</h2><p class="sub">{{ lista|length }} turma{{ 's' if lista|length != 1 }} cadastrada{{ 's' if lista|length != 1 }}.</p>
    {% if lista %}
    <div class="cartoes-turma">
      {% for t in lista %}
      <a class="turma-card" href="{{ url_for('turma', turma_id=t.id) }}">
        <div><h3>{{ t.nome }}</h3><span class="dica">{{ t.turno or 'Turno não informado' }}</span></div>
        <div class="mini"><span><b>{{ t.qtd }}</b>estudantes</span><span><b>{{ t.media|num }}</b>média</span><span><b>{{ t.freq|num(0) }}{% if t.freq is not none %}%{% endif %}</b>freq.</span></div>
      </a>
      {% endfor %}
    </div>
    {% else %}<div class="vazio"><h3>Nenhuma turma ainda</h3><p>Crie a primeira no formulário ao lado.</p></div>{% endif %}
  </section>
</div>
{% endblock %}
''',
}


app.jinja_loader = DictLoader(TEMPLATES)

ICONES = {
    "painel": '<rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/>',
    "lancar": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    "consultar": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    "turmas": '<path d="m12 2 10 5-10 5L2 7Z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
    "estudantes": '<path d="m22 10-10-5L2 10l10 5Z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/>',
    "professores": '<circle cx="12" cy="8" r="4"/><path d="M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/>',
    "disciplinas": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/>',
    "escola": '<path d="M3 21h18"/><path d="M5 21V7l7-4 7 4v14"/><path d="M9 21v-4h6v4M9 10h.01M15 10h.01M9 13h.01M15 13h.01"/>',
    "estrela": '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9Z"/>',
    "calendario": '<rect x="3" y="4" width="18" height="18" rx="3"/><path d="M16 2v4M8 2v4M3 10h18m-11 5 2 2 4-4"/>',
    "alerta": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "mais": '<path d="M12 5v14M5 12h14"/>',
    "lixo": '<path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2m3 0-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>',
    "editar": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
}


# ---------------------------------------------------------------- banco de dados
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DATABASE) as con:
        con.executescript(SCHEMA)


# ---------------------------------------------------------------- utilitários
def fmt_num(valor, casas=1):
    if valor is None:
        return "–"
    return f"{valor:.{casas}f}".replace(".", ",")


def iniciais(nome):
    partes = nome.split()
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][0].upper()
    return (partes[0][0] + partes[-1][0]).upper()


STATUS_ROTULO = {"ok": "Em dia", "atencao": "Atenção", "prioridade": "Prioridade", "sem-dados": "Sem lançamentos"}

app.jinja_env.filters["num"] = fmt_num
app.jinja_env.filters["iniciais"] = iniciais
app.jinja_env.globals.update(
    STATUS_ROTULO=STATUS_ROTULO, MEDIA_MINIMA=MEDIA_MINIMA, FREQUENCIA_MINIMA=FREQUENCIA_MINIMA, ICONES=ICONES
)


def classificar(media, freq):
    motivos = []
    if media is not None and media < MEDIA_MINIMA:
        motivos.append(f"Média {fmt_num(media)}")
    if freq is not None and freq < FREQUENCIA_MINIMA:
        motivos.append(f"Frequência {fmt_num(freq, 0)}%")
    if media is None and freq is None:
        return "sem-dados", [], ""
    if len(motivos) == 2:
        return "prioridade", motivos, "Reunião com a família e plano de reforço"
    if motivos and motivos[0].startswith("Média"):
        return "atencao", motivos, "Oferecer aulas de reforço"
    if motivos:
        return "atencao", motivos, "Conversar com a família sobre as faltas"
    return "ok", [], ""


def para_float(texto):
    return float(str(texto).strip().replace(",", "."))


def seguro(destino, padrao):
    return destino if destino and destino.startswith("/") and not destino.startswith("//") else padrao


def nova_matricula(db):
    ano = date.today().year
    n = db.execute("SELECT COUNT(*) FROM estudantes").fetchone()[0] + 1
    while True:
        m = f"{ano}{n:04d}"
        if not db.execute("SELECT 1 FROM estudantes WHERE matricula = ?", (m,)).fetchone():
            return m
        n += 1


def alunos_resumo(db, turma_id=None):
    sql = """
        SELECT e.id, e.nome, e.matricula, e.turma_id, t.nome AS turma,
               (SELECT AVG(valor) FROM notas n WHERE n.estudante_id = e.id) AS media,
               (SELECT 100.0 * SUM(presencas) / SUM(aulas_dadas)
                  FROM frequencias f WHERE f.estudante_id = e.id) AS freq
          FROM estudantes e JOIN turmas t ON t.id = e.turma_id"""
    args = ()
    if turma_id:
        sql += " WHERE e.turma_id = ?"
        args = (turma_id,)
    sql += " ORDER BY e.nome"
    resultado = []
    for r in get_db().execute(sql, args).fetchall():
        status, motivos, sugestao = classificar(r["media"], r["freq"])
        item = dict(r)
        item.update(status=status, motivos=motivos, sugestao=sugestao)
        resultado.append(item)
    return resultado


def turmas_resumo(db):
    return db.execute(
        """SELECT t.id, t.nome, t.turno,
                  (SELECT COUNT(*) FROM estudantes x WHERE x.turma_id = t.id) AS qtd,
                  (SELECT AVG(n.valor) FROM notas n JOIN estudantes x ON x.id = n.estudante_id
                    WHERE x.turma_id = t.id) AS media,
                  (SELECT 100.0 * SUM(f.presencas) / SUM(f.aulas_dadas) FROM frequencias f
                     JOIN estudantes x ON x.id = f.estudante_id WHERE x.turma_id = t.id) AS freq
             FROM turmas t ORDER BY t.nome"""
    ).fetchall()


# ---------------------------------------------------------------- escola (nome) e arquivos
@app.context_processor
def contexto():
    row = get_db().execute("SELECT nome FROM escola WHERE id = 1").fetchone()
    return {"escola_nome": row["nome"] if row else None}


@app.before_request
def exigir_escola():
    if request.endpoint in (None, "bem_vindo", "estilo", "javascript"):
        return None
    if not get_db().execute("SELECT 1 FROM escola WHERE id = 1").fetchone():
        return redirect(url_for("bem_vindo"))
    return None


@app.route("/estilo.css")
def estilo():
    return Response(CSS, mimetype="text/css")


@app.route("/app.js")
def javascript():
    return Response(JS, mimetype="application/javascript")


def salvar_nome_escola(db, nome):
    db.execute(
        "INSERT INTO escola (id, nome) VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET nome = excluded.nome",
        (nome,),
    )
    db.commit()


@app.route("/bem-vindo", methods=["GET", "POST"])
def bem_vindo():
    db = get_db()
    if db.execute("SELECT 1 FROM escola WHERE id = 1").fetchone():
        return redirect(url_for("painel"))
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if nome:
            salvar_nome_escola(db, nome)
            flash(f"Tudo pronto! Bem-vindo(a) à {nome}.", "ok")
            return redirect(url_for("painel"))
        flash("Digite o nome da escola para continuar.", "erro")
    return render_template("bem_vindo.html")


@app.route("/escola", methods=["GET", "POST"])
def escola():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if nome:
            salvar_nome_escola(db, nome)
            flash("Nome da escola atualizado.", "ok")
        else:
            flash("O nome da escola não pode ficar vazio.", "erro")
        return redirect(url_for("escola"))
    return render_template("escola.html")


# ---------------------------------------------------------------- painel
@app.route("/")
def painel():
    db = get_db()
    turmas_ = turmas_resumo(db)
    turma_id = request.args.get("turma", type=int)
    turma_sel = next((t for t in turmas_ if t["id"] == turma_id), None)
    turma_id = turma_sel["id"] if turma_sel else None

    alunos = alunos_resumo(db, turma_id)
    filtro = " WHERE e.turma_id = ?" if turma_id else ""
    args = (turma_id,) if turma_id else ()
    media_geral = db.execute(
        "SELECT AVG(n.valor) FROM notas n JOIN estudantes e ON e.id = n.estudante_id" + filtro, args
    ).fetchone()[0]
    freq_media = db.execute(
        "SELECT 100.0 * SUM(f.presencas) / SUM(f.aulas_dadas) FROM frequencias f "
        "JOIN estudantes e ON e.id = f.estudante_id" + filtro, args
    ).fetchone()[0]
    por_disc = db.execute(
        "SELECT d.nome AS label, AVG(n.valor) AS value FROM notas n "
        "JOIN disciplinas d ON d.id = n.disciplina_id JOIN estudantes e ON e.id = n.estudante_id"
        + filtro + " GROUP BY d.id ORDER BY d.nome", args
    ).fetchall()

    com_dados = [a for a in alunos if a["media"] is not None]
    acomp = [a for a in alunos if a["status"] in ("atencao", "prioridade")]
    acomp.sort(key=lambda a: (a["status"] != "prioridade", a["media"] if a["media"] is not None else 99))
    cont = {k: sum(1 for a in alunos if a["status"] == k) for k in ("ok", "atencao", "prioridade")}
    total_c = max(1, sum(cont.values()))
    pa = round(100 * cont["ok"] / total_c, 2)
    pb = round(100 * (cont["ok"] + cont["atencao"]) / total_c, 2)

    faixas = [0, 0, 0, 0]
    for a in com_dados:
        m = a["media"]
        faixas[0 if m < 4 else 1 if m < 6 else 2 if m < 8 else 3] += 1

    dados = {
        "estudantes": [{"label": a["nome"], "value": round(a["media"], 2), "status": a["status"]} for a in com_dados],
        "faixas": faixas,
        "disciplinas": [{"label": r["label"], "value": round(r["value"], 2)} for r in por_disc],
        "limiar": MEDIA_MINIMA,
    }
    contagens = {
        "turmas": len(turmas_),
        "professores": db.execute("SELECT COUNT(*) FROM professores").fetchone()[0],
        "disciplinas": db.execute("SELECT COUNT(*) FROM disciplinas").fetchone()[0],
        "estudantes": db.execute("SELECT COUNT(*) FROM estudantes").fetchone()[0],
        "notas": db.execute("SELECT COUNT(*) FROM notas").fetchone()[0],
    }
    return render_template(
        "painel.html", turmas=turmas_, turma_sel=turma_sel, total=len(alunos), media_geral=media_geral,
        freq_media=freq_media, acomp=acomp, cont=cont, pa=pa, pb=pb, n_dados=len(com_dados),
        dados=dados, tem_dados=bool(com_dados), contagens=contagens,
    )


# ---------------------------------------------------------------- turmas
@app.route("/turmas", methods=["GET", "POST"])
def turmas():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        turno = request.form.get("turno", "").strip() or None
        if not nome:
            flash("Dê um nome à turma. Ex.: 1º DS - A.", "erro")
        else:
            try:
                db.execute("INSERT INTO turmas (nome, turno) VALUES (?, ?)", (nome, turno))
                db.commit()
                flash(f"Turma {nome} criada. Agora é só adicionar os estudantes.", "ok")
                return redirect(url_for("turmas"))
            except sqlite3.IntegrityError:
                flash("Já existe uma turma com esse nome.", "erro")
    return render_template("turmas.html", lista=turmas_resumo(db))


@app.route("/turmas/<int:turma_id>")
def turma(turma_id):
    db = get_db()
    t = db.execute("SELECT * FROM turmas WHERE id = ?", (turma_id,)).fetchone()
    if t is None:
        flash("Turma não encontrada.", "erro")
        return redirect(url_for("turmas"))
    return render_template("turma.html", t=t, alunos=alunos_resumo(db, turma_id))


@app.route("/turmas/<int:turma_id>/excluir", methods=["POST"])
def excluir_turma(turma_id):
    db = get_db()
    if db.execute("SELECT 1 FROM estudantes WHERE turma_id = ?", (turma_id,)).fetchone():
        flash("Esta turma ainda tem estudantes. Remova ou mude os estudantes de turma antes de excluí-la.", "erro")
    else:
        db.execute("DELETE FROM turmas WHERE id = ?", (turma_id,))
        db.commit()
        flash("Turma excluída.", "ok")
    return redirect(url_for("turmas"))


@app.route("/turmas/<int:turma_id>/lote", methods=["POST"])
def adicionar_lote(turma_id):
    db = get_db()
    nomes = [n.strip() for n in request.form.get("nomes", "").splitlines() if n.strip()]
    for nome in nomes:
        db.execute(
            "INSERT INTO estudantes (nome, matricula, turma_id) VALUES (?, ?, ?)",
            (nome, nova_matricula(db), turma_id),
        )
    db.commit()
    flash(f"{len(nomes)} estudante(s) adicionado(s) à turma." if nomes else "Escreva ao menos um nome.", "ok" if nomes else "erro")
    return redirect(url_for("turma", turma_id=turma_id))


# ---------------------------------------------------------------- estudantes
@app.route("/estudantes", methods=["GET", "POST"])
def estudantes():
    db = get_db()
    turmas_ = db.execute("SELECT id, nome FROM turmas ORDER BY nome").fetchall()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        turma_id = request.form.get("turma_id", type=int)
        matricula = request.form.get("matricula", "").strip() or nova_matricula(db)
        if not nome or not turma_id:
            flash("Informe o nome e escolha a turma do estudante.", "erro")
        else:
            try:
                db.execute(
                    "INSERT INTO estudantes (nome, matricula, turma_id) VALUES (?, ?, ?)",
                    (nome, matricula, turma_id),
                )
                db.commit()
                flash(f"{nome} foi cadastrado(a).", "ok")
                return redirect(seguro(request.form.get("voltar"), url_for("estudantes")))
            except sqlite3.IntegrityError:
                flash("Já existe um estudante com essa matrícula.", "erro")
    filtro = request.args.get("turma", type=int)
    return render_template("estudantes.html", lista=alunos_resumo(db, filtro), turmas=turmas_, filtro=filtro)


@app.route("/estudantes/<int:estudante_id>")
def estudante(estudante_id):
    db = get_db()
    est = next((e for e in alunos_resumo(db) if e["id"] == estudante_id), None)
    if est is None:
        flash("Estudante não encontrado.", "erro")
        return redirect(url_for("estudantes"))
    por_disc = db.execute(
        """SELECT d.nome AS disciplina,
                  (SELECT AVG(valor) FROM notas n WHERE n.estudante_id = :e AND n.disciplina_id = d.id) AS media,
                  (SELECT 100.0 * SUM(presencas) / SUM(aulas_dadas) FROM frequencias f
                    WHERE f.estudante_id = :e AND f.disciplina_id = d.id) AS freq
             FROM disciplinas d
            WHERE d.id IN (SELECT disciplina_id FROM notas WHERE estudante_id = :e)
            ORDER BY d.nome""", {"e": estudante_id}).fetchall()
    por_bim = db.execute(
        "SELECT bimestre, AVG(valor) AS media FROM notas WHERE estudante_id = ? GROUP BY bimestre ORDER BY bimestre",
        (estudante_id,),
    ).fetchall()
    return render_template(
        "estudante.html", e=est, por_disc=por_disc, por_bim=por_bim,
        lancamentos=consultar_lancamentos(db, estudante_id=estudante_id),
    )


@app.route("/estudantes/<int:estudante_id>/editar", methods=["GET", "POST"])
def editar_estudante(estudante_id):
    db = get_db()
    e = db.execute("SELECT * FROM estudantes WHERE id = ?", (estudante_id,)).fetchone()
    if e is None:
        return redirect(url_for("estudantes"))
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        matricula = request.form.get("matricula", "").strip()
        turma_id = request.form.get("turma_id", type=int)
        if not (nome and matricula and turma_id):
            flash("Preencha nome, matrícula e turma.", "erro")
        else:
            try:
                db.execute("UPDATE estudantes SET nome=?, matricula=?, turma_id=? WHERE id=?",
                           (nome, matricula, turma_id, estudante_id))
                db.commit()
                flash("Dados do estudante atualizados.", "ok")
                return redirect(url_for("estudante", estudante_id=estudante_id))
            except sqlite3.IntegrityError:
                flash("Essa matrícula já pertence a outro estudante.", "erro")
    turmas_ = db.execute("SELECT id, nome FROM turmas ORDER BY nome").fetchall()
    return render_template("estudante_editar.html", e=e, turmas=turmas_)


@app.route("/estudantes/<int:estudante_id>/excluir", methods=["POST"])
def excluir_estudante(estudante_id):
    db = get_db()
    db.execute("DELETE FROM estudantes WHERE id = ?", (estudante_id,))
    db.commit()
    flash("Estudante removido junto com seus lançamentos.", "ok")
    return redirect(seguro(request.form.get("voltar"), url_for("estudantes")))


# ---------------------------------------------------------------- professores
@app.route("/professores", methods=["GET", "POST"])
def professores():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("Informe o nome do professor.", "erro")
        else:
            db.execute("INSERT INTO professores (nome, email) VALUES (?, ?)",
                       (nome, request.form.get("email", "").strip() or None))
            db.commit()
            flash(f"{nome} foi cadastrado(a). Agora vincule a uma disciplina.", "ok")
            return redirect(url_for("professores"))
    lista = db.execute(
        """SELECT p.id, p.nome, p.email, GROUP_CONCAT(d.nome, ', ') AS disciplinas
             FROM professores p LEFT JOIN disciplinas d ON d.professor_id = p.id
            GROUP BY p.id ORDER BY p.nome"""
    ).fetchall()
    return render_template("professores.html", lista=lista)


@app.route("/professores/<int:professor_id>/excluir", methods=["POST"])
def excluir_professor(professor_id):
    db = get_db()
    db.execute("DELETE FROM professores WHERE id = ?", (professor_id,))
    db.commit()
    flash("Professor removido. Suas disciplinas ficaram sem responsável.", "ok")
    return redirect(url_for("professores"))


# ---------------------------------------------------------------- disciplinas
@app.route("/disciplinas", methods=["GET", "POST"])
def disciplinas():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("Informe o nome da disciplina.", "erro")
        else:
            try:
                db.execute("INSERT INTO disciplinas (nome, professor_id) VALUES (?, ?)",
                           (nome, request.form.get("professor_id", type=int)))
                db.commit()
                flash(f"Disciplina {nome} cadastrada.", "ok")
                return redirect(url_for("disciplinas"))
            except sqlite3.IntegrityError:
                flash("Essa disciplina já existe.", "erro")
    lista = db.execute(
        """SELECT d.id, d.nome, d.professor_id, p.nome AS professor
             FROM disciplinas d LEFT JOIN professores p ON p.id = d.professor_id ORDER BY d.nome"""
    ).fetchall()
    profs = db.execute("SELECT id, nome FROM professores ORDER BY nome").fetchall()
    return render_template("disciplinas.html", lista=lista, professores=profs)


@app.route("/disciplinas/<int:disciplina_id>/professor", methods=["POST"])
def trocar_professor(disciplina_id):
    db = get_db()
    db.execute("UPDATE disciplinas SET professor_id = ? WHERE id = ?",
               (request.form.get("professor_id", type=int), disciplina_id))
    db.commit()
    flash("Professor da disciplina atualizado.", "ok")
    return redirect(url_for("disciplinas"))


@app.route("/disciplinas/<int:disciplina_id>/excluir", methods=["POST"])
def excluir_disciplina(disciplina_id):
    db = get_db()
    db.execute("DELETE FROM disciplinas WHERE id = ?", (disciplina_id,))
    db.commit()
    flash("Disciplina removida junto com suas notas.", "ok")
    return redirect(url_for("disciplinas"))


# ---------------------------------------------------------------- diário: lançar notas da turma
@app.route("/lancar", methods=["GET", "POST"])
def lancar():
    db = get_db()
    turmas_ = db.execute("SELECT id, nome FROM turmas ORDER BY nome").fetchall()
    disc_ = db.execute("SELECT id, nome FROM disciplinas ORDER BY nome").fetchall()
    turma_id = request.values.get("turma_id", type=int)
    disc_id = request.values.get("disciplina_id", type=int)
    bim = request.values.get("bimestre", 1, type=int)
    if bim not in (1, 2, 3, 4):
        bim = 1

    linhas, aulas_form, enviado = [], None, None
    if turma_id and disc_id:
        linhas = [dict(r) for r in db.execute(
            """SELECT e.id, e.nome, n.valor AS nota, f.presencas, f.aulas_dadas
                 FROM estudantes e
                 LEFT JOIN notas n ON n.estudante_id = e.id AND n.disciplina_id = ? AND n.bimestre = ?
                 LEFT JOIN frequencias f ON f.estudante_id = e.id AND f.disciplina_id = ? AND f.bimestre = ?
                WHERE e.turma_id = ? ORDER BY e.nome""",
            (disc_id, bim, disc_id, bim, turma_id)).fetchall()]

    if request.method == "POST" and linhas:
        erros, salvar = [], []
        try:
            aulas = int(request.form.get("aulas_dadas", ""))
            if aulas <= 0:
                raise ValueError
        except ValueError:
            aulas = None
            erros.append("Informe o total de aulas dadas (maior que zero).")
        enviado = {}
        for l in linhas:
            n_txt = request.form.get(f"nota_{l['id']}", "").strip()
            p_txt = request.form.get(f"pres_{l['id']}", "").strip()
            enviado[l["id"]] = (n_txt, p_txt)
            nota = pres = None
            if n_txt:
                try:
                    nota = para_float(n_txt)
                    if not 0 <= nota <= 10:
                        erros.append(f"{l['nome']}: a nota deve estar entre 0 e 10.")
                except ValueError:
                    erros.append(f"{l['nome']}: nota inválida.")
            if p_txt and aulas:
                try:
                    pres = int(p_txt)
                    if not 0 <= pres <= aulas:
                        erros.append(f"{l['nome']}: as presenças não podem passar de {aulas}.")
                except ValueError:
                    erros.append(f"{l['nome']}: presenças inválidas.")
            if nota is not None or pres is not None:
                salvar.append((l["id"], nota, pres))
        aulas_form = request.form.get("aulas_dadas", "")
        if erros:
            for e in erros[:4]:
                flash(e, "erro")
            if len(erros) > 4:
                flash(f"E mais {len(erros) - 4} erro(s). Corrija e salve de novo.", "erro")
        elif not salvar:
            flash("Preencha ao menos uma nota ou presença antes de salvar.", "erro")
        else:
            for est_id, nota, pres in salvar:
                if nota is not None:
                    db.execute(
                        """INSERT INTO notas (estudante_id, disciplina_id, bimestre, valor) VALUES (?, ?, ?, ?)
                           ON CONFLICT (estudante_id, disciplina_id, bimestre) DO UPDATE SET valor = excluded.valor""",
                        (est_id, disc_id, bim, nota))
                if pres is not None:
                    db.execute(
                        """INSERT INTO frequencias (estudante_id, disciplina_id, bimestre, aulas_dadas, presencas)
                           VALUES (?, ?, ?, ?, ?)
                           ON CONFLICT (estudante_id, disciplina_id, bimestre)
                           DO UPDATE SET aulas_dadas = excluded.aulas_dadas, presencas = excluded.presencas""",
                        (est_id, disc_id, bim, aulas, pres))
            db.commit()
            flash(f"Diário salvo! {len(salvar)} estudante(s) atualizado(s). Veja o resultado em Consultar ou no Painel.", "ok")
            return redirect(url_for("lancar", turma_id=turma_id, disciplina_id=disc_id, bimestre=bim))

    if aulas_form is None:
        existentes = [l["aulas_dadas"] for l in linhas if l["aulas_dadas"]]
        aulas_form = max(existentes) if existentes else 40
    if enviado:
        for l in linhas:
            l["nota_txt"], l["pres_txt"] = enviado[l["id"]]
    else:
        for l in linhas:
            l["nota_txt"] = "" if l["nota"] is None else f"{l['nota']:g}"
            l["pres_txt"] = "" if l["presencas"] is None else str(l["presencas"])
    return render_template("lancar.html", turmas=turmas_, disciplinas=disc_, turma_id=turma_id,
                           disc_id=disc_id, bim=bim, linhas=linhas, aulas=aulas_form)


# ---------------------------------------------------------------- consultar
def consultar_lancamentos(db, estudante_id=None, turma_id=None, disciplina_id=None, bimestre=None, busca=None):
    sql = """
        SELECT e.id AS est_id, e.nome, t.nome AS turma, d.id AS disc_id, d.nome AS disciplina,
               k.bimestre, n.valor AS nota, f.aulas_dadas, f.presencas,
               CASE WHEN f.aulas_dadas > 0 THEN 100.0 * f.presencas / f.aulas_dadas END AS freq
          FROM (SELECT estudante_id, disciplina_id, bimestre FROM notas
                UNION SELECT estudante_id, disciplina_id, bimestre FROM frequencias) k
          JOIN estudantes e ON e.id = k.estudante_id
          JOIN turmas t ON t.id = e.turma_id
          JOIN disciplinas d ON d.id = k.disciplina_id
          LEFT JOIN notas n ON n.estudante_id = k.estudante_id AND n.disciplina_id = k.disciplina_id AND n.bimestre = k.bimestre
          LEFT JOIN frequencias f ON f.estudante_id = k.estudante_id AND f.disciplina_id = k.disciplina_id AND f.bimestre = k.bimestre
         WHERE 1 = 1"""
    args = []
    for cond, val in (("e.id = ?", estudante_id), ("e.turma_id = ?", turma_id), ("d.id = ?", disciplina_id),
                      ("k.bimestre = ?", bimestre)):
        if val:
            sql += " AND " + cond
            args.append(val)
    if busca:
        sql += " AND e.nome LIKE ?"
        args.append(f"%{busca}%")
    sql += " ORDER BY e.nome, d.nome, k.bimestre"
    return db.execute(sql, args).fetchall()


@app.route("/consultar")
def consultar():
    db = get_db()
    f = {
        "busca": request.args.get("busca", "").strip(),
        "turma": request.args.get("turma", type=int),
        "disciplina": request.args.get("disciplina", type=int),
        "bimestre": request.args.get("bimestre", type=int),
    }
    linhas = consultar_lancamentos(db, turma_id=f["turma"], disciplina_id=f["disciplina"],
                                   bimestre=f["bimestre"], busca=f["busca"])
    return render_template(
        "consultar.html", linhas=linhas, f=f,
        turmas=db.execute("SELECT id, nome FROM turmas ORDER BY nome").fetchall(),
        disciplinas=db.execute("SELECT id, nome FROM disciplinas ORDER BY nome").fetchall(),
    )


@app.route("/lancamentos/excluir", methods=["POST"])
def excluir_lancamento():
    db = get_db()
    chave = (request.form.get("estudante_id", type=int), request.form.get("disciplina_id", type=int),
             request.form.get("bimestre", type=int))
    db.execute("DELETE FROM notas WHERE estudante_id=? AND disciplina_id=? AND bimestre=?", chave)
    db.execute("DELETE FROM frequencias WHERE estudante_id=? AND disciplina_id=? AND bimestre=?", chave)
    db.commit()
    flash("Lançamento removido.", "ok")
    return redirect(seguro(request.form.get("voltar"), url_for("consultar")))


# ---------------------------------------------------------------- dados fictícios
@app.route("/dados-ficticios", methods=["POST"])
def dados_ficticios():
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM estudantes").fetchone()[0]:
        flash("Já existem estudantes cadastrados; os dados fictícios não foram adicionados.", "erro")
        return redirect(url_for("painel"))
    rnd = random.Random(42)

    def obter(tabela, nome, extra="", args=()):
        db.execute(f"INSERT OR IGNORE INTO {tabela} (nome{extra[0] if extra else ''}) VALUES (?{extra[1] if extra else ''})", (nome, *args))
        return db.execute(f"SELECT id FROM {tabela} WHERE nome = ?", (nome,)).fetchone()[0]

    t_ids = [obter("turmas", "1º DS - A", (", turno", ", ?"), ("Manhã",)),
             obter("turmas", "2º DS - A", (", turno", ", ?"), ("Tarde",))]
    p_ids = [obter("professores", n, (", email", ", ?"), (e,)) for n, e in (
        ("Profa. Marina Duarte", "marina@escola.exemplo"), ("Prof. Rogério Campos", "rogerio@escola.exemplo"),
        ("Profa. Letícia Prado", "leticia@escola.exemplo"))]
    d_ids = [obter("disciplinas", n, (", professor_id", ", ?"), (p_ids[i % 3],)) for i, n in enumerate(
        ("Lógica de Programação", "Banco de Dados", "Matemática", "Língua Portuguesa"))]

    alunos = [
        ("Ana Beatriz Lima", 0, 8.6, .97), ("Bruno Henrique Souza", 0, 5.1, .82), ("Camila Rocha", 0, 7.4, .93),
        ("Daniel Ferreira", 0, 4.3, .64), ("Eduarda Martins", 0, 9.1, .99), ("Felipe Andrade", 0, 6.6, .71),
        ("Gabriela Nunes", 0, 7.9, .90), ("Henrique Barros", 1, 3.8, .88), ("Isabela Teixeira", 1, 6.9, .95),
        ("João Pedro Alves", 1, 5.6, .68), ("Karen Oliveira", 1, 8.2, .96), ("Lucas Mendes", 1, 7.1, .85),
        ("Mariana Costa", 1, 6.2, .92), ("Nicolas Pereira", 1, 4.9, .78),
    ]
    for nome, ti, nivel, assid in alunos:
        eid = db.execute("INSERT INTO estudantes (nome, matricula, turma_id) VALUES (?, ?, ?)",
                         (nome, nova_matricula(db), t_ids[ti])).lastrowid
        for did in d_ids:
            for bim in (1, 2):
                nota = max(0, min(10, round(rnd.gauss(nivel, 0.9), 1)))
                aulas = 40
                pres = max(0, min(aulas, round(aulas * rnd.gauss(assid, 0.04))))
                db.execute("INSERT INTO notas (estudante_id, disciplina_id, bimestre, valor) VALUES (?,?,?,?)", (eid, did, bim, nota))
                db.execute("INSERT INTO frequencias (estudante_id, disciplina_id, bimestre, aulas_dadas, presencas) VALUES (?,?,?,?,?)",
                           (eid, did, bim, aulas, pres))
    db.commit()
    flash("Dados fictícios carregados: 2 turmas, 3 professores, 4 disciplinas e 14 estudantes.", "ok")
    return redirect(url_for("painel"))


init_db()

if __name__ == "__main__":
    print("Abra http://127.0.0.1:5000 no navegador")
    app.run(debug=True)
