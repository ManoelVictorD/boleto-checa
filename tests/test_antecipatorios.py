"""Testes antecipatórios (A109): metamórfico + golden + combinatorial."""

from boleto_checa.core.digitos import crc16_ccitt, mod10, somente_digitos


def test_metamorfico_somente_digitos_idempotente_e_invariante_a_formatacao() -> None:
    for bruto in ["34191.79001", " 34191 79001 ", "3419179001"]:
        assert somente_digitos(somente_digitos(bruto)) == "3419179001"


def test_golden_crc16_e_mod10_conhecidos() -> None:
    # Vetor clássico CRC-16/CCITT-FALSE de "123456789" = 0x29B1.
    assert crc16_ccitt("123456789") == "29B1"
    assert mod10("341917900") == 1


def test_combinatorial_mod10_sempre_digito_unico() -> None:
    for n in range(0, 10000, 137):
        assert 0 <= mod10(f"{n:05d}") <= 9
