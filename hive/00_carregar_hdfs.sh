#!/bin/bash
# =====================================================================
# PASSO 0 - Levar o CSV do coletor para dentro do HDFS (o "armazém")
# Rodar (no PowerShell, dentro da pasta pi-vb):
#   docker exec -it hive-server bash /scripts/00_carregar_hdfs.sh
# =====================================================================
HDFS=$(command -v hdfs || echo /opt/hadoop-2.7.4/bin/hdfs)

echo ">> Criando a pasta /pi-vb/bronze/posts no HDFS..."
$HDFS dfs -mkdir -p /pi-vb/bronze/posts

echo ">> Copiando o CSV do seu computador (/dados) para o HDFS..."
$HDFS dfs -put -f /dados/posts_bluesky.csv /pi-vb/bronze/posts/

echo ">> Conferindo o que está no HDFS:"
$HDFS dfs -ls -h /pi-vb/bronze/posts
echo ">> Primeiras 3 linhas do arquivo dentro do HDFS:"
$HDFS dfs -cat /pi-vb/bronze/posts/posts_bluesky.csv | head -3
