"""
COLETOR DE POSTS DO BLUESKY - Projeto Integrador V-B
-----------------------------------------------------
O que este programa faz:
  1. Se conecta ao Jetstream (o "rádio" do Bluesky que transmite os posts
     novos em tempo real, sem precisar de conta).
  2. Para cada post que chega, verifica se está em português e se fala de
     terapia / psicólogo / plataformas de terapia (lista PALAVRAS_CHAVE).
  3. Se falar, salva uma linha no arquivo posts_bluesky.csv.
  4. Se a internet cair ou o computador reiniciar, quando você ligar de novo
     ele continua de onde parou (arquivo cursor.txt).

Para parar: aperte Ctrl + C na janela preta.

LGPD: não salvamos nome nem @ de ninguém. O autor vira um código
embaralhado (hash), que só serve para contar quantas pessoas diferentes
postaram, sem identificar quem são.
"""

import asyncio
import csv
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone

try:
    import websockets
except ImportError:
    print("Falta instalar a biblioteca 'websockets'.")
    print("Rode no terminal:  python -m pip install websockets")
    input("Aperte Enter para fechar...")
    sys.exit(1)

# ----------------------------------------------------------------------
# CONFIGURAÇÕES (pode editar esta parte)
# ----------------------------------------------------------------------

# Palavras procuradas nos posts (sem acento e em minúsculas).
# \b = "começo de palavra" -> evita pegar "fisioterapia" quando procuramos "terapia".
PALAVRAS_CHAVE = {
    "terapia_online":   r"\bterapia (online|on-line|virtual|a distancia)",
    "terapia":          r"\bterapia\b",
    "terapeuta":        r"\bterapeuta",
    "psicologo":        r"\bpsicolog",          # psicólogo, psicóloga, psicologia
    "psicoterapia":     r"\bpsicoterap",
    "psicanalise":      r"\bpsicanal",
    "saude_mental":     r"\bsaude mental",
    "zenklub":          r"zenklub",
    "doctoralia":       r"doctoralia",
    "vittude":          r"vittude",
    "psicologia_viva":  r"psicologia viva",
    "atendimento_online": r"\b(consulta|atendimento|sessao|sessoes) (online|on-line|virtual)",
    "teleconsulta":     r"\btele(consulta|atendimento|psicologia)",
    "app_terapia":      r"\b(app|aplicativo|plataforma) de (terapia|psicolog)",
    # temas de saúde mental que levam as pessoas a procurar terapia
    "psiquiatra":       r"\bpsiquiatr",
    "ansiedade":        r"\bansiedade",
    "depressao":        r"\bdepressao\b",
    "burnout":          r"\bburn ?out\b",
    "autocuidado":      r"\bautocuidado",
}

# Só posts marcados como português.
IDIOMAS = {"pt"}

# Ao ligar pela primeira vez, tenta buscar posts das últimas X horas
# (o Jetstream guarda um histórico curto; se não tiver tudo, ele começa
# do mais antigo que tiver).
HORAS_PARA_TRAS = 72

PASTA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_CSV = os.path.join(PASTA, "posts_bluesky.csv")
ARQUIVO_CURSOR = os.path.join(PASTA, "cursor_v2.txt")

SERVIDORES = [
    "wss://jetstream2.us-east.bsky.network/subscribe",
    "wss://jetstream1.us-east.bsky.network/subscribe",
    "wss://jetstream1.us-west.bsky.network/subscribe",
    "wss://jetstream2.us-west.bsky.network/subscribe",
]

COLUNAS = [
    "post_id",          # código anônimo do post (serve para tirar repetidos)
    "data_post",        # quando o post foi publicado
    "data_coleta",      # quando o coletor salvou
    "autor_hash",       # código anônimo do autor
    "idioma",
    "termos",           # quais palavras-chave apareceram (separadas por |)
    "texto",            # o texto do post
]

# ----------------------------------------------------------------------
# FUNÇÕES AUXILIARES
# ----------------------------------------------------------------------

REGEX = {nome: re.compile(p) for nome, p in PALAVRAS_CHAVE.items()}


