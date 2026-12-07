"""
DASHBOARD - PI V-B | Terapeutas On
O que o público fala sobre terapia e saúde mental no Bluesky (23/11 a 03/12/2026)

Lê os resultados das consultas Gold do Hive, exportados para dados/gold/
(pelo script hive/05_exportar.hql) e desenha os gráficos.

Rodar (no PowerShell, dentro da pasta pi-vb):
    .venv\\Scripts\\python -m streamlit run dashboard\\app.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ----------------------------------------------------------------------
# 1) ONDE ESTÃO OS DADOS
# Cada consulta Gold virou uma pasta em dados/gold/, com arquivos sem
# cabeçalho, separados por ";" (formato que o Hive exporta).
# ----------------------------------------------------------------------
PASTA_GOLD = Path(__file__).resolve().parent.parent / "dados" / "gold"

# ======================================================================
# Cores e textos do dashboard
# ======================================================================
COR = "#0F8B8D"            # Turquesa elegante: cor principal das barras e linhas
COR_DESTAQUE = "#D4B173"   # Dourado acetinado: barra com o MAIOR valor (a resposta principal)
COR_TEXTO = "#F6E7D5"      # Champagne: textos dos gráficos
COR_TITULO = "#FBF7F1"     # Marfim: títulos (mais claro, para dar hierarquia)
COR_GRADE = "#542C43"      # Ameixa profunda: linhas de grade dos gráficos

TITULO = "🧠 O que o público fala sobre terapia e saúde mental"
SUBTITULO = ("Projeto Integrador V-B (PUC Goiás) · Organização parceira: Terapeutas ON · "
             "Fonte: posts públicos em português no Bluesky · "
             "Pipeline: Python → HDFS → Hive (Bronze/Silver/Gold) → Streamlit")

# Texto que aparece embaixo de cada gráfico (o que ele mostra / para que serve)
LEGENDA_1 = "Um post pode mencionar mais de um assunto. Uso: pautas de conteúdo."
LEGENDA_2 = "O primeiro e o último dia (23/11 e 03/12) tiveram coleta incompleta."
LEGENDA_3 = "Uso: melhor horário para publicar conteúdo."
LEGENDA_4 = "Média, porque o período teve 2 segundas a quintas e só 1 sexta, sábado e domingo."
LEGENDA_5 = ("Busca por palavras-chave: mede MENÇÃO ao assunto, não a opinião "
             "(ex.: “não está caro” também conta). Uso: o que a comunicação precisa responder.")
# ======================================================================


def ler_gold(nome_pasta, colunas):
    """Lê todos os arquivos de uma pasta exportada pelo Hive e dá nome às colunas."""
    pasta = PASTA_GOLD / nome_pasta
    arquivos = [a for a in pasta.glob("*") if a.is_file() and not a.name.startswith(".")]
    if not arquivos:
        return pd.DataFrame(columns=colunas)
    partes = [pd.read_csv(a, sep=";", header=None, names=colunas, encoding="utf-8")
              for a in arquivos if a.stat().st_size > 0]
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=colunas)


def cores_destaque(serie):
    """Pinta de laranja a(s) barra(s) com o maior valor e o resto de azul."""
    maximo = serie.max()
    return [COR_DESTAQUE if v == maximo else COR for v in serie]


# Nomes bonitos (o Hive guardou sem acento para evitar erro de codificação)
NOMES_TERMOS = {
    "psicologo": "Psicólogo(a)", "ansiedade": "Ansiedade", "depressao": "Depressão",
    "terapia": "Terapia", "psiquiatra": "Psiquiatra", "saude_mental": "Saúde mental",
    "terapeuta": "Terapeuta", "burnout": "Burnout", "psicanalise": "Psicanálise",
    "autocuidado": "Autocuidado", "psicoterapia": "Psicoterapia",
    "teleconsulta": "Teleconsulta", "atendimento_online": "Atendimento online",
    "doctoralia": "Doctoralia", "terapia_online": "Terapia online",
    "psicologia_viva": "Psicologia Viva", "zenklub": "Zenklub", "vittude": "Vittude",
    "app_terapia": "App de terapia",
}
NOMES_TEMAS = {
    "Preco / custo": "Preço / custo", "Medicacao": "Medicação",
    "Gratuito / SUS": "Gratuito / SUS", "Online / app": "Atendimento online / app",
    "Plano de saude": "Plano de saúde / convênio", "Fila / acesso": "Fila / dificuldade de acesso",
    "Pedido de indicacao": "Pedido de indicação de profissional",
}
NOMES_DIAS = {"segunda": "Segunda", "terca": "Terça", "quarta": "Quarta", "quinta": "Quinta",
              "sexta": "Sexta", "sabado": "Sábado", "domingo": "Domingo"}

# ----------------------------------------------------------------------
# 2) CARREGAR AS TABELAS GOLD
# ----------------------------------------------------------------------
resumo = ler_gold("resumo", ["posts_aceitos", "autores_unicos", "primeiro_dia", "ultimo_dia"])
qualidade = ler_gold("qualidade", ["situacao", "quantidade", "percentual"])
termos = ler_gold("termos", ["termo", "posts"])
por_dia = ler_gold("por_dia", ["dia", "posts"])
por_hora = ler_gold("por_hora", ["hora", "posts"])
dia_semana = ler_gold("por_dia_semana", ["num", "nome", "posts", "dias_coletados", "media_por_dia"])
temas = ler_gold("temas_acesso", ["tema", "posts"])

# ----------------------------------------------------------------------
# 3) PÁGINA
# ----------------------------------------------------------------------
st.set_page_config(page_title="PI V-B | Terapeutas ON", page_icon="🧠", layout="wide")

# Fontes do manual: Playfair Display (títulos) e Montserrat (textos e números),
# carregadas do Google Fonts com um pequeno trecho de CSS.
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600&family=Playfair+Display:wght@600;700&display=swap');
html, body, [class*="css"], p, span, div, label {{ font-family: 'Montserrat', sans-serif; }}
h1, h2, h3 {{ font-family: 'Playfair Display', serif !important; color: {COR_TITULO} !important; }}
[data-testid="stMetricValue"] {{ font-family: 'Montserrat', sans-serif; color: {COR_DESTAQUE}; }}
hr {{ border-color: {COR_GRADE}; }}
</style>
""", unsafe_allow_html=True)


