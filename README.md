# Caderneta Escolar

Sistema web para acompanhar o desempenho dos estudantes: cadastro, lançamento de notas e frequência,
consulta com filtros e painel com gráficos e indicadores de acompanhamento pedagógico.

**Tecnologias:** HTML, CSS, JavaScript, Python (Flask) e SQLite.

## Como executar

1. Instale o Python 3.9 ou superior.
2. Abra o terminal dentro desta pasta e (opcional, recomendado) crie um ambiente virtual:
   - Windows: `python -m venv venv` e depois `venv\Scripts\activate`
   - Linux/Mac: `python3 -m venv venv` e depois `source venv/bin/activate`
3. Instale o Flask: `pip install -r requirements.txt`
4. Rode: `python app.py`
5. Abra no navegador: http://127.0.0.1:5000

O banco `escola.db` é criado sozinho na primeira execução.

## Como usar

1. **Disciplinas**: cadastre um professor e depois as disciplinas.
2. **Estudantes**: cadastre os estudantes (use nomes fictícios).
3. **Lançar notas**: escolha estudante, disciplina e bimestre; informe nota, aulas dadas e presenças.
4. **Consultar**: filtre por nome, turma, disciplina e bimestre.
5. **Painel**: veja média geral, frequência média, gráficos e quem precisa de acompanhamento.

Quer ver tudo preenchido rapidamente? No Painel, com o banco vazio, clique em **Carregar dados fictícios**.

## Regra de acompanhamento pedagógico

- Média abaixo de 6,0 **ou** frequência abaixo de 75% → *Atenção*
- Os dois critérios juntos → *Prioridade*
(Ajuste `MEDIA_MINIMA` e `FREQUENCIA_MINIMA` no início do `app.py`.)

## Estrutura do projeto

```
sistema_escolar/
├── app.py              rotas Flask, regras e acesso ao banco
├── schema.sql          tabelas do SQLite (estudantes, professores, disciplinas, notas, frequencias)
├── requirements.txt    dependências
├── templates/          páginas HTML (Jinja2)
└── static/
    ├── css/style.css   estilo
    └── js/graficos.js  gráficos do painel (sem bibliotecas externas)
```

## Modelo do banco

- `estudantes` (PK id) · `professores` (PK id)
- `disciplinas` (PK id, FK professor_id → professores)
- `notas` (PK id, FK estudante_id, FK disciplina_id, bimestre, valor)
- `frequencias` (PK id, FK estudante_id, FK disciplina_id, bimestre, aulas_dadas, presencas)

## Consultas SQL de exemplo

```sql
-- 1) Inserir um estudante
INSERT INTO estudantes (nome, matricula, turma) VALUES ('Maria Souza', '2026011', '2º DS - A');

-- 2) Média de cada estudante
SELECT e.nome, ROUND(AVG(n.valor), 1) AS media
FROM notas n JOIN estudantes e ON e.id = n.estudante_id
GROUP BY e.id ORDER BY media;

-- 3) Estudantes com frequência abaixo de 75%
SELECT e.nome, ROUND(100.0 * SUM(f.presencas) / SUM(f.aulas_dadas), 1) AS frequencia
FROM frequencias f JOIN estudantes e ON e.id = f.estudante_id
GROUP BY e.id HAVING frequencia < 75;
```
