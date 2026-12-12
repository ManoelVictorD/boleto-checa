"""Regressões da auditoria 12/12 passadas 3/4 (boleto-checa, gaps 1-11).

Cada teste reproduz a entrada executada pela auditoria que furava a
promessa central; todos têm que reprovar o código hostil agora.
"""

import argparse
from datetime import date

import pytest
from fastapi.testclient import TestClient

from boleto_checa.app import RateLimit, create_app
from boleto_checa.cli import _limpar, _porta
from boleto_checa.config import Config
from boleto_checa.core.boleto import gerar_arrecadacao, gerar_linha_digitavel
from boleto_checa.core.digitos import crc16_ccitt, somente_digitos
from boleto_checa.core.pix import analisar_pix, classificar_chave, gerar_pix
from boleto_checa.core.verificar import parse_valor_esperado, verificar

ORGAO = gerar_pix("12345678000195", "SECRETARIA DA FAZENDA", "BELO HORIZONTE", "987.65", "IPVA2027")


def _tlv(tag: str, valor: str) -> str:
    return f"{tag}{len(valor):02d}{valor}"


def _montar_pix(partes: list[str]) -> str:
    corpo = "".join(partes) + "6304"
    return corpo + crc16_ccitt(corpo)


def _conta(chave: str) -> str:
    return _tlv("26", _tlv("00", "br.gov.bcb.pix") + _tlv("01", chave))


def _base(chave: str = "12345678000195", valor: str | None = "987.65") -> list[str]:
    partes = [_tlv("00", "01"), _conta(chave), _tlv("52", "0000"), _tlv("53", "986")]
    if valor is not None:
        partes.append(_tlv("54", valor))
    partes += [_tlv("58", "BR"), _tlv("59", "SECRETARIA DA FAZENDA"), _tlv("60", "BELO HORIZONTE")]
    return partes


# Gap 1 — tag TLV duplicada (parser diferencial)
def test_pix_tag_26_duplicada_reprova():
    codigo = _montar_pix(
        [
            _tlv("00", "01"),
            _conta("52998224725"),
            _conta("12345678000195"),
            _tlv("52", "0000"),
            _tlv("53", "986"),
            _tlv("54", "987.65"),
            _tlv("58", "BR"),
            _tlv("59", "SECRETARIA DA FAZENDA"),
            _tlv("60", "BELO HORIZONTE"),
        ]
    )
    r = verificar(codigo, {"tributo": "ipva"})
    assert r.veredito == "nao_pague" and not r.valido_estrutural


def test_pix_tag_54_e_59_duplicadas_reprovam():
    for extra in (_tlv("54", "9999.99"), _tlv("59", "JOAO GOLPISTA")):
        codigo = _montar_pix(_base() + [extra])
        r = verificar(codigo, {"tributo": "ipva", "valor_esperado": "987.65"})
        assert r.veredito == "nao_pague", extra
        assert not any(a.codigo == "valor_confere" for a in r.achados)


def test_pix_campo_depois_do_crc_reprova():
    assert analisar_pix(ORGAO + _tlv("59", "OUTRO")).veredito == "nao_pague"


# Gap 2 — Pix sem chave/nome/moeda não é pode_conferir
def test_pix_so_com_gui_reprova():
    codigo = _montar_pix(
        [
            _tlv("00", "01"),
            _tlv("26", _tlv("00", "br.gov.bcb.pix")),
            _tlv("52", "0000"),
            _tlv("53", "986"),
            _tlv("58", "BR"),
            _tlv("59", "SECRETARIA DA FAZENDA"),
            _tlv("60", "BELO HORIZONTE"),
        ]
    )
    r = analisar_pix(codigo)
    assert r.veredito == "nao_pague" and not r.valido_estrutural


def test_pix_sem_campos_obrigatorios_reprova():
    codigo = _montar_pix([_tlv("00", "99"), _conta("12345678000195")])
    r = analisar_pix(codigo)
    assert r.veredito == "nao_pague" and r.risco >= 85
    assert any(a.codigo == "campo_obrigatorio" for a in r.achados)


# Gap 3 — valor Pix absurdo
@pytest.mark.parametrize(
    "valor", ["NaN", "Infinity", "-50.00", "0.00", "0.001", "1e2", "+10.00", "1e100000"]
)
def test_pix_valor_absurdo_reprova(valor):
    if len(valor) > 99:
        pytest.skip("valor não cabe no TLV")
    r = analisar_pix(_montar_pix(_base(valor=valor)))
    assert r.veredito == "nao_pague" and not r.valido_estrutural
    assert all(len(c.valor) < 200 for c in r.campos)