def estilo(fig, altura):
    """Aplica a identidade da marca em um gráfico: fundo transparente, fonte e grades."""
    fig.update_layout(
        height=altura, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Montserrat, sans-serif", color=COR_TEXTO, size=13),
    )
    eixos = dict(gridcolor=COR_GRADE, zerolinecolor=COR_GRADE, automargin=True,
                 tickfont=dict(color=COR_TEXTO), title_font=dict(color=COR_TEXTO))
    fig.update_xaxes(**eixos)
    fig.update_yaxes(**eixos)
    return fig

st.title(TITULO)
st.caption(SUBTITULO)

if termos.empty:
    st.error("Não encontrei os dados em dados/gold/. Rode antes: "
             "docker exec -it hive-server hive -f /scripts/05_exportar.hql")
    st.stop()

# --- Cartões de resumo -------------------------------------------------
lidos = int(qualidade["quantidade"].sum()) if not qualidade.empty else 0
c1, c2, c3, c4 = st.columns(4)
if not resumo.empty:
    r = resumo.iloc[0]
    c1.metric("Posts coletados", f"{lidos:,}".replace(",", "."))
    c2.metric("Posts válidos (após limpeza)", f"{int(r.posts_aceitos):,}".replace(",", "."))
    c3.metric("Pessoas diferentes", f"{int(r.autores_unicos):,}".replace(",", "."))
    c4.metric("Período da coleta", f"{pd.to_datetime(r.primeiro_dia):%d/%m} a {pd.to_datetime(r.ultimo_dia):%d/%m}")

st.divider()