def normalizar(texto):
    """Tira acentos e deixa tudo minúsculo: 'Saúde Mental' -> 'saude mental'."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.lower()


def termos_encontrados(texto):
    t = normalizar(texto)
    return [nome for nome, rx in REGEX.items() if rx.search(t)]


def anonimizar(did):
    return hashlib.sha256(did.encode("utf-8")).hexdigest()[:12]


def ler_cursor():
    if os.path.exists(ARQUIVO_CURSOR):
        try:
            with open(ARQUIVO_CURSOR, encoding="utf-8") as f:
                return int(f.read().strip())
        except ValueError:
            pass
    # primeira vez: volta HORAS_PARA_TRAS no tempo (em microssegundos)
    return int((time.time() - HORAS_PARA_TRAS * 3600) * 1_000_000)


def salvar_cursor(cursor):
    with open(ARQUIVO_CURSOR, "w", encoding="utf-8") as f:
        f.write(str(cursor))


def abrir_csv():
    novo = not os.path.exists(ARQUIVO_CSV)
    # utf-8-sig = o Excel abre com acentos certinhos
    f = open(ARQUIVO_CSV, "a", newline="", encoding="utf-8-sig")
    w = csv.writer(f)
    if novo:
        w.writerow(COLUNAS)
    return f, w


def contar_linhas_existentes():
    if not os.path.exists(ARQUIVO_CSV):
        return 0
    with open(ARQUIVO_CSV, encoding="utf-8-sig") as f:
        return max(sum(1 for _ in f) - 1, 0)


def agora():
    return datetime.now().strftime("%d/%m %H:%M:%S")


# ----------------------------------------------------------------------
# PROGRAMA PRINCIPAL
# ----------------------------------------------------------------------

async def coletar():
    f, writer = abrir_csv()
    salvos = contar_linhas_existentes()
    lidos = 0
    tentativa = 0

    print("=" * 60)
    print(" COLETOR BLUESKY - PI V-B   (Ctrl + C para parar)")
    print(f" Arquivo: {ARQUIVO_CSV}")
    print(f" Posts já salvos antes: {salvos}")
    print("=" * 60)

    while True:
        cursor = ler_cursor()
        servidor = SERVIDORES[tentativa % len(SERVIDORES)]
        url = f"{servidor}?wantedCollections=app.bsky.feed.post&cursor={cursor}"
        try:
            print(f"[{agora()}] Conectando em {servidor.split('/')[2]} ...")
            async with websockets.connect(url, ping_interval=20, ping_timeout=60,
                                          max_size=2**22, max_queue=4096) as ws:
                print(f"[{agora()}] Conectado! Coletando...")
                tentativa = 0
                ultimo_cursor_salvo = time.time()

                async for mensagem in ws:
                    evento = json.loads(mensagem)
                    lidos += 1
                    cursor = evento.get("time_us", cursor)

                    commit = evento.get("commit") or {}
                    if evento.get("kind") == "commit" and commit.get("operation") == "create":
                        post = commit.get("record") or {}
                        idiomas = set(post.get("langs") or [])
                        texto = (post.get("text") or "").strip()

                        if texto and idiomas & IDIOMAS:
                            termos = termos_encontrados(texto)
                            if termos:
                                writer.writerow([
                                    anonimizar(evento.get("did", "") + "/" + str(commit.get("rkey", ""))),
                                    post.get("createdAt", ""),
                                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                    anonimizar(evento.get("did", "")),
                                    ",".join(sorted(idiomas)),
                                    "|".join(termos),
                                    " ".join(texto.split()),   # tira quebras de linha
                                ])
                                f.flush()
                                salvos += 1
                                if salvos % 10 == 0:
                                    print(f"[{agora()}] {salvos} posts salvos "
                                          f"(último: {', '.join(termos)})")

                    # salva o "marcador de página" a cada 10 segundos
                    if time.time() - ultimo_cursor_salvo > 10:
                        salvar_cursor(cursor)
                        ultimo_cursor_salvo = time.time()

                    if lidos % 200_000 == 0:
                        print(f"[{agora()}] ...ainda rodando: {lidos} posts lidos, "
                              f"{salvos} salvos sobre o tema")

                salvar_cursor(cursor)
                # se o servidor encerrar a conexão sem erro, reconecta
                tentativa += 1

        except (KeyboardInterrupt, asyncio.CancelledError):
            salvar_cursor(cursor)
            f.close()
            raise
        except Exception as erro:
            salvar_cursor(cursor)
            tentativa += 1
            espera = min(60, 5 * tentativa)
            detalhe = getattr(erro, "rcvd", None) or getattr(erro, "sent", None) or ""
            print(f"[{agora()}] Conexão caiu ({type(erro).__name__} {detalhe}). "
                  f"Normal - os dados não se perdem. Reconectando em {espera}s...")
            await asyncio.sleep(espera)


def impedir_suspensao():
    """No Windows, avisa o sistema para não 'dormir' enquanto o coletor roda.
    (Fechar a tampa do notebook ainda pode suspender - deixe aberta.)"""
    if sys.platform == "win32":
        try:
            import ctypes
            ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        except Exception:
            pass


if __name__ == "__main__":
    impedir_suspensao()
    try:
        asyncio.run(coletar())
    except KeyboardInterrupt:
        print("\nColetor parado. Os dados estão salvos em posts_bluesky.csv")
