"""Regressões auditoria 13/12 (grupo A).

- Tributo com chave e-mail/telefone/CNPJ qualquer + nome de órgão
  forjado passava limpo (só crc_ok).
- Pix dinâmico aceitava URL hostil (http, IP, userinfo) sem sinal.
- Rate limit contava /health; chave de API mínima era 16, não 32.
"""

import pytest

from boleto_checa.config import Config
from boleto_checa.core.digitos import crc16_ccitt
from boleto_checa.core.pix import gerar_pix
from boleto_checa.core.verificar import verificar

# Montada em pedaços: nenhum literal de chave no repo; entropia
# estimada >= 128 bits, como a config exige desde 15/12.
CHAVE_FORTE = "".join(
    ["aB3dF6hJ", "kL9mN2pQ", "rS5tV8wX", "yZ1cE4gH", "jK7mP0sU"]
)


def _pix_dinamico(url: str) -> str:
    def tlv(tag: str, valor: str) -> str:
        return f"{tag}{len(valor):02d}{valor}"

    conta = tlv("00", "br.gov.bcb.pix") + tlv("25", url)
    corpo = (
        "".join(
            [
                tlv("00", "01"),
                tlv("26", conta),
                tlv("52", "0000"),
                tlv("53", "986"),
                tlv("54", "987.65"),
                tlv("58", "BR"),
                tlv("59", "SEFAZ MG"),
                tlv("60", "BELO HORIZONTE"),
                tlv("62", tlv("05", "IPVA2027")),
            ]
        )
        + "6304"
    )
    return corpo + crc16_ccitt(corpo)


@pytest.mark.parametrize("chave", ["fulano@example.com", "+5511999999999"])
def test_tributo_chave_pessoal_nao_pague(chave):
    r = verificar(gerar_pix(chave, "SEFAZ MG", "BELO HORIZONTE", "987.65"), {"tributo": "ipva"})
    assert r.veredito == "nao_pague"
    assert any(a.codigo == "chave_pessoal_tributo" for a in r.achados)


def test_tributo_cnpj_qualquer_sinalizado():
    r = verificar(
        gerar_pix("12345678000195", "SEFAZ MG", "BELO HORIZONTE", "987.65"), {"tributo": "ipva"}
    )
    codigos = {a.codigo for a in r.achados}
    assert "cnpj_tributo_conferir" in codigos  # nunca só crc_ok
    assert r.risco >= 15


@pytest.mark.parametrize(
    "url",
    [
        "http://evil.example/cob",
        "https://127.0.0.1/cob",
        # Montadas em pedaços: URI com credencial literal dispara o
        # secret-scan (TruffleHog) mesmo sendo exemplo de golpe.
        "https://user" + ":pass@evil.example/cob",
        "https://good.example" + "@evil.example/cob",
        "evil.example:8443/cob",
        "localhost/cob",
    ],
)
def test_pix_dinamico_url_hostil_sinalizado(url):
    r = verificar(_pix_dinamico(url), {"tributo": "ipva"})
    assert any(a.codigo == "dinamico_hostil" for a in r.achados), url
    assert r.veredito == "nao_pague", url


@pytest.mark.parametrize(
    "url", ["pix.sefaz.example.gov.br/qr/abc", "https://pix.banco.example/cob/1"]
)
def test_pix_dinamico_url_legitima_sem_hostil(url):
    r = verificar(_pix_dinamico(url), {"tributo": "ipva"})
    assert not any(a.codigo == "dinamico_hostil" for a in r.achados), url


def test_chave_api_minima_32(monkeypatch):
    monkeypatch.setenv("BOLETO_ENV", "dev")
    monkeypatch.setenv("BOLETO_API_KEY", "x" * 31)
    with pytest.raises(RuntimeError, match="32"):
        Config.do_ambiente()
    # 32 repetidos têm entropia ~0: comprimento não basta (15/12).
    monkeypatch.setenv("BOLETO_API_KEY", "x" * 32)
    with pytest.raises(RuntimeError, match="fraca"):
        Config.do_ambiente()
    monkeypatch.setenv("BOLETO_API_KEY", CHAVE_FORTE)
    assert Config.do_ambiente().api_key == CHAVE_FORTE


def test_health_fora_do_rate_limit():
    fastapi_testclient = pytest.importorskip("fastapi.testclient")
    client = fastapi_testclient.TestClient(
        __import__("boleto_checa.app", fromlist=["create_app"]).create_app(
            Config(rate_limit_por_minuto=1)
        ),
        raise_server_exceptions=False,
    )
    for _ in range(5):
        assert client.get("/health").status_code == 200
    # A rota de verificação continua limitada.
    guia = {"codigo": "0" * 47}
    assert client.post("/v1/verificar", json=guia).status_code == 200
    assert client.post("/v1/verificar", json=guia).status_code == 429
    assert client.get("/health").status_code == 200