# Gap 4 — estatísticas sem chave/hash
def test_estatisticas_exige_chave_e_nao_vaza_hash():
    protegido = TestClient(
        create_app(Config(api_key="chave-de-teste-longa")), raise_server_exceptions=False
    )
    assert protegido.get("/v1/estatisticas").status_code == 401
    ok = protegido.get("/v1/estatisticas", headers={"X-API-Key": "chave-de-teste-longa"})
    assert ok.status_code == 200
    assert "ultimos_eventos" not in ok.json() and "hash" not in str(ok.json())


# Gap 5 — fail-open de configuração
def test_config_production_sem_chave_nao_sobe(monkeypatch):
    monkeypatch.setenv("BOLETO_ENV", "production")
    monkeypatch.delenv("BOLETO_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        Config.do_ambiente()


def test_config_chave_so_espaco_e_ambiente_desconhecido(monkeypatch):
    monkeypatch.setenv("BOLETO_ENV", "prod")
    monkeypatch.setenv("BOLETO_API_KEY", " ")
    with pytest.raises(RuntimeError):
        Config.do_ambiente()
    monkeypatch.setenv("BOLETO_ENV", "staging")
    monkeypatch.setenv("BOLETO_API_KEY", "chave-bem-longa-123456")
    with pytest.raises(RuntimeError):
        Config.do_ambiente()


def test_config_limites_invalidos(monkeypatch):
    monkeypatch.delenv("BOLETO_API_KEY", raising=False)
    monkeypatch.setenv("BOLETO_ENV", "dev")
    for nome, valor in [
        ("BOLETO_RATE_LIMIT_PER_MINUTE", "-5"),
        ("BOLETO_RATE_LIMIT_PER_MINUTE", "abc"),
        ("BOLETO_MAX_BODY_BYTES", "-1"),
    ]:
        monkeypatch.setenv(nome, valor)
        with pytest.raises(RuntimeError):
            Config.do_ambiente()
        monkeypatch.delenv(nome)


# Gap 6 — contexto que desligava a proteção
def test_tributo_com_espaco_nao_desliga_protecao():
    golpe = gerar_pix("52998224725", "JOAO DA SILVA", "SAO PAULO", "450.00")
    r = verificar(golpe, {"tributo": "ipva "})
    assert r.veredito == "nao_pague"
    assert any(a.codigo == "cpf_tributo" for a in r.achados)


def test_tributo_desconhecido_e_erro_explicito():
    r = verificar(ORGAO, {"tributo": "ipvaa"})
    assert any(a.codigo == "contexto_invalido" for a in r.achados)
    assert r.veredito == "nao_pague"


@pytest.mark.parametrize(
    "bruto,esperado",
    [
        ("1.234,56", "1234.56"),
        ("1542.30", "1542.30"),
        ("987,65", "987.65"),
        ("1.234", "1234"),
        ("NaN", None),
        ("Infinity", None),
        ("1e999", None),
        ("0x10", None),
        ("-10,00", None),
        ("abc", None),
    ],
)
def test_parse_valor_esperado(bruto, esperado):
    resultado = parse_valor_esperado(bruto)
    assert (str(resultado) if resultado is not None else None) == esperado


def test_valor_esperado_br_cruza_e_nan_nao_quebra():
    guia = gerar_arrecadacao("5", 123456, "0123", "2027001234567890123456789")
    assert verificar(guia, {"valor_esperado": "1.234,56"}).veredito == "pode_conferir"
    r = verificar(ORGAO, {"valor_esperado": "NaN"})
    assert any(a.codigo == "valor_esperado_invalido" for a in r.achados)


def test_recebedor_substring_generica_nao_confere():
    falso = gerar_pix("12345678000195", "PREFEITURA FALSA DO GOLPE"[:25], "OURO PRETO", "10.00")
    r = verificar(falso, {"recebedor_esperado": "PREFEITURA"})
    assert any(a.codigo == "recebedor_divergente" for a in r.achados)
    sem_nome = _montar_pix([p for p in _base() if not p.startswith("59")])
    r2 = verificar(sem_nome, {"recebedor_esperado": "SECRETARIA DA FAZENDA"})
    assert r2.veredito == "nao_pague"


# Gap 7 — dígito Unicode / tipos
def test_digito_unicode_nao_quebra_nem_classifica():
    assert somente_digitos("²٣４5") == "5"
    assert verificar("²" * 47).veredito == "nao_pague"
    assert verificar(12345).veredito == "nao_pague"  # type: ignore[arg-type]
    assert verificar(ORGAO, "ipva").veredito == "nao_pague"  # type: ignore[arg-type]


# Gap 8 — limites da API
def test_rate_limit_conta_por_codigo_e_poda():
    limite = RateLimit(50)
    assert limite.permitir("1.2.3.4", custo=50)
    assert not limite.permitir("1.2.3.4", custo=1)


def test_api_headers_em_erro_e_lote_item_longo():
    cliente = TestClient(create_app(Config(max_body_bytes=1024)), raise_server_exceptions=False)
    grande = cliente.post(
        "/v1/verificar", content=b"x" * 5000, headers={"Content-Type": "application/json"}
    )
    assert grande.status_code == 413
    assert grande.headers["x-content-type-options"] == "nosniff"
    lote = TestClient(create_app(Config()), raise_server_exceptions=False).post(
        "/v1/lote", json={"codigos": ["9" * 3000]}
    )
    assert lote.status_code == 422
    assert lote.headers["x-frame-options"] == "DENY"


def test_api_chave_nao_ascii_nao_vira_500():
    protegido = TestClient(
        create_app(Config(api_key="chave-de-teste-longa")), raise_server_exceptions=False
    )
    r = protegido.post(
        "/v1/verificar", json={"codigo": ORGAO}, headers={"X-API-Key": "chave-çãõ".encode()}
    )
    assert r.status_code == 401


def test_api_tributo_invalido_422():
    cliente = TestClient(create_app(Config()), raise_server_exceptions=False)
    r = cliente.post("/v1/verificar", json={"codigo": ORGAO, "contexto": {"tributo": "ipva "}})
    assert r.status_code == 200  # normaliza espaço, não desliga a proteção
    r2 = cliente.post("/v1/verificar", json={"codigo": ORGAO, "contexto": {"tributo": "xyz"}})
    assert r2.status_code == 422


# Gap 9 — paridade demo (estática) + CRC com acento
def test_pix_com_acento_crc_utf8_valido():
    codigo = gerar_pix("12345678000195", "SÃO PAULO FAZENDA", "SÃO PAULO", "10.00")
    assert analisar_pix(codigo).valido_estrutural


def test_telefone_chave_estrito():
    assert classificar_chave("+5511987654321")[0] == "telefone"
    assert classificar_chave("+123")[0] == "desconhecida"
    assert classificar_chave("+5501987654321")[0] == "desconhecida"


# Gap 10 — geradores validam
def test_geradores_rejeitam_entrada_malformada():
    with pytest.raises(ValueError):
        gerar_linha_digitavel("001", date(2050, 1, 1), 100, "1" * 25)
    with pytest.raises(ValueError):
        gerar_linha_digitavel("001", date(2027, 1, 1), -1, "1" * 25)
    with pytest.raises(ValueError):
        gerar_arrecadacao("8", 100, "01234", "1" * 25)
    with pytest.raises(ValueError):
        gerar_arrecadacao("5", 100, "0123", "1" * 25, tipo_valor="1")
    with pytest.raises(ValueError):
        gerar_pix("12345678000195", "N" * 26, "CIDADE", "10.00")
    with pytest.raises(ValueError):
        gerar_pix("12345678000195", "NOME", "CIDADE", "NaN")
    with pytest.raises(ValueError):
        gerar_pix("", "NOME", "CIDADE", "10.00")


# Gap 11 — CLI
def test_cli_limpa_escape_e_porta():
    assert "\x1b" not in _limpar("nome\x1b[2Jgolpe")
    assert _porta("8000") == 8000
    with pytest.raises(argparse.ArgumentTypeError):
        _porta("99999")


def test_linha_com_tab_e_quebra_normaliza():
    linha = gerar_linha_digitavel("001", date(2027, 1, 15), 123456, "1234567890123456789012345")
    colada = linha[:10] + "\t" + linha[10:25] + "\n" + linha[25:]
    assert verificar(colada).valido_estrutural
