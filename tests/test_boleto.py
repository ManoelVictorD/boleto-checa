from datetime import date

from boleto_checa.core.boleto import (
    analisar_arrecadacao,
    analisar_boleto_bancario,
    decodificar_fator,
    fator_para_data,
    gerar_arrecadacao,
    gerar_linha_digitavel,
)
from boleto_checa.core.verificar import verificar

LINHA = gerar_linha_digitavel("001", date(2027, 1, 15), 123456, "1234567890123456789012345")
GUIA_IPVA = gerar_arrecadacao("5", 98765, "0123", "2027001234567890123456789")


def test_linha_valida():
    r = analisar_boleto_bancario(LINHA, referencia=date(2026, 12, 12))
    assert r.valido_estrutural and r.veredito == "pode_conferir"
    assert r.dados["valor_centavos"] == 123456
    assert r.dados["vencimento"] == "2027-01-15"
    assert r.dados["nome_banco"] == "Banco do Brasil"


def test_codigo_barras_equivale_linha():
    barras = analisar_boleto_bancario(LINHA).dados["codigo_barras"]
    r = analisar_boleto_bancario(barras)
    assert r.valido_estrutural and r.dados["linha_digitavel"] == LINHA


def test_digito_trocado_reprova():
    adulterada = LINHA[:5] + ("9" if LINHA[5] != "9" else "8") + LINHA[6:]
    r = verificar(adulterada)
    assert not r.valido_estrutural and r.veredito == "nao_pague"


def test_formatacao_com_pontos_e_espacos():
    formatada = f"{LINHA[:5]}.{LINHA[5:10]} {LINHA[10:15]}.{LINHA[15:21]} {LINHA[21:]}"
    assert verificar(formatada).valido_estrutural


def test_guia_ipva_valida():
    r = verificar(GUIA_IPVA, {"tributo": "ipva"})
    assert r.tipo == "arrecadacao" and r.valido_estrutural and r.risco == 0


def test_segmento_errado_para_tributo():
    guia_energia = gerar_arrecadacao("3", 50000, "0456", "2027001111222233334444555")
    r = verificar(guia_energia, {"tributo": "ipva"})
    assert r.veredito == "nao_pague"
    assert any(a.codigo == "segmento_tributo" for a in r.achados)


def test_valor_divergente():
    r = verificar(GUIA_IPVA, {"tributo": "ipva", "valor_esperado": "500.00"})
    assert r.veredito == "nao_pague"
    assert any(a.codigo == "valor_divergente" for a in r.achados)


def test_valor_confere():
    r = verificar(GUIA_IPVA, {"tributo": "ipva", "valor_esperado": "987,65"})
    assert r.veredito == "pode_conferir"


def test_fator_ciclo_novo_2027():
    assert fator_para_data(date(2025, 2, 22)) == 1000
    assert decodificar_fator(1000, referencia=date(2026, 1, 1)) == date(2025, 2, 22)
    assert decodificar_fator(
        fator_para_data(date(2027, 3, 1)), referencia=date(2026, 12, 1)
    ) == date(2027, 3, 1)


def test_arrecadacao_mod11():
    guia = gerar_arrecadacao("1", 154230, "0456", "2027009876543210987654321", tipo_valor="8")
    r = analisar_arrecadacao(guia)
    assert r.valido_estrutural


def test_valor_aberto_alerta():
    linha = gerar_linha_digitavel("237", date(2027, 2, 10), 0, "9876543210987654321098765")
    r = verificar(linha)
    assert any(a.codigo == "valor_aberto" for a in r.achados)
    assert r.veredito in ("atencao", "nao_pague")


def test_tamanho_errado():
    r = verificar("1234567890")
    assert r.veredito == "nao_pague" and not r.valido_estrutural


def test_vazio_e_lixo():
    assert verificar("").veredito == "nao_pague"
    assert verificar("não é um código!!!").veredito == "nao_pague"
    assert verificar("9" * 5000).veredito == "nao_pague"