# --- Consulta 1: assuntos (barras HORIZONTAIS: categorias com nomes longos) ---
st.subheader("1. Assuntos mais mencionados")
t = termos.copy()
t["assunto"] = t["termo"].map(NOMES_TERMOS).fillna(t["termo"])
t = t.sort_values("posts", ascending=True).tail(12)
fig = px.bar(t, x="posts", y="assunto", orientation="h", text="posts")
fig.update_traces(marker_color=cores_destaque(t["posts"]))
estilo(fig, 430).update_layout(xaxis_title="Nº de posts", yaxis_title=None)
st.plotly_chart(fig, width="stretch", theme=None)
st.caption(LEGENDA_1)

st.divider()

# --- Consulta 2: tendência (LINHA: mostra a evolução ao longo do tempo) ---
st.subheader("2. Volume de posts por dia")
p = por_dia.sort_values("dia")
p["dia"] = pd.to_datetime(p["dia"])
fig = px.line(p, x="dia", y="posts", markers=True)
fig.update_traces(line_color=COR, marker=dict(color=COR_DESTAQUE, size=8))
estilo(fig, 320).update_layout(xaxis_title=None, yaxis_title="Nº de posts")
fig.update_xaxes(tickformat="%d/%m")
st.plotly_chart(fig, width="stretch", theme=None)
st.caption(LEGENDA_2)

st.divider()

# --- Consultas 3 e 4: quando (COLUNAS: sequência em ordem, horas e dias) ---
col_c, col_d = st.columns(2)
with col_c:
    st.subheader("3. Horário com mais posts (Brasília)")
    h = por_hora.sort_values("hora")
    h["hora_txt"] = h["hora"].astype(int).astype(str) + "h"
    fig = px.bar(h, x="hora_txt", y="posts")
    fig.update_traces(marker_color=cores_destaque(h["posts"]))
    estilo(fig, 360).update_layout(xaxis_title=None, yaxis_title="Nº de posts")
    st.plotly_chart(fig, width="stretch", theme=None)
    st.caption(LEGENDA_3)

with col_d:
    st.subheader("4. Dia da semana (média de posts por dia)")
    d = dia_semana.sort_values("num")
    d["dia"] = d["nome"].map(NOMES_DIAS).fillna(d["nome"])
    fig = px.bar(d, x="dia", y="media_por_dia", text="media_por_dia")
    fig.update_traces(marker_color=cores_destaque(d["media_por_dia"]), texttemplate="%{text:.0f}")
    estilo(fig, 360).update_layout(xaxis_title=None, yaxis_title="Média de posts por dia")
    st.plotly_chart(fig, width="stretch", theme=None)
    st.caption(LEGENDA_4)

st.divider()

# --- Consulta 5: barreiras (barras HORIZONTAIS: categorias com nomes longos) ---
st.subheader("5. Barreiras e necessidades citadas")
b = temas.copy()
b["tema_nome"] = b["tema"].map(NOMES_TEMAS).fillna(b["tema"])
b = b.sort_values("posts", ascending=True)
fig = px.bar(b, x="posts", y="tema_nome", orientation="h", text="posts")
fig.update_traces(marker_color=cores_destaque(b["posts"]))
estilo(fig, 400).update_layout(xaxis_title="Nº de posts que mencionam", yaxis_title=None)
st.plotly_chart(fig, width="stretch", theme=None)
st.caption(LEGENDA_5)

# --- Qualidade ---------------------------------------------------------
with st.expander("📏 Qualidade dos dados (camada Silver)"):
    q = qualidade.copy()
    q.columns = ["Situação", "Quantidade", "%"]
    st.dataframe(q, hide_index=True, width="stretch")
    st.caption("Regras: texto vazio, data inválida, data fora do intervalo, sem termo e duplicado. "
               "Os registros rejeitados continuam guardados na camada Bronze.")

st.caption("Dados pseudonimizados (LGPD): nenhum nome ou @ foi armazenado. "
           "Estudo exploratório: indica tendências e hipóteses, não é pesquisa de mercado definitiva.")
