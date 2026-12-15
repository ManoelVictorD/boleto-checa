"""Auditoria de profundidade 13/12/2026.

Limiares exatos do veredito, bordas dos dígitos/configuração, cruzamento
de contexto (tolerância de 1 centavo, recebedor cortado), Pix adulterado
com CRC recalculado (moeda/país/categoria/GUI errados — o golpista que
monta código bem-formado) e bordas da API/CLI.
"""

from __future__ import annotations

import io
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from boleto_checa.app import Auditoria, RateLimit, create_app
from boleto_checa.cli import _limpar, main
from boleto_checa.config import Config
from boleto_checa.core.boleto import (
    analisar_boleto_bancario,
    decodificar_fator,
    fator_para_data,
    gerar_arrecadacao,
    gerar_linha_digitavel,
)
from boleto_checa.core.digitos import (
    cnpj_valido,
    cpf_valido,
    crc16_ccitt,
    formatar_cnpj,
    mod10,
    somente_digitos,
)
from boleto_checa.core.modelos import Achado, Resultado, fechar_veredito
from boleto_checa.core.pix import analisar_pix, classificar_chave, gerar_pix
from boleto_checa.core.verificar import verificar

GUIA_IPVA = gerar_arrecadacao("5", 98765, "0123", "2027001234567890123456789")
PIX_ORGAO = gerar_pix(
    "12345678000195", "SECRETARIA DA FAZENDA", "BELO HORIZONTE", "987.65", "IPVA2027"
)


def _resultado(pesos: list[tuple[str, int]], valido: bool = True) -> Resultado:
    return Resultado(
        tipo="pix",
        valido_estrutural=valido,
        veredito="",
        risco=0,
        resumo="",
        achados=[Achado(f"a{i}", nivel, "t", "e", peso) for i, (nivel, peso) in enumerate(pesos)],
    )


# ---------- veredito: limiares exatos ----------


def test_veredito_limiares_25_e_60() -> None:
    assert fechar_veredito(_resultado([("atencao", 24)])).veredito == "pode_conferir"
    assert fechar_veredito(_resultado([("atencao", 25)])).veredito == "atencao"
    assert fechar_veredito(_resultado([("atencao", 59)])).veredito == "atencao"
    assert fechar_veredito(_resultado([("atencao", 60)])).veredito == "nao_pague"


def test_veredito_achado_grave_sozinho_trava_e_invalido_tem_piso_85() -> None:
    # Perigo com peso 40 trava mesmo com risco total abaixo de 60.
    grave = fechar_veredito(_resultado([("perigo", 40)]))
    assert grave.veredito == "nao_pague" and grave.risco == 40
    # Perigo leve (39) não trava sozinho.
    assert fechar_veredito(_resultado([("perigo", 39)])).veredito == "atencao"
    invalido = fechar_veredito(_resultado([], valido=False))
    assert invalido.risco == 85 and invalido.veredito == "nao_pague"
    # Risco nunca passa de 100.
    assert fechar_veredito(_resultado([("perigo", 80), ("perigo", 80)])).risco == 100
    assert len(invalido.proximos_passos) == 4


# ---------- dígitos e documentos: bordas ----------


def test_digitos_rejeitam_vazio_unicode_e_tipo_errado() -> None:
    with pytest.raises(ValueError):
        mod10("")
    with pytest.raises(ValueError):
        mod10("١٢٣")  # dígitos arábicos não são ASCII
    with pytest.raises(TypeError):
        somente_digitos(123)  # type: ignore[arg-type]
    assert somente_digitos("a1²2٣") == "12"
    assert cpf_valido(None) is False  # type: ignore[arg-type]
    assert cnpj_valido(12345678000195) is False  # type: ignore[arg-type]
    assert formatar_cnpj("12345678000195") == "12.345.678/0001-95"
    assert formatar_cnpj("123") == "123"
    assert formatar_cnpj(None) == "None"  # type: ignore[arg-type]


