"""Caderneta Escolar - sistema de acompanhamento de desempenho (Flask + SQLite)."""
import os
import random
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "escola.db")

MEDIA_MINIMA = 6.0      # abaixo disso o estudante precisa de acompanhamento
FREQUENCIA_MINIMA = 75.0  # abaixo disso (em %) também

app = Flask(__name__)
app.secret_key = "caderneta-escolar-chave-de-estudo"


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
        with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
            con.executescript(f.read())


# ---------------------------------------------------------------- utilitários
def fmt_num(valor, casas=1):
    if valor is None:
        return "–"
    return f"{valor:.{casas}f}".replace(".", ",")


STATUS_ROTULO = {
    "ok": "Em dia",
    "atencao": "Atenção",
    "prioridade": "Prioridade",
    "sem-dados": "Sem lançamentos",
}


def classificar(media, freq):
    motivos = []
    if media is not None and media < MEDIA_MINIMA:
        motivos.append(f"Média {fmt_num(media)} (mínimo {fmt_num(MEDIA_MINIMA)})")
    if freq is not None and freq < FREQUENCIA_MINIMA:
        motivos.append(f"Frequência {fmt_num(freq, 0)}% (mínimo {fmt_num(FREQUENCIA_MINIMA, 0)}%)")
    if media is None and freq is None:
        return "sem-dados", []
    if len(motivos) == 2:
        return "prioridade", motivos
    if motivos:
        return "atencao", motivos
    return "ok", []


app.jinja_env.filters["num"] = fmt_num
app.jinja_env.globals["STATUS_ROTULO"] = STATUS_ROTULO
app.jinja_env.globals["MEDIA_MINIMA"] = MEDIA_MINIMA
app.jinja_env.globals["FREQUENCIA_MINIMA"] = FREQUENCIA_MINIMA


def resumo_estudantes(db):
    linhas = db.execute(
        """
        SELECT e.id, e.nome, e.matricula, e.turma,
               (SELECT AVG(valor) FROM notas n WHERE n.estudante_id = e.id) AS media,
               (SELECT 100.0 * SUM(presencas) / SUM(aulas_dadas)
                  FROM frequencias f WHERE f.estudante_id = e.id) AS freq
          FROM estudantes e
         ORDER BY e.nome
        """
    ).fetchall()
    resultado = []
    for r in linhas:
        status, motivos = classificar(r["media"], r["freq"])
        item = dict(r)
        item.update(status=status, motivos=motivos)
        resultado.append(item)
    return resultado


def para_float(texto):
    return float(str(texto).strip().replace(",", "."))


# ---------------------------------------------------------------- painel
@app.route("/")
def painel():
    db = get_db()
    estudantes = resumo_estudantes(db)
    media_geral = db.execute("SELECT AVG(valor) FROM notas").fetchone()[0]
    freq_media = db.execute(
        "SELECT 100.0 * SUM(presencas) / SUM(aulas_dadas) FROM frequencias"
    ).fetchone()[0]

    com_dados = [e for e in estudantes if e["media"] is not None]
    acompanhamento = [e for e in estudantes if e["status"] in ("atencao", "prioridade")]
    acompanhamento.sort(key=lambda e: (e["status"] != "prioridade", e["media"] or 0))

    faixas = [0, 0, 0, 0]  # 0-3,9 | 4-5,9 | 6-7,9 | 8-10
    for e in com_dados:
        m = e["media"]
        faixas[0 if m < 4 else 1 if m < 6 else 2 if m < 8 else 3] += 1

    por_disciplina = db.execute(
        """SELECT d.nome AS label, AVG(n.valor) AS value
             FROM notas n JOIN disciplinas d ON d.id = n.disciplina_id
            GROUP BY d.id ORDER BY d.nome"""
    ).fetchall()

    dados = {
        "estudantes": [
            {"label": e["nome"], "value": round(e["media"], 2), "status": e["status"]}
            for e in com_dados
        ],
        "faixas": faixas,
        "disciplinas": [{"label": r["label"], "value": round(r["value"], 2)} for r in por_disciplina],
        "limiar": MEDIA_MINIMA,
    }
    return render_template(
        "painel.html",
        total=len(estudantes),
        media_geral=media_geral,
        freq_media=freq_media,
        acompanhamento=acompanhamento,
        dados=dados,
        tem_dados=bool(com_dados),
    )


