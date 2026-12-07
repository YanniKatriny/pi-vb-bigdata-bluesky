-- =====================================================================
-- 🥉 CAMADA BRONZE: os dados CRUS, exatamente como o coletor salvou.
-- Não corrige nem descarta nada. É a "foto original" dos dados.
-- Rodar: docker exec -it hive-server hive -f /scripts/01_bronze.hql
-- =====================================================================

-- Um "banco" (database) só para o projeto, como no MySQL
CREATE DATABASE IF NOT EXISTS pi_vb;
USE pi_vb;

-- Tabela EXTERNA: o Hive só "aponta" para o arquivo que já está no HDFS.
-- Se a tabela for apagada, o arquivo continua lá (o dado bruto nunca se perde).
DROP TABLE IF EXISTS bronze_posts;
CREATE EXTERNAL TABLE bronze_posts (
  post_id      STRING,   -- código anônimo do post
  data_post    STRING,   -- quando foi publicado (UTC, formato ISO 8601)
  data_coleta  STRING,   -- quando o coletor salvou
  autor_hash   STRING,   -- código anônimo do autor (LGPD)
  idioma       STRING,
  termos       STRING,   -- palavras-chave encontradas, separadas por |
  texto        STRING    -- o texto do post
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'   -- leitor de CSV que entende aspas
WITH SERDEPROPERTIES ("separatorChar" = ",", "quoteChar" = "\"")
STORED AS TEXTFILE
LOCATION '/pi-vb/bronze/posts'                                  -- pasta no HDFS
TBLPROPERTIES ("skip.header.line.count" = "1");                 -- pula a linha de cabeçalho

-- Conferências
SELECT COUNT(*) AS total_linhas_bronze FROM bronze_posts;
SELECT post_id, data_post, termos, substr(texto, 1, 60) AS inicio_do_texto
FROM bronze_posts
LIMIT 5;
