-- =====================================================================
-- VER RESULTADOS: só MOSTRA as tabelas já criadas.
-- Rodar (o -S = "silencioso", esconde os avisos do Hadoop):
--   docker exec -it hive-server hive -S -f /scripts/04_ver_resultados.hql
-- =====================================================================
USE pi_vb;

SELECT '===== TABELAS DO PROJETO =====';
SHOW TABLES;

SELECT '===== QUALIDADE (Silver) =====';
SELECT * FROM silver_qualidade ORDER BY quantidade DESC;

SELECT '===== CONSULTA 1: assuntos mais mencionados =====';
SELECT * FROM gold_termos ORDER BY posts DESC;

SELECT '===== CONSULTA 2: posts por dia =====';
SELECT * FROM gold_posts_por_dia ORDER BY dia;

SELECT '===== CONSULTA 3: posts por hora (Brasilia) =====';
SELECT * FROM gold_posts_por_hora ORDER BY hora;

SELECT '===== CONSULTA 4: dia da semana (num, nome, posts, dias, media) =====';
SELECT * FROM gold_posts_por_dia_semana ORDER BY dia_semana_num;

SELECT '===== CONSULTA 5: barreiras e necessidades =====';
SELECT * FROM gold_temas_acesso ORDER BY posts DESC;
