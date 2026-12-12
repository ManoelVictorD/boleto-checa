"""Despachante: detecta o tipo do código e cruza com o contexto esperado."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal

from .boleto import analisar_arrecadacao, analisar_boleto_bancario
from .digitos import somente_digitos
from .modelos import Achado, Resultado, fechar_veredito
from .pix import analisar_pix

MAX_CODIGO = 2000
TRIBUTOS = ("", "ipva", "iptu", "outro")
_VALOR_MAX = Decimal("999999999.99")


def _norm(texto: str) -> str:
    sem = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return " ".join(sem.upper().split())


def parse_valor_esperado(bruto: object) -> Decimal | None:
    """Valor esperado em formato BR ou decimal — ou None se inválido.

    Aceita "1.234,56", "1234,56", "1234.56", "1.234" (milhar) e "1234".
    Rejeita NaN/Infinity/expoente/sinal/hex: contexto inválido nunca é
    ignorado em silêncio nem quebra a verificação.
    """
    if isinstance(bruto, bool):
        return None
    if isinstance(bruto, (int, float, Decimal)):
        texto = str(bruto)
    elif isinstance(bruto, str):
        texto = bruto.strip().removeprefix("R$").strip()
    else:
        return None
    if "," in texto:
        if not re.fullmatch(r"[0-9]{1,3}(\.[0-9]{3})*,[0-9]{2}|[0-9]+,[0-9]{2}", texto):
            return None
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[0-9]+\.[0-9]{2}", texto):
        pass
    elif re.fullmatch(r"[0-9]{1,3}(\.[0-9]{3})+", texto):
        texto = texto.replace(".", "")
    elif not re.fullmatch(r"[0-9]+", texto):
        return None
    valor = Decimal(texto)
    return valor if Decimal(0) < valor <= _VALOR_MAX else None


def _recebedor_confere(esperado: str, recebedor: str) -> bool:
    """Igualdade substancial por tokens — substring genérica não basta.

    "PREFEITURA" não confere com "PREFEITURA FALSA DO GOLPE"; nome cortado
    pelo limite de 25 caracteres do Pix confere se cobre >= 2/3 dos tokens.
    """
    esp, rec = _norm(esperado).split(), _norm(recebedor).split()
    if not esp or not rec:
        return False
    if esp == rec:
        return True
    menor, maior = (esp, rec) if len(esp) <= len(rec) else (rec, esp)
    return set(menor) <= set(maior) and len(menor) * 3 >= len(maior) * 2


def _cruzar_contexto(resultado: Resultado, contexto: dict) -> Resultado:
    tributo = str(contexto.get("tributo", "")).strip().lower()
    if tributo not in TRIBUTOS:
        resultado.achados.append(
            Achado(
                "contexto_invalido",
                "perigo",
                "Tributo informado não reconhecido",
                f"'{contexto.get('tributo')}' não é ipva, iptu ou outro — sem o "
                "contexto certo a conferência perde a proteção principal.",
                40,
            )
        )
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
        esperado_dec = parse_valor_esperado(valor_esperado)
        if esperado_dec is None:
            resultado.achados.append(
                Achado(
                    "valor_esperado_invalido",
                    "perigo",
                    "Valor esperado ilegível",
                    "Informe o valor oficial como 1.234,56 ou 1234.56. Do jeito que "
                    "veio, não deu para cruzar com o valor do código.",
                    40,
                )
            )
        else:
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
        recebedor = str(resultado.dados.get("recebedor", ""))
        if not _recebedor_confere(nome_esperado, recebedor):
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
    contexto_invalido = contexto is not None and not isinstance(contexto, dict)
    contexto = contexto if isinstance(contexto, dict) else {}
    texto = codigo.strip() if isinstance(codigo, str) else ""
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
    if contexto_invalido:
        contexto = {"tributo": "(contexto inválido)"}
    # Colar de PDF/guia traz tab/quebra de linha entre os blocos: normaliza
    # qualquer espaço em branco quando o resto é só dígito/ponto/hífen.
    compacto = re.sub(r"\s+", "", texto)
    if re.fullmatch(r"[0-9.\-]+", compacto):
        texto = compacto
    digitos = somente_digitos(texto)
    # Pix copia e cola começa com 000201 (payload format) e tem letras.
    if texto.startswith("000201") or "br.gov.bcb.pix" in texto.lower():
        return _cruzar_contexto(analisar_pix(texto, contexto), contexto)
    if len(digitos) == len(texto.replace(".", "").replace("-", "")):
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