# ---------------------------------------------------------------- estudantes
@app.route("/estudantes", methods=["GET", "POST"])
def estudantes():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        matricula = request.form.get("matricula", "").strip()
        turma = request.form.get("turma", "").strip()
        if not (nome and matricula and turma):
            flash("Preencha nome, matrícula e turma.", "erro")
        else:
            try:
                db.execute(
                    "INSERT INTO estudantes (nome, matricula, turma) VALUES (?, ?, ?)",
                    (nome, matricula, turma),
                )
                db.commit()
                flash(f"{nome} foi cadastrado(a).", "ok")
                return redirect(url_for("estudantes"))
            except sqlite3.IntegrityError:
                flash("Já existe um estudante com essa matrícula.", "erro")
    return render_template("estudantes.html", lista=resumo_estudantes(db))


@app.route("/estudantes/<int:estudante_id>")
def estudante(estudante_id):
    db = get_db()
    est = next((e for e in resumo_estudantes(db) if e["id"] == estudante_id), None)
    if est is None:
        flash("Estudante não encontrado.", "erro")
        return redirect(url_for("estudantes"))
    por_disc = db.execute(
        """SELECT d.nome AS disciplina,
                  (SELECT AVG(valor) FROM notas n
                    WHERE n.estudante_id = :e AND n.disciplina_id = d.id) AS media,
                  (SELECT 100.0 * SUM(presencas) / SUM(aulas_dadas) FROM frequencias f
                    WHERE f.estudante_id = :e AND f.disciplina_id = d.id) AS freq
             FROM disciplinas d
            WHERE d.id IN (SELECT disciplina_id FROM notas WHERE estudante_id = :e)
            ORDER BY d.nome""",
        {"e": estudante_id},
    ).fetchall()
    lancamentos = consultar_lancamentos(db, estudante_id=estudante_id)
    return render_template("estudante.html", e=est, por_disc=por_disc, lancamentos=lancamentos)


@app.route("/estudantes/<int:estudante_id>/excluir", methods=["POST"])
def excluir_estudante(estudante_id):
    db = get_db()
    db.execute("DELETE FROM estudantes WHERE id = ?", (estudante_id,))
    db.commit()
    flash("Estudante removido junto com seus lançamentos.", "ok")
    return redirect(url_for("estudantes"))


# ---------------------------------------------------------------- professores e disciplinas
@app.route("/disciplinas", methods=["GET", "POST"])
def disciplinas():
    db = get_db()
    if request.method == "POST":
        tipo = request.form.get("tipo")
        if tipo == "professor":
            nome = request.form.get("nome", "").strip()
            if nome:
                db.execute(
                    "INSERT INTO professores (nome, email) VALUES (?, ?)",
                    (nome, request.form.get("email", "").strip() or None),
                )
                db.commit()
                flash(f"Professor(a) {nome} cadastrado(a).", "ok")
            else:
                flash("Informe o nome do professor.", "erro")
        elif tipo == "disciplina":
            nome = request.form.get("nome", "").strip()
            prof = request.form.get("professor_id") or None
            if not nome:
                flash("Informe o nome da disciplina.", "erro")
            else:
                try:
                    db.execute(
                        "INSERT INTO disciplinas (nome, professor_id) VALUES (?, ?)", (nome, prof)
                    )
                    db.commit()
                    flash(f"Disciplina {nome} cadastrada.", "ok")
                except sqlite3.IntegrityError:
                    flash("Essa disciplina já existe.", "erro")
        return redirect(url_for("disciplinas"))
    lista = db.execute(
        """SELECT d.id, d.nome, p.nome AS professor
             FROM disciplinas d LEFT JOIN professores p ON p.id = d.professor_id
            ORDER BY d.nome"""
    ).fetchall()
    profs = db.execute("SELECT * FROM professores ORDER BY nome").fetchall()
    return render_template("disciplinas.html", lista=lista, professores=profs)


