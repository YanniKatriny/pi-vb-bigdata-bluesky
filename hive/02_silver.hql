-- =====================================================================
-- CAMADA SILVER: dados LIMPOS + registro do que foi rejeitado e por quê.
-- "Rejeitar não é perder": a Bronze continua intacta.
-- Rodar: docker exec -it hive-server hive -S -f /scripts/02_silver.hql
-- =====================================================================
USE pi_vb;
-- Libera o CROSS JOIN usado na tabela de qualidade (juntar cada contagem com o total).
-- O Hive bloqueia por segurança; aqui é seguro porque o "total" tem uma linha só.
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

-- 1) Classifica cada linha da Bronze: aceita (motivo NULL) ou rejeitada (com motivo)
DROP VIEW IF EXISTS bronze_classificada;
CREATE VIEW bronze_classificada AS
SELECT x.*,
  CASE
    WHEN x.motivo_regra IS NOT NULL THEN x.motivo_regra
    WHEN x.ordem > 1               THEN 'duplicado'          -- mesmo post gravado de novo
    ELSE NULL                                                -- NULL = aceito
  END AS motivo
FROM (
  SELECT b.*,
    -- numera as cópias de um mesmo post: a 1ª fica, as outras são duplicadas
    ROW_NUMBER() OVER (PARTITION BY b.post_id ORDER BY b.data_coleta) AS ordem,
    CASE
      WHEN b.texto IS NULL OR trim(b.texto) = ''                         THEN 'texto_vazio'      -- completude
      WHEN b.data_post IS NULL
        OR b.data_post NOT RLIKE '^20[0-9]{2}-[0-9]{2}-[0-9]{2}T'        THEN 'data_invalida'    -- validade
      WHEN substr(b.data_post, 1, 10) < '2026-11-01'
        OR substr(b.data_post, 1, 10) > date_add(substr(b.data_coleta, 1, 10), 1)
                                                                         THEN 'data_fora_do_intervalo' -- plausibilidade
      WHEN b.termos IS NULL OR b.termos = ''                             THEN 'sem_termo'
      ELSE NULL
    END AS motivo_regra
  FROM bronze_posts b
) x;

-- 2) Tabela SILVER: só os aceitos, já com colunas prontas para análise
DROP TABLE IF EXISTS silver_posts;
CREATE TABLE silver_posts STORED AS ORC AS
SELECT
  s.post_id,
  s.autor_hash,
  s.termos,
  s.texto,
  s.texto_min,
  s.data_hora_brasilia,
  to_date(s.data_hora_brasilia)                 AS dia,
  hour(s.data_hora_brasilia)                    AS hora,
  CAST(date_format(s.data_hora_brasilia, 'u') AS INT) AS dia_semana_num,   -- 1 = segunda ... 7 = domingo
  CASE date_format(s.data_hora_brasilia, 'u')
    WHEN '1' THEN 'segunda' WHEN '2' THEN 'terca'  WHEN '3' THEN 'quarta'
    WHEN '4' THEN 'quinta'  WHEN '5' THEN 'sexta'  WHEN '6' THEN 'sabado'
    ELSE 'domingo'
  END                                           AS dia_semana_nome
FROM (
  SELECT
    post_id, autor_hash, termos, texto,
    lower(texto) AS texto_min,     -- texto em minúsculas, para facilitar buscas
    -- converte o horário de UTC para o horário de Brasília (UTC-3).
    -- Usamos o deslocamento fixo 'GMT-03:00' e NÃO 'America/Sao_Paulo' porque o Java
    -- desta versão do Hive (2017) ainda aplica o horário de verão, extinto no Brasil em 2019,
    -- o que adiantava todas as horas em 1h (problema encontrado ao conferir os resultados).
    from_utc_timestamp(regexp_replace(substr(data_post, 1, 19), 'T', ' '), 'GMT-03:00') AS data_hora_brasilia
  FROM bronze_classificada
  WHERE motivo IS NULL
) s;

-- 3) Tabela de QUALIDADE: lidos x aceitos x rejeitados por motivo
DROP TABLE IF EXISTS silver_qualidade;
CREATE TABLE silver_qualidade AS
SELECT
  c.situacao,
  c.quantidade,
  ROUND(100.0 * c.quantidade / t.total, 2) AS percentual
FROM (
  SELECT COALESCE(motivo, 'aceito') AS situacao, COUNT(*) AS quantidade
  FROM bronze_classificada
  GROUP BY COALESCE(motivo, 'aceito')
) c
CROSS JOIN (SELECT COUNT(*) AS total FROM bronze_posts) t;

-- Conferências
SELECT * FROM silver_qualidade ORDER BY quantidade DESC;
SELECT COUNT(*) AS posts_silver, COUNT(DISTINCT autor_hash) AS autores_unicos FROM silver_posts;
SELECT dia, hora, dia_semana_nome, termos FROM silver_posts LIMIT 5;
