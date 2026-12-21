"""Regressão (21/12/2026, auditoria quíntupla frente E1): o scan
agendado do TruffleHog (histórico completo, run 50790065410) reprovou com
1 achado(s) unverified de placeholder com userinfo em
tests/test_auditoria_13_12_grupoA.py (verified=0, nenhum segredo real). Esta trava barra
a reincidência em todo o repositório: nenhuma URI com userinfo em um
único literal. Fixture que precisa de userinfo monta em pedaços.
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# Padrão montado em pedaços para o próprio teste não conter o literal.
ESQUEMAS = ["https", "http", "postgres", "postgresql", "mysql",
            "mongodb", "redis", "amqp"]
URI_USERINFO_LITERAL = re.compile(
    "(?:" + "|".join(ESQUEMAS) + "):" + "//"
    + r"[^\s\x22\x27{}@/]+(?::[^\s\x22\x27{}@/]+)?@"
)
IGNORAR_DIR = {".git", "node_modules", "dist", "coverage", ".pio",
               "__pycache__"}
IGNORAR_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
               ".woff", ".woff2", ".ttf", ".otf", ".pdf", ".zip", ".gz", ".pyc"}


def test_padrao_pega_literal_antigo_e_ignora_partido():
    antigo = "".join(["postgres:", "//usuario:senha@", "db:5432/app"])
    partido = '"postgres://usuario" ":senha@db:5432/app"'
    assert URI_USERINFO_LITERAL.search(antigo)
    assert not URI_USERINFO_LITERAL.search(partido)


def test_nenhum_arquivo_do_head_com_literal():
    ofensores = []
    for caminho in RAIZ.rglob("*"):
        if any(parte in IGNORAR_DIR for parte in caminho.parts):
            continue
        if not caminho.is_file() or caminho.suffix.lower() in IGNORAR_EXT:
            continue
        if caminho.stat().st_size > 2_000_000:
            continue
        if URI_USERINFO_LITERAL.search(
            caminho.read_text(encoding="utf-8", errors="ignore")
        ):
            ofensores.append(str(caminho.relative_to(RAIZ)))
    assert ofensores == []