def test_fator_zero_e_ciclos() -> None:
    assert decodificar_fator(0) is None
    assert fator_para_data(date(2025, 2, 22)) == 1000
    assert fator_para_data(date(2025, 2, 21)) == 9999  # véspera do reinício
    # Referência antiga escolhe o ciclo antigo para o mesmo fator.
    assert decodificar_fator(1000, referencia=date(2000, 1, 1)) == date(2000, 7, 3)


def test_geradores_nos_limites_de_valor() -> None:
    linha_zero = gerar_linha_digitavel("001", date(2027, 1, 15), 0, "1" * 25)
    resultado = analisar_boleto_bancario(linha_zero, referencia=date(2026, 12, 13))
    assert any(a.codigo == "valor_aberto" for a in resultado.achados)
    with pytest.raises(ValueError):
        gerar_linha_digitavel("001", date(2027, 1, 15), -1, "1" * 25)
    with pytest.raises(ValueError):
        gerar_linha_digitavel("001", date(2027, 1, 15), True, "1" * 25)  # bool não é int
    with pytest.raises(ValueError):
        gerar_arrecadacao("8", 100, "0123", "1" * 25)  # segmento 8 não existe
    with pytest.raises(ValueError):
        gerar_pix("12345678000195", "NOME", "CIDADE", "0.00")
    with pytest.raises(ValueError):
        gerar_pix("12345678000195", "NOME", "CIDADE", "10.00", txid="com espaço")


def test_banco_desconhecido_e_vencimento_antigo_alertam() -> None:
    linha = gerar_linha_digitavel("999", date(2020, 1, 15), 10000, "1" * 25)
    resultado = analisar_boleto_bancario(linha, referencia=date(2026, 12, 13))
    codigos = {a.codigo for a in resultado.achados}
    assert "banco_desconhecido" in codigos
    assert "vencido_antigo" in codigos


# ---------- Pix adulterado com CRC recalculado ----------


def _com_crc(corpo_sem_crc: str) -> str:
    corpo = corpo_sem_crc + "6304"
    return corpo + crc16_ccitt(corpo)


def test_pix_moeda_pais_categoria_e_gui_errados_com_crc_valido() -> None:
    base = PIX_ORGAO[:-8]  # sem 6304+CRC
    for adulterado, codigo in [
        (base.replace("5303986", "5303840"), "campo_obrigatorio"),  # moeda USD
        (base.replace("5802BR", "5802US"), "campo_obrigatorio"),  # país US
        (base.replace("52040000", "5204ABCD"), "campo_obrigatorio"),  # categoria lixo
        (base.replace("br.gov.bcb.pix", "br.gov.bcb.piz"), "gui"),
        (base.replace("000201", "000202", 1), "campo_obrigatorio"),  # formato != 01
    ]:
        resultado = analisar_pix(_com_crc(adulterado))
        assert resultado.veredito == "nao_pague", codigo
        assert any(a.codigo == codigo for a in resultado.achados), codigo
        # O CRC fecha (foi recalculado): a trava é o campo, não o CRC.
        assert not any(a.codigo == "crc" for a in resultado.achados)


def test_pix_nome_longo_e_txid_estranho_alertam_sem_travar_sozinhos() -> None:
    conta = "0014br.gov.bcb.pix" + "011412345678000195"
    corpo = (
        "000201"
        + f"26{len(conta):02d}{conta}"
        + "52040000"
        + "5303986"
        + "540510.00"
        + "5802BR"
        + "5926"
        + "N" * 26  # nome acima dos 25 do padrão
        + "6006CIDADE"
        + "6210"
        + "0506tx!id#"
    )
    resultado = analisar_pix(_com_crc(corpo))
    codigos = {a.codigo for a in resultado.achados}
    assert "nome_longo" in codigos
    assert "txid_estranho" in codigos


def test_classificar_chave_bordas() -> None:
    assert classificar_chave("123E4567-E89B-12D3-A456-426614174000")[0] == "aleatória (EVP)"
    assert classificar_chave("a..b@exemplo.com")[0] == "desconhecida"  # ponto duplo
    assert classificar_chave("12.345.678/0001-95")[0] == "desconhecida"  # formatado não é chave
    assert classificar_chave("")[0] == "desconhecida"
    assert classificar_chave(None)[0] == "desconhecida"  # type: ignore[arg-type]


