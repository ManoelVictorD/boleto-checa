"""Dígitos verificadores: módulo 10, módulo 11, CRC16 e CPF/CNPJ."""

from __future__ import annotations


def somente_digitos(texto: str) -> str:
    """Só dígitos ASCII 0-9.

    ``str.isdigit`` aceita '²', dígitos arábicos e fullwidth, que depois
    quebram ``int()`` ou classificam errado — linha digitável é ASCII.
    """
    if not isinstance(texto, str):
        raise TypeError("somente_digitos espera str")
    return "".join(c for c in texto if "0" <= c <= "9")


def _exigir_digitos_ascii(campo: str) -> None:
    if not isinstance(campo, str) or not campo or any(not ("0" <= c <= "9") for c in campo):
        raise ValueError("campo deve conter só dígitos ASCII 0-9")


def mod10(campo: str) -> int:
    """DV módulo 10 (FEBRABAN): pesos 2,1 da direita para a esquerda."""
    _exigir_digitos_ascii(campo)
    total = 0
    peso = 2
    for ch in reversed(campo):
        produto = int(ch) * peso
        total += produto // 10 + produto % 10
        peso = 1 if peso == 2 else 2
    resto = total % 10
    return 0 if resto == 0 else 10 - resto


def mod11_boleto(codigo_sem_dv: str) -> int:
    """DV geral do boleto bancário (módulo 11, pesos 2..9 cíclicos).

    Regra FEBRABAN: se o resultado for 0, 10 ou 11, o DV é 1.
    """
    _exigir_digitos_ascii(codigo_sem_dv)
    total = 0
    peso = 2
    for ch in reversed(codigo_sem_dv):
        total += int(ch) * peso
        peso = 2 if peso == 9 else peso + 1
    dv = 11 - (total % 11)
    return 1 if dv in (0, 10, 11) else dv


def mod11_arrecadacao(codigo_sem_dv: str) -> int:
    """DV módulo 11 da arrecadação: resto 0/1 -> 0; resto 10 -> 1."""
    _exigir_digitos_ascii(codigo_sem_dv)
    total = 0
    peso = 2
    for ch in reversed(codigo_sem_dv):
        total += int(ch) * peso
        peso = 2 if peso == 9 else peso + 1
    resto = total % 11
    if resto in (0, 1):
        return 0
    if resto == 10:
        return 1
    return 11 - resto


def crc16_ccitt(dados: str) -> str:
    """CRC16-CCITT (polinômio 0x1021, inicial 0xFFFF) do BR Code Pix."""
    crc = 0xFFFF
    for byte in dados.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def _dv_documento(base: str, pesos: list[int]) -> int:
    resto = sum(int(d) * p for d, p in zip(base, pesos, strict=True)) % 11
    return 0 if resto < 2 else 11 - resto


def cpf_valido(cpf: str) -> bool:
    if not isinstance(cpf, str):
        return False
    d = somente_digitos(cpf)
    if len(d) != 11 or len(set(d)) == 1:
        return False
    return _dv_documento(d[:9], list(range(10, 1, -1))) == int(d[9]) and _dv_documento(
        d[:10], list(range(11, 1, -1))
    ) == int(d[10])


def cnpj_valido(cnpj: str) -> bool:
    if not isinstance(cnpj, str):
        return False
    d = somente_digitos(cnpj)
    if len(d) != 14 or len(set(d)) == 1:
        return False
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    p2 = [6, *p1]
    return _dv_documento(d[:12], p1) == int(d[12]) and _dv_documento(d[:13], p2) == int(d[13])


def formatar_cnpj(cnpj: str) -> str:
    if not isinstance(cnpj, str):
        return str(cnpj)
    d = somente_digitos(cnpj)
    if len(d) != 14:
        return cnpj
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
