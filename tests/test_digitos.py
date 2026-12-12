from boleto_checa.core.digitos import (
    cnpj_valido,
    cpf_valido,
    crc16_ccitt,
    mod10,
    mod11_arrecadacao,
    mod11_boleto,
)


def test_mod10_conhecido():
    assert mod10("001912345") == 4  # bloco de exemplo FEBRABAN


def test_mod11_boleto_regra_um():
    # Resultado 0/10/11 vira DV 1 (regra FEBRABAN).
    for codigo in ("0019000000000000000000000000000000000000000",):
        assert mod11_boleto(codigo) in range(1, 10)


def test_mod11_arrecadacao_faixa():
    assert all(0 <= mod11_arrecadacao(str(i) * 20) <= 9 for i in range(10))


def test_crc16_vetor_conhecido():
    # Vetor clássico CRC-16/CCITT-FALSE de "123456789" = 0x29B1.
    assert crc16_ccitt("123456789") == "29B1"


def test_cpf_cnpj():
    assert cpf_valido("52998224725")
    assert not cpf_valido("52998224726")
    assert not cpf_valido("11111111111")
    assert cnpj_valido("12345678000195")
    assert not cnpj_valido("12345678000196")
    assert not cnpj_valido("00000000000000")
