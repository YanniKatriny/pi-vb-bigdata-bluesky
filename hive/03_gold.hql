-- =====================================================================
-- CAMADA GOLD: as RESPOSTAS. Cada consulta responde uma pergunta de
-- negócio da Terapeutas On e vira um gráfico do dashboard.
-- Lê da tabela LIMPA (silver_posts) e grava o resultado em tabelas gold_*.
-- Rodar: docker exec -it hive-server hive -S -f /scripts/03_gold.hql
-- =====================================================================
USE pi_vb;

-- ---------------------------------------------------------------------
-- CONSULTA 1 — Quais assuntos o público mais menciona?
-- Uso no negócio: pautas de conteúdo (sobre o que falar no marketing).
-- Detalhe: um post pode ter vários termos ("ansiedade|terapia"), então
-- o explode() "abre" a lista e cria uma linha para cada termo.
-- ---------------------------------------------------------------------

DROP TABLE IF EXISTS gold_termos;
CREATE TABLE gold_termos AS
SELECT t.termo, COUNT(*) AS posts
FROM silver_posts
LATERAL VIEW explode(split(termos, '\\|')) t AS termo
GROUP BY t.termo;

SELECT * FROM gold_termos ORDER BY posts DESC;

-- ---------------------------------------------------------------------
-- CONSULTA 2 — Como o volume de posts variou dia a dia?
-- Uso no negócio: ver picos e tendência no período.
-- ---------------------------------------------------------------------

DROP TABLE IF EXISTS gold_posts_por_dia;
CREATE TABLE gold_posts_por_dia AS
SELECT dia, COUNT(*) AS posts
FROM silver_posts
GROUP BY dia;

SELECT * FROM gold_posts_por_dia ORDER BY dia;

-- ---------------------------------------------------------------------
-- CONSULTA 3 — Em que HORA do dia as pessoas mais postam sobre o tema?
-- Uso no negócio: melhor horário para publicar.
-- ---------------------------------------------------------------------

DROP TABLE IF EXISTS gold_posts_por_hora;
CREATE TABLE gold_posts_por_hora AS
SELECT hora, COUNT(*) AS posts
FROM silver_posts
GROUP BY hora;

SELECT * FROM gold_posts_por_hora ORDER BY posts DESC;

-- ---------------------------------------------------------------------
-- CONSULTA 4 — Em que DIA DA SEMANA mais se fala do tema?
-- Uso no negócio: melhor dia para campanhas.
-- Atenção: a coleta pegou 2 segundas, 2 terças... mas só 1 sexta, 1 sábado
-- e 1 domingo. Por isso calculamos também a MÉDIA por dia (posts ÷ nº de dias),
-- que é a comparação justa.
-- ---------------------------------------------------------------------

DROP TABLE IF EXISTS gold_posts_por_dia_semana;
CREATE TABLE gold_posts_por_dia_semana AS
SELECT dia_semana_num, dia_semana_nome,
COUNT(*) AS posts,
COUNT(DISTINCT dia) AS dias_coletados,
ROUND(COUNT(*) / COUNT(DISTINCT dia), 1) AS media_por_dia
FROM silver_posts
GROUP BY dia_semana_num, dia_semana_nome;

SELECT * FROM gold_posts_por_dia_semana ORDER BY dia_semana_num;

-- ---------------------------------------------------------------------
-- CONSULTA 5 — Que BARREIRAS e NECESSIDADES aparecem nas conversas?
-- Uso no negócio: o que a comunicação/plataforma precisa responder
-- (preço, gratuidade/SUS, plano de saúde, atendimento online, fila,
-- pedido de indicação de profissional, medicação).
-- Como funciona: para cada post, testa vários padrões de texto (RLIKE =
-- "contém algo parecido com"); um post pode cair em mais de um tema.
-- Não há interpretação do contexto, apenas indica a presença do 
-- assunto nas conversas.
-- Obs.: o ponto (.) no padrão substitui letras acentuadas (ç, ã, ú...)
-- ---------------------------------------------------------------------

DROP TABLE IF EXISTS gold_temas_acesso;
CREATE TABLE gold_temas_acesso AS
SELECT * FROM (

SELECT 'Preco / custo' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE 'pre.o|\\bcaro\\b|dinheiro|\\bpagar\\b|grana|\\bvalor\\b|r\\$'
UNION ALL

SELECT 'Gratuito / SUS' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE '\\bsus\\b|\\bcaps\\b|\\bubs\\b|gratuit|gr.tis|de gra.a|cl.nica.escola'
UNION ALL 

SELECT 'Plano de saude' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE 'plano de sa.de|conv.nio|unimed|hapvida'
UNION ALL

SELECT 'Online / app' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE 'online|on-line|videochamada|chamada de v.deo|\\bapp\\b|aplicativo'
UNION ALL

SELECT 'Fila / acesso' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE '\\bfila\\b|lista de espera|n.o consigo (marcar|agendar)|\\bvaga\\b'
UNION ALL

SELECT 'Pedido de indicacao' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE 'indica..o de|algu.m indica|algu.m conhece|procurando (um|uma) (psic|terap)'
UNION ALL

SELECT 'Medicacao' AS tema, COUNT(*) AS posts
FROM silver_posts
WHERE texto_min RLIKE 'rem.dio|medica..o|medicamento|antidepressivo'

) caixas;

SELECT * FROM gold_temas_acesso ORDER BY posts DESC;




