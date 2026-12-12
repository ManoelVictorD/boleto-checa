"""Entradas hostis nunca quebram a verificação (A10/A21)."""

import itertools

from boleto_checa.core.verificar import verificar

HOSTIS = [
    "",
    " ",
    "\x00\x01\x02",
    "'; DROP TABLE boletos; --",
    "<script>alert(1)</script>",
    "000201",
    "000201" + "9" * 500,
    "8" * 48,
    "0" * 47,
    "9" * 44,
    "00020126360014br.gov.bcb.pix",
    "💸" * 100,
    "a" * 2000,
    "1" * 2001,
    "85650.00009",
    "..%2f..%2fetc%2fpasswd",
    "{{7*7}}",
    "\n\r\t",
]


def test_hostis_nunca_quebram():
    for entrada in HOSTIS:
        r = verificar(entrada, {"tributo": "ipva", "valor_esperado": "abc"})
        assert r.veredito in ("pode_conferir", "atencao", "nao_pague")
        assert 0 <= r.risco <= 100


def test_todas_as_trocas_de_um_digito_sao_detectadas():
    from boleto_checa.core.boleto import gerar_arrecadacao

    guia = gerar_arrecadacao("5", 98765, "0123", "2027001234567890123456789")
    for posicao, novo in itertools.product(range(48), "0123456789"):
        if guia[posicao] == novo:
            continue
        adulterada = guia[:posicao] + novo + guia[posicao + 1 :]
        assert not verificar(adulterada).valido_estrutural, (posicao, novo)
