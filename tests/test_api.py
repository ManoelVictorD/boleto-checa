from fastapi.testclient import TestClient

from boleto_checa.app import create_app
from boleto_checa.config import Config
from boleto_checa.core.boleto import gerar_arrecadacao
from boleto_checa.core.pix import gerar_pix

GUIA = gerar_arrecadacao("5", 98765, "0123", "2027001234567890123456789")
PIX = gerar_pix("52998224725", "JOAO DA SILVA", "SAO PAULO", "450.00", "IPVA2027")


def test_health_e_raiz(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/").json()["nome"] == "boleto-checa"


def test_verificar_guia(client):
    r = client.post("/v1/verificar", json={"codigo": GUIA, "contexto": {"tributo": "ipva"}})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["veredito"] == "pode_conferir" and corpo["tipo"] == "arrecadacao"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"


def test_verificar_golpe_pix(client):
    r = client.post("/v1/verificar", json={"codigo": PIX, "contexto": {"tributo": "ipva"}})
    assert r.json()["veredito"] == "nao_pague"


def test_lote(client):
    r = client.post(
        "/v1/lote", json={"codigos": [GUIA, PIX, "lixo"], "contexto": {"tributo": "ipva"}}
    )
    assert r.json()["quantidade"] == 3


def test_bancos_segmentos(client):
    assert client.get("/v1/bancos").json()["bancos"]["001"] == "Banco do Brasil"
    assert "5" in client.get("/v1/segmentos").json()["segmentos"]


def test_estatisticas_sem_codigo_em_claro(client):
    client.post("/v1/verificar", json={"codigo": GUIA})
    stats = client.get("/v1/estatisticas").json()
    assert stats["total_verificacoes"] >= 1
    assert GUIA not in str(stats)  # LGPD: só hash


def test_validacao_entrada(client):
    assert client.post("/v1/verificar", json={"codigo": ""}).status_code == 422
    assert client.post("/v1/verificar", json={"codigo": "9" * 3000}).status_code == 422
    assert client.post("/v1/lote", json={"codigos": ["1"] * 51}).status_code == 422


def test_chave_api_quando_configurada():
    protegido = TestClient(
        create_app(Config(api_key="chave-de-teste")), raise_server_exceptions=False
    )
    assert protegido.post("/v1/verificar", json={"codigo": GUIA}).status_code == 401
    ok = protegido.post(
        "/v1/verificar", json={"codigo": GUIA}, headers={"X-API-Key": "chave-de-teste"}
    )
    assert ok.status_code == 200


def test_rate_limit():
    limitado = TestClient(
        create_app(Config(rate_limit_por_minuto=2)), raise_server_exceptions=False
    )
    for _ in range(2):
        assert limitado.post("/v1/verificar", json={"codigo": GUIA}).status_code == 200
    assert limitado.post("/v1/verificar", json={"codigo": GUIA}).status_code == 429


def test_docs_desligada_por_padrao(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_prod_sem_chave_nao_sobe(monkeypatch):
    monkeypatch.setenv("BOLETO_ENV", "prod")
    monkeypatch.delenv("BOLETO_API_KEY", raising=False)
    try:
        Config.do_ambiente()
        raise AssertionError("deveria ter falhado (fail-closed)")
    except RuntimeError:
        pass