# ---------------------------------------------------------------- lançar notas e frequência
@app.route("/lancar", methods=["GET", "POST"])
def lancar():
    db = get_db()
    estudantes_ = db.execute("SELECT id, nome, turma FROM estudantes ORDER BY nome").fetchall()
    disciplinas_ = db.execute("SELECT id, nome FROM disciplinas ORDER BY nome").fetchall()

    if request.method == "POST":
        try:
            est = int(request.form["estudante_id"])
            disc = int(request.form["disciplina_id"])
            bim = int(request.form["bimestre"])
            nota = para_float(request.form["nota"])
            aulas = int(request.form["aulas_dadas"])
            pres = int(request.form["presencas"])
        except (KeyError, ValueError):
            flash("Confira os campos: há algum valor vazio ou inválido.", "erro")
            return redirect(url_for("lancar"))

        if not 0 <= nota <= 10:
            flash("A nota precisa estar entre 0 e 10.", "erro")
        elif aulas <= 0 or not 0 <= pres <= aulas:
            flash("As presenças não podem passar do total de aulas dadas.", "erro")
        elif bim not in (1, 2, 3, 4):
            flash("Escolha um bimestre de 1 a 4.", "erro")
        else:
            db.execute(
                """INSERT INTO notas (estudante_id, disciplina_id, bimestre, valor)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT (estudante_id, disciplina_id, bimestre)
                   DO UPDATE SET valor = excluded.valor""",
                (est, disc, bim, nota),
            )
            db.execute(
                """INSERT INTO frequencias (estudante_id, disciplina_id, bimestre, aulas_dadas, presencas)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT (estudante_id, disciplina_id, bimestre)
                   DO UPDATE SET aulas_dadas = excluded.aulas_dadas, presencas = excluded.presencas""",
                (est, disc, bim, aulas, pres),
            )
            db.commit()
            flash("Lançamento salvo! Você pode vê-lo em Consultar.", "ok")
            return redirect(url_for("lancar"))
    return render_template("lancar.html", estudantes=estudantes_, disciplinas=disciplinas_)


# ---------------------------------------------------------------- consultar
def consultar_lancamentos(db, estudante_id=None, turma=None, disciplina_id=None, bimestre=None, busca=None):
    sql = """
        SELECT e.id AS est_id, e.nome, e.turma, d.id AS disc_id, d.nome AS disciplina,
               n.bimestre, n.valor AS nota, f.aulas_dadas, f.presencas,
               100.0 * f.presencas / f.aulas_dadas AS freq
          FROM notas n
          JOIN estudantes e ON e.id = n.estudante_id
          JOIN disciplinas d ON d.id = n.disciplina_id
          LEFT JOIN frequencias f ON f.estudante_id = n.estudante_id
                                 AND f.disciplina_id = n.disciplina_id
                                 AND f.bimestre = n.bimestre
         WHERE 1 = 1"""
    args = []
    if estudante_id:
        sql += " AND e.id = ?"
        args.append(estudante_id)
    if turma:
        sql += " AND e.turma = ?"
        args.append(turma)
    if disciplina_id:
        sql += " AND d.id = ?"
        args.append(disciplina_id)
    if bimestre:
        sql += " AND n.bimestre = ?"
        args.append(bimestre)
    if busca:
        sql += " AND e.nome LIKE ?"
        args.append(f"%{busca}%")
    sql += " ORDER BY e.nome, d.nome, n.bimestre"
    return db.execute(sql, args).fetchall()


