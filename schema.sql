-- Estrutura do banco de dados (SQLite)
CREATE TABLE IF NOT EXISTS estudantes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nome      TEXT NOT NULL,
    matricula TEXT NOT NULL UNIQUE,
    turma     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS professores (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT NOT NULL,
    email TEXT
);

CREATE TABLE IF NOT EXISTS disciplinas (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    nome         TEXT NOT NULL UNIQUE,
    professor_id INTEGER,
    FOREIGN KEY (professor_id) REFERENCES professores(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS notas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudante_id  INTEGER NOT NULL,
    disciplina_id INTEGER NOT NULL,
    bimestre      INTEGER NOT NULL CHECK (bimestre BETWEEN 1 AND 4),
    valor         REAL    NOT NULL CHECK (valor BETWEEN 0 AND 10),
    UNIQUE (estudante_id, disciplina_id, bimestre),
    FOREIGN KEY (estudante_id)  REFERENCES estudantes(id)  ON DELETE CASCADE,
    FOREIGN KEY (disciplina_id) REFERENCES disciplinas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS frequencias (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudante_id  INTEGER NOT NULL,
    disciplina_id INTEGER NOT NULL,
    bimestre      INTEGER NOT NULL CHECK (bimestre BETWEEN 1 AND 4),
    aulas_dadas   INTEGER NOT NULL CHECK (aulas_dadas > 0),
    presencas     INTEGER NOT NULL CHECK (presencas >= 0),
    UNIQUE (estudante_id, disciplina_id, bimestre),
    FOREIGN KEY (estudante_id)  REFERENCES estudantes(id)  ON DELETE CASCADE,
    FOREIGN KEY (disciplina_id) REFERENCES disciplinas(id) ON DELETE CASCADE
);
