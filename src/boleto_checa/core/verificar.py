"""Despachante: detecta o tipo do código e cruza com o contexto esperado."""

from __future__ import annotations

import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from .boleto import analisar_arrecadacao, analisar_boleto_bancario
from .digitos import somente_digitos
from .modelos import Achado, Resultado, fechar_veredito
from .pix import analisar_pix

MAX_CODIGO = 2000


def _norm(texto: str) -> str:
    sem = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return " ".join(sem.upper().split())


def _cruzar_contexto(resultado: Resultado, contexto: dict) -> Resultado:
    tributo = str(contexto.get("tributo", "")).lower()
    # Segmento da arrecadação x tributo esperado.
    if resultado.tipo == "arrecadacao" and tributo in ("ipva", "iptu"):
        segmento = resultado.dados.get("segmento")
        esperado = {"iptu": {"1", "5"}, "ipva": {"5", "7"}}[tributo]
        if segmento not in esperado:
            resultado.achados.append(
                Achado(
                    "segmento_tributo",
                    "perigo",
                    f"Segmento não combina com {tributo.upper()}",
                    f"Esta guia é do segmento {segmento} ({resultado.dados.get('nome_segmento')}), "
                    f"mas {tributo.upper()} é cobrado pelos segmentos "
                    f"{' ou '.join(sorted(esperado))}.",
                    40,
                )
            )
    if resultado.tipo == "boleto_bancario" and tributo in ("ipva", "iptu"):
        resultado.achados.append(
            Achado(
                "boleto_bancario_tributo",
                "atencao",
                f"{tributo.upper()} em boleto bancário comum",
                "A maioria dos Estados/prefeituras cobra por guia de arrecadação (começa "
                "com 8) ou Pix do órgão. Boleto bancário comum pode ser legítimo em alguns "
                "municípios, mas exige conferir o recebedor com atenção total.",
                20,
            )
        )
    # Valor esperado x valor do código.
    valor_esperado = contexto.get("valor_esperado")
    if valor_esperado not in (None, ""):
        try:
            esperado_dec = Decimal(str(valor_esperado).replace(",", "."))
        except InvalidOperation:
            esperado_dec = None
        if esperado_dec is not None:
            if resultado.tipo == "pix" and resultado.dados.get("valor"):
                atual = Decimal(resultado.dados["valor"])
            elif resultado.dados.get("valor_centavos") is not None:
                atual = Decimal(resultado.dados["valor_centavos"]) / Decimal(100)
            else:
                atual = None
            if atual is not None and abs(atual - esperado_dec) > Decimal("0.01"):
                resultado.achados.append(
                    Achado(
                        "valor_divergente",
                        "perigo",
                        "O valor não bate com o esperado",
                        f"O código cobra R$ {atual:.2f} e o valor oficial que você informou "
                        f"é R$ {esperado_dec:.2f}. Divergência de valor é sinal de golpe "
                        "ou de guia errada.",
                        45,
                    )
                )
            elif atual is not None:
                resultado.achados.append(
                    Achado(
                        "valor_confere",
                        "ok",
                        "O valor bate com o esperado",
                        "O valor do código é igual ao valor oficial informado.",
                        0,
                    )
                )
    # Nome esperado do recebedor (Pix).
    nome_esperado = str(contexto.get("recebedor_esperado", "")).strip()
    if nome_esperado and resultado.tipo == "pix":
        recebedor = _norm(str(resultado.dados.get("recebedor", "")))
        if _norm(nome_esperado) not in recebedor and recebedor not in _norm(nome_esperado):
            resultado.achados.append(
                Achado(
                    "recebedor_divergente",
                    "perigo",
                    "O recebedor não é quem você esperava",
                    f"Você esperava '{nome_esperado}' e quem recebe é "
                    f"'{resultado.dados.get('recebedor')}'. Não pague.",
                    50,
                )
            )
    return fechar_veredito(resultado)


def verificar(
    codigo: str, contexto: dict | None = None, referencia: date | None = None
) -> Resultado:
    contexto = contexto or {}
    texto = (codigo or "").strip()
    if not texto or len(texto) > MAX_CODIGO:
        resultado = Resultado(
            tipo="desconhecido",
            valido_estrutural=False,
            veredito="",
            risco=0,
            resumo="",
            achados=[
                Achado(
                    "vazio",
                    "perigo",
                    "Nenhum código válido foi informado",
                    "Cole a linha digitável (47/48 números) ou o Pix copia e cola "
                    "completo para conferir.",
                    60,
                )
            ],
        )
        return fechar_veredito(resultado)
    digitos = somente_digitos(texto)
    # Pix copia e cola começa com 000201 (payload format) e tem letras.
    if texto.startswith("000201") or "br.gov.bcb.pix" in texto.lower():
        return _cruzar_contexto(analisar_pix(texto, contexto), contexto)
    if len(digitos) == len(texto.replace(" ", "").replace(".", "").replace("-", "")):
        if len(digitos) == 47:
            return _cruzar_contexto(analisar_boleto_bancario(digitos, referencia), contexto)
        if len(digitos) == 48:
            return _cruzar_contexto(analisar_arrecadacao(digitos, referencia), contexto)
        if len(digitos) == 44:
            if digitos.startswith("8"):
                return _cruzar_contexto(analisar_arrecadacao(digitos, referencia), contexto)
            return _cruzar_contexto(analisar_boleto_bancario(digitos, referencia), contexto)
        resultado = Resultado(
            tipo="desconhecido",
            valido_estrutural=False,
            veredito="",
            risco=0,
            resumo="",
            achados=[
                Achado(
                    "tamanho",
                    "perigo",
                    f"Código com {len(digitos)} números — tamanho não reconhecido",
                    "Linha digitável de boleto tem 47 números; guia de órgão "
                    "(IPVA/IPTU) tem 48; código de barras tem 44. Confira se "
                    "copiou o código inteiro.",
                    60,
                )
            ],
        )
        return fechar_veredito(resultado)
    resultado = Resultado(
        tipo="desconhecido",
        valido_estrutural=False,
        veredito="",
        risco=0,
        resumo="",
        achados=[
            Achado(
                "formato",
                "perigo",
                "Formato não reconhecido",
                "Isto não parece linha digitável nem Pix copia e cola. Não pague por este texto.",
                60,
            )
        ],
    )
    return fechar_veredito(resultado)
