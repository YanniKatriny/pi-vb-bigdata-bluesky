# 🧠 O que o público fala sobre terapia e saúde mental

**Projeto Integrador V-B** · Tecnologia em Big Data e Inteligência Artificial · PUC Goiás · 2026


**Autora:** Yanni Katriny dos Reis Cogo


**Organização parceira:** Terapeutas ON (plataforma para profissionais do cuidado)

---

## 🎯 O problema

A Terapeutas ON queria saber **o que faz as pessoas buscarem (ou não) terapia** e o que aparece nas conversas sobre o tema, para decidir **como investir em marketing e na plataforma**.

Para responder, este projeto coletou **posts públicos de uma rede social (Bluesky)** e montou um **pipeline de Big Data** para guardar, limpar e analisar esses dados.

## 🛠️ O caminho dos dados (pipeline)

```
Bluesky ──(Python)──▶ CSV ──▶ HDFS ──▶ Hive: Bronze ▶ Silver ▶ Gold ──▶ Dashboard (Streamlit)
```

| Etapa | O que acontece | Onde está |
|---|---|---|
| **Coleta** | Um script em Python "escuta" os posts públicos do Bluesky (via Jetstream) e guarda os que estão em português e falam de terapia ou saúde mental | `coleta/` |
| **Armazenamento** | O arquivo coletado é guardado no **HDFS** (Hadoop) | `hive/00_carregar_hdfs.sh` |
| **Bronze** | Tabela no Hive com os dados **crus**, do jeito que chegaram | `hive/01_bronze.hql` |
| **Silver** | Dados **limpos**: tira repetidos, confere datas e texto, converte o horário para Brasília e registra o que foi rejeitado e por quê | `hive/02_silver.hql` |
| **Gold** | As **5 consultas** que respondem às perguntas de negócio | `hive/03_gold.hql` |
| **Exportação** | Leva os resultados do Hive para arquivos que o dashboard consegue ler | `hive/05_exportar.hql` |
| **Dashboard** | Página com os gráficos, nas cores da marca | `dashboard/app.py` |

## ❓ As 5 consultas (Gold)

1. Quais **assuntos** o público mais menciona?
2. Como o volume de posts variou **dia a dia**?
3. Em que **horário** as pessoas mais postam sobre o tema?
4. Em que **dia da semana**? (média por dia, para comparar de forma justa)
5. Que **barreiras e necessidades** aparecem (preço, SUS, plano de saúde, atendimento online...)?

## 🧰 Tecnologias

Python · Bluesky Jetstream · Docker / Docker Compose · Apache Hadoop (HDFS) 2.7.4 · Apache Hive 2.3.2 (HiveQL) · Streamlit · Plotly · Pandas

## 📁 Pastas do projeto

```
pi-vb/
├── docker-compose.yml     → "receita" que liga o Hadoop e o Hive no Docker
├── hadoop-hive.env        → configurações do Hadoop e do Hive
├── requirements.txt       → bibliotecas Python usadas
├── coleta/                → script de coleta do Bluesky
├── hive/                  → scripts HiveQL (Bronze, Silver, Gold, exportação)
├── dashboard/             → dashboard em Streamlit
├── .streamlit/            → tema visual do dashboard (cores da marca)
├── docs/                  → prints que comprovam cada etapa
└── dados/                 → dados coletados (⚠️ NÃO vão para o GitHub)
```

## ▶️ Como rodar (passo a passo)

**Precisa ter instalado:** Docker Desktop e Python 3. Todos os comandos são rodados no terminal, **dentro da pasta do projeto**.

**1. Coletar os dados** (deixar rodando por alguns dias; salva em `dados/posts_bluesky.csv`)
```
python coleta/coletor_bluesky.py
```

**2. Ligar o Hadoop e o Hive** (esperar ~1 minuto depois)
```
docker compose up -d
```

**3. Guardar o CSV no HDFS e criar as tabelas** (um comando de cada vez)
```
docker exec -it hive-server bash /scripts/00_carregar_hdfs.sh
docker exec -it hive-server hive -S -f /scripts/01_bronze.hql
docker exec -it hive-server hive -S -f /scripts/02_silver.hql
docker exec -it hive-server hive -S -f /scripts/03_gold.hql
```

**4. Ver os resultados e exportar para o dashboard**
```
docker exec -it hive-server hive -S -f /scripts/04_ver_resultados.hql
docker exec -it hive-server hive -S -f /scripts/05_exportar.hql
```

**5. Abrir o dashboard** (abre sozinho no navegador em `localhost:8501`)
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run dashboard\app.py
```

## 📊 Principais resultados (23/11 a 03/12/2026)

- **5.246** posts coletados → **4.863** válidos depois da limpeza (383 eram repetidos), de **2.763** pessoas diferentes.
- Assuntos mais citados: **psicólogo, ansiedade, depressão e terapia**.
- Barreira mais citada: **preço/custo**, seguida de medicação e SUS/gratuito. Atendimento online quase não aparece.
- Mais posts das **10h às 12h** e das **18h às 21h**, principalmente às **terças e quartas**.

## 🔒 Dados e privacidade (LGPD)

- **Os dados não estão neste repositório** (regra do projeto e cuidado com privacidade).
- Nenhum nome ou @ foi guardado: o autor e o post viram um **código embaralhado** (hash SHA-256).
- Só foram usados **posts públicos**.

## ⚠️ Limitações

- A busca é por **palavras-chave**: ela mede se o assunto **aparece**, não a **opinião** (ex.: "não está caro" também conta como preço).
- Uma **validação manual de 50 posts** mostrou que cerca de **2 em cada 3** são de fato sobre o tema. Os resultados devem ser lidos como **tendência**.
- O Bluesky tem um público diferente do Instagram, onde estão os clientes da empresa.
- Coleta curta (cerca de 10 dias).