@app.route("/consultar")
def consultar():
    db = get_db()
    filtros = {
        "busca": request.args.get("busca", "").strip(),
        "turma": request.args.get("turma", ""),
        "disciplina": request.args.get("disciplina", type=int),
        "bimestre": request.args.get("bimestre", type=int),
    }
    linhas = consultar_lancamentos(
        db, turma=filtros["turma"], disciplina_id=filtros["disciplina"],
        bimestre=filtros["bimestre"], busca=filtros["busca"],
    )
    turmas = [r[0] for r in db.execute("SELECT DISTINCT turma FROM estudantes ORDER BY turma")]
    disc = db.execute("SELECT id, nome FROM disciplinas ORDER BY nome").fetchall()
    return render_template("consultar.html", linhas=linhas, f=filtros, turmas=turmas, disciplinas=disc)


@app.route("/lancamentos/excluir", methods=["POST"])
def excluir_lancamento():
    db = get_db()
    chave = (
        request.form.get("estudante_id", type=int),
        request.form.get("disciplina_id", type=int),
        request.form.get("bimestre", type=int),
    )
    db.execute("DELETE FROM notas WHERE estudante_id=? AND disciplina_id=? AND bimestre=?", chave)
    db.execute("DELETE FROM frequencias WHERE estudante_id=? AND disciplina_id=? AND bimestre=?", chave)
    db.commit()
    flash("Lançamento removido.", "ok")
    return redirect(request.referrer or url_for("consultar"))


# ---------------------------------------------------------------- dados fictícios
@app.route("/dados-ficticios", methods=["POST"])
def dados_ficticios():
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM estudantes").fetchone()[0]:
        flash("Já existem estudantes cadastrados; os dados fictícios não foram adicionados.", "erro")
        return redirect(url_for("painel"))

    rnd = random.Random(42)
    profs = [("Profa. Marina Duarte", "marina@escola.exemplo"), ("Prof. Rogério Campos", "rogerio@escola.exemplo")]
    for nome, email in profs:
        db.execute("INSERT INTO professores (nome, email) VALUES (?, ?)", (nome, email))
    disc = [("Matemática", 1), ("Português", 2), ("Ciências", 1), ("História", 2)]
    for nome, p in disc:
        db.execute("INSERT INTO disciplinas (nome, professor_id) VALUES (?, ?)", (nome, p))

    # (nome, nível médio de nota, assiduidade média)
    alunos = [
        ("Ana Beatriz Lima", 8.6, 0.97), ("Bruno Henrique Souza", 5.1, 0.82),
        ("Camila Rocha", 7.4, 0.93), ("Daniel Ferreira", 4.3, 0.64),
        ("Eduarda Martins", 9.1, 0.99), ("Felipe Andrade", 6.6, 0.71),
        ("Gabriela Nunes", 7.9, 0.90), ("Henrique Barros", 3.8, 0.88),
        ("Isabela Teixeira", 6.9, 0.95), ("João Pedro Alves", 5.6, 0.68),
    ]
    for i, (nome, nivel, assid) in enumerate(alunos, start=1):
        cur = db.execute(
            "INSERT INTO estudantes (nome, matricula, turma) VALUES (?, ?, ?)",
            (nome, f"2026{i:03d}", "2º DS - A"),
        )
        eid = cur.lastrowid
        for did in range(1, len(disc) + 1):
            for bim in (1, 2):
                nota = max(0, min(10, round(rnd.gauss(nivel, 0.9), 1)))
                aulas = 40
                pres = max(0, min(aulas, round(aulas * rnd.gauss(assid, 0.04))))
                db.execute("INSERT INTO notas (estudante_id, disciplina_id, bimestre, valor) VALUES (?,?,?,?)",
                           (eid, did, bim, nota))
                db.execute("INSERT INTO frequencias (estudante_id, disciplina_id, bimestre, aulas_dadas, presencas) VALUES (?,?,?,?,?)",
                           (eid, did, bim, aulas, pres))
    db.commit()
    flash("Dados fictícios carregados: 10 estudantes, 4 disciplinas e 2 bimestres.", "ok")
    return redirect(url_for("painel"))


init_db()

if __name__ == "__main__":
    app.run(debug=True)
