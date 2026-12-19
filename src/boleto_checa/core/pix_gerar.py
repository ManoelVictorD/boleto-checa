"""Geracao de Pix copia e cola (dividido de pix.py, ESP-17)."""

import re
from decimal import Decimal

from .digitos import crc16_ccitt

_VALOR_RE = re.compile(r"^[0-9]{1,12}\.[0-9]{2}$")
_VALOR_MAX = Decimal("999999999.99")
_TXID_RE = re.compile(r"^(\*\*\*|[A-Za-z0-9]{1,25})$")


def _tlv(tag: str, valor: str) -> str:
    if len(valor) > 99:
        raise ValueError(f"campo {tag} com {len(valor)} caracteres estoura o TLV (máx. 99)")
    return f"{tag}{len(valor):02d}{valor}"


def gerar_pix(
    chave: str, nome: str, cidade: str, valor: str | None = None, txid: str = "***"
) -> str:
    """Monta um Pix copia e cola válido (exemplos e testes).

    Valida a entrada e levanta ValueError em vez de gerar código malformado
    em silêncio (nome/cidade acima do padrão, valor fora do formato, txid
    inválido, chave vazia).
    """
    if not isinstance(chave, str) or not chave.strip():
        raise ValueError("chave Pix vazia")
    if not isinstance(nome, str) or not nome.strip() or len(nome) > 25:
        raise ValueError("nome do recebedor deve ter de 1 a 25 caracteres")
    if not isinstance(cidade, str) or not cidade.strip() or len(cidade) > 15:
        raise ValueError("cidade do recebedor deve ter de 1 a 15 caracteres")
    if valor is not None and (
        not _VALOR_RE.match(valor) or Decimal(valor) <= 0 or Decimal(valor) > _VALOR_MAX
    ):
        raise ValueError("valor deve ser como '987.65', positivo e plausível")
    if not _TXID_RE.match(txid or ""):
        raise ValueError("txid deve ser '***' ou até 25 letras/números")
    conta = _tlv("00", "br.gov.bcb.pix") + _tlv("01", chave)
    partes = [_tlv("00", "01"), _tlv("26", conta), _tlv("52", "0000"), _tlv("53", "986")]
    if valor:
        partes.append(_tlv("54", valor))
    partes += [
        _tlv("58", "BR"),
        _tlv("59", nome),
        _tlv("60", cidade),
        _tlv("62", _tlv("05", txid)),
    ]
    corpo = "".join(partes) + "6304"
    return corpo + crc16_ccitt(corpo)
