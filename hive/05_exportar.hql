-- =====================================================================
-- 📤 EXPORTAR: copia as tabelas Gold (e a de qualidade) do Hive para
-- arquivos CSV na pasta dados/gold do seu computador.
-- O dashboard (Streamlit) lê esses arquivos para desenhar os gráficos.
-- Rodar: docker exec -it hive-server hive -f /scripts/05_exportar.hql
-- =====================================================================
USE pi_vb;

INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/termos'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT * FROM gold_termos;

INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/por_dia'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT * FROM gold_posts_por_dia;

INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/por_hora'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT * FROM gold_posts_por_hora;

INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/por_dia_semana'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT * FROM gold_posts_por_dia_semana;

INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/temas_acesso'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT * FROM gold_temas_acesso;

INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/qualidade'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT * FROM silver_qualidade;

-- Resumo geral (para os "cartões" do topo do dashboard)
INSERT OVERWRITE LOCAL DIRECTORY '/dados/gold/resumo'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ';'
SELECT COUNT(*) AS posts_aceitos, COUNT(DISTINCT autor_hash) AS autores_unicos,
       MIN(dia) AS primeiro_dia, MAX(dia) AS ultimo_dia
FROM silver_posts;