# ---------- cruzamento de contexto ----------


def test_valor_esperado_tolerancia_de_um_centavo() -> None:
    confere = verificar(GUIA_IPVA, {"tributo": "ipva", "valor_esperado": "987,66"})
    assert any(a.codigo == "valor_confere" for a in confere.achados)
    diverge = verificar(GUIA_IPVA, {"tributo": "ipva", "valor_esperado": "987,67"})
    assert any(a.codigo == "valor_divergente" for a in diverge.achados)
    assert diverge.veredito == "nao_pague"


def test_recebedor_cortado_no_limite_do_pix_confere() -> None:
    # Nome cortado em 25 caracteres cobre >= 2/3 dos tokens: confere.
    resultado = verificar(PIX_ORGAO, {"recebedor_esperado": "SECRETARIA DA FAZENDA ESTADUAL"})
    assert not any(a.codigo == "recebedor_divergente" for a in resultado.achados)
    divergente = verificar(PIX_ORGAO, {"recebedor_esperado": "PREFEITURA MUNICIPAL"})
    assert any(a.codigo == "recebedor_divergente" for a in divergente.achados)


def test_contexto_e_codigo_de_tipo_errado_nao_quebram() -> None:
    assert verificar(None).veredito == "nao_pague"  # type: ignore[arg-type]
    assert verificar(12345).veredito == "nao_pague"  # type: ignore[arg-type]
    assert verificar("9" * 2001).veredito == "nao_pague"  # acima do teto
    contexto_lixo = verificar(GUIA_IPVA, contexto="ipva")  # type: ignore[arg-type]
    assert any(a.codigo == "contexto_invalido" for a in contexto_lixo.achados)
    assert contexto_lixo.veredito == "nao_pague"


def test_iptu_em_segmento_de_energia_e_boleto_bancario_para_tributo() -> None:
    guia_energia = gerar_arrecadacao("3", 50000, "0456", "2027001111222233334444555")
    resultado = verificar(guia_energia, {"tributo": "iptu"})
    assert any(a.codigo == "segmento_tributo" for a in resultado.achados)

    linha = gerar_linha_digitavel("001", date(2027, 1, 15), 98765, "1" * 25)
    bancario = verificar(linha, {"tributo": "ipva"}, referencia=date(2026, 12, 13))
    assert any(a.codigo == "boleto_bancario_tributo" for a in bancario.achados)


# ---------- configuração: variantes e limites ----------


def test_config_ambientes_e_docs_variantes(monkeypatch: pytest.MonkeyPatch) -> None:
    for bruto, esperado in [("development", "dev"), ("PRODUÇÃO", "prod"), (" dev ", "dev")]:
        monkeypatch.setenv("BOLETO_ENV", bruto)
        # Chave forte montada em pedaços (entropia >= 128 bits, 15/12);
        # "x" * 32 é recusada pela entropia, nenhum literal de chave aqui.
        chave_forte = "".join(
            ["aB3dF6hJ", "kL9mN2pQ", "rS5tV8wX", "yZ1cE4gH", "jK7mP0sU"]
        )
        monkeypatch.setenv("BOLETO_API_KEY", chave_forte)
        assert Config.do_ambiente().ambiente == esperado
    monkeypatch.setenv("BOLETO_ENV", "staging")
    with pytest.raises(RuntimeError):
        Config.do_ambiente()

    monkeypatch.setenv("BOLETO_ENV", "dev")
    monkeypatch.delenv("BOLETO_API_KEY", raising=False)
    for bruto, esperado in [("sim", True), ("1", True), ("não", False), ("0", False)]:
        monkeypatch.setenv("BOLETO_DOCS", bruto)
        assert Config.do_ambiente().docs is esperado
    monkeypatch.setenv("BOLETO_DOCS", "talvez")
    with pytest.raises(RuntimeError):
        Config.do_ambiente()


