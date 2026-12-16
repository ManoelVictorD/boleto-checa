"""Regressão design 16/12/2026: metade inferior vazia no desktop.

A demo abria com o resultado oculto e contadores zerados. Agora o
primeiro exemplo fictício (declarado) já vem conferido na abertura e
a largura útil do desktop aumentou (1080px -> 1240px).
"""

from pathlib import Path

DEMO = Path(__file__).resolve().parents[1] / "demo"


def test_exemplo_conferido_na_abertura():
    js = (DEMO / "app.js").read_text(encoding="utf-8")
    assert "dados.exemplos[0].codigo" in js
    assert "conferir();" in js.split("dados.exemplos[0].codigo")[1][:200]


def test_largura_desktop_aproveitada():
    css = (DEMO / "styles.css").read_text(encoding="utf-8")
    assert "max-width: 1240px" in css
