import json
import re
from pathlib import Path

from boleto_checa.core.verificar import verificar

DEMO = Path(__file__).resolve().parent.parent / "demo"


def test_demo_sem_http_externo():
    html = (DEMO / "index.html").read_text(encoding="utf-8")
    js = (DEMO / "app.js").read_text(encoding="utf-8")
    assert "http://" not in html and "http://" not in js
    assert "frame-ancestors" not in html  # A39: só vale por header
    assert "Content-Security-Policy" in html
    assert "console." not in js
    assert not re.search(r'<script[^>]*src="http', html)
    assert (DEMO / ".nojekyll").exists()
    assert (DEMO / ".well-known" / "security.txt").exists()
    assert (DEMO / "favicon.svg").exists()


def test_paleta_propria():
    css = (DEMO / "styles.css").read_text(encoding="utf-8")
    assert "#166534" in css and "#f7efdb" in css
    for proibida in ("#0A1628", "#00D4B8", "#FFB020", "#3B0764"):
        assert proibida.lower() not in css.lower()


def test_exemplos_da_demo_conferem_com_python():
    dados = json.loads((DEMO / "demo-data.json").read_text(encoding="utf-8"))
    esperado = {
        "ipva-ok": "pode_conferir",
        "iptu-ok": "pode_conferir",
        "boleto-ok": "pode_conferir",
        "pix-orgao": "pode_conferir",
        "pix-golpe": "nao_pague",
        "boleto-adulterado": "nao_pague",
    }
    for exemplo in dados["exemplos"]:
        resultado = verificar(exemplo["codigo"], {"tributo": exemplo["tributo"]})
        assert resultado.veredito == esperado[exemplo["id"]], exemplo["id"]


def test_demo_paridade_com_python():
    """Gap 9 da auditoria 12/12: demo não pode divergir do núcleo Python."""
    js = (DEMO / "app.js").read_text(encoding="utf-8")
    assert "TextEncoder" in js and "charCodeAt" not in js  # CRC em UTF-8
    assert '"735":"Neon Pagamentos"' in js  # banco 735 presente
    assert "hasOwnProperty" in js  # tag TLV duplicada rejeitada
    assert "campo_obrigatorio" in js  # campos obrigatórios do BR Code
    assert "parseValorEsperadoCentavos" in js  # valor esperado BR/decimal
    assert r"\+55[1-9][0-9]9[0-9]{8}" in js  # telefone estrito
    assert "Math.abs(novo-hoje)" in js  # fator: ciclo mais próximo