def test_config_limites_nos_extremos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOLETO_ENV", "dev")
    monkeypatch.delenv("BOLETO_API_KEY", raising=False)
    monkeypatch.setenv("BOLETO_RATE_LIMIT_PER_MINUTE", "1")
    monkeypatch.setenv("BOLETO_MAX_BODY_BYTES", "1024")
    cfg = Config.do_ambiente()
    assert cfg.rate_limit_por_minuto == 1 and cfg.max_body_bytes == 1024
    monkeypatch.setenv("BOLETO_RATE_LIMIT_PER_MINUTE", "0")
    with pytest.raises(RuntimeError):
        Config.do_ambiente()
    monkeypatch.setenv("BOLETO_RATE_LIMIT_PER_MINUTE", "12.5")
    with pytest.raises(RuntimeError):
        Config.do_ambiente()


# ---------- API e CLI: bordas ----------


def test_api_lote_limites_e_validacao(client: TestClient) -> None:
    assert client.post("/v1/lote", json={"codigos": []}).status_code == 422
    assert client.post("/v1/lote", json={"codigos": [GUIA_IPVA] * 51}).status_code == 422
    assert client.post("/v1/lote", json={"codigos": [GUIA_IPVA] * 50}).status_code == 200
    assert client.post("/v1/verificar", json={"codigo": "9" * 2001}).status_code == 422
    assert client.post("/v1/verificar", json={"codigo": ""}).status_code == 422
    assert client.get("/v1/verificar").status_code == 405
    # Tributo em caixa alta é normalizado, não recusado.
    resposta = client.post(
        "/v1/verificar", json={"codigo": GUIA_IPVA, "contexto": {"tributo": " IPVA "}}
    )
    assert resposta.status_code == 200
    assert resposta.json()["veredito"] == "pode_conferir"


def test_api_bancos_segmentos_e_docs_ligado() -> None:
    cliente = TestClient(create_app(Config(docs=True)), raise_server_exceptions=False)
    bancos = cliente.get("/v1/bancos")
    assert bancos.status_code == 200
    assert bancos.json()["bancos"]["001"] == "Banco do Brasil"
    segmentos = cliente.get("/v1/segmentos")
    assert "5" in segmentos.json()["segmentos"]
    assert cliente.get("/docs").status_code == 200
    assert cliente.get("/openapi.json").status_code == 200


def test_rate_limit_custo_e_auditoria_capacidade() -> None:
    limite = RateLimit(2)
    assert limite.permitir("ip", custo=3) is False  # custo acima do teto não consome
    assert limite.permitir("ip", custo=2) is True
    assert limite.permitir("ip", custo=1) is False
    assert limite.permitir("outro-ip", custo=1) is True

    auditoria = Auditoria(capacidade=3)
    for i in range(5):
        auditoria.registrar(f"codigo-{i}", "pix", "atencao")
    estatisticas = auditoria.estatisticas()
    assert estatisticas["total_verificacoes"] == 5
    assert estatisticas["por_veredito"] == {"atencao": 5}
    assert "codigo" not in json.dumps(estatisticas)  # nunca o código em claro


def test_cli_stdin_json_e_sem_comando(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(GUIA_IPVA + "\n"))
    assert main(["verificar", "--stdin", "--tributo", "ipva"]) == 0
    assert "pode_conferir" in capsys.readouterr().out

    pix_golpe = gerar_pix("52998224725", "JOAO DA SILVA", "SAO PAULO", "450.00")
    assert main(["verificar", pix_golpe, "--tributo", "ipva", "--json"]) == 2
    dados = json.loads(capsys.readouterr().out)
    assert dados["veredito"] == "nao_pague"

    assert main([]) == 0  # sem comando mostra ajuda, não sobe servidor
    assert "boleto-checa" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["servidor", "--porta", "70000"])
    with pytest.raises(SystemExit):
        main(["verificar"])  # sem código e sem --stdin


def test_cli_limpar_neutraliza_escape_de_terminal() -> None:
    assert _limpar("nome\x1b[2Jlimpa") == "nome�[2Jlimpa"
    assert _limpar("linha1\nlinha2\tcoluna") == "linha1\nlinha2\tcoluna"
    assert _limpar(42) == "42"
