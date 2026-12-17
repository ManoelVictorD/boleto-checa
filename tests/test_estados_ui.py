"""Estados da UI (A95): carregando/vazio/erro reais e testados.

Contrato sobre os arquivos reais da interface: o skeleton de
carregando nasce no HTML (role=status, aria-busy, altura reservada),
o script o remove ao montar, o estado vazio orienta a próxima ação e
o erro é anunciado com recuperação — nunca tela em branco.
"""

import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
HTML = (RAIZ / "demo/index.html").read_text(encoding="utf-8")
JS = (RAIZ / "demo/app.js").read_text(encoding="utf-8")
CSS = (RAIZ / "demo/styles.css").read_text(encoding="utf-8")


def test_estado_carregando_skeleton_acessivel_e_removido_ao_montar():
    assert 'id="estado-carregando"' in HTML
    assert 'role="status"' in HTML and 'aria-busy="true"' in HTML
    assert "Carregando" in HTML
    assert ".estado-carregando" in CSS and "prefers-reduced-motion" in CSS
    assert "estado-carregando" in JS and "remove()" in JS


def test_estado_vazio_orienta_proxima_acao():
    # Conferir sem código: resultado vazio explica o que colar.
    assert "Nenhum código válido foi informado" in JS
    assert "Cole a linha digitável" in JS


def test_estado_erro_anunciado_com_recuperacao():
    # Código inválido: veredito de erro com caminho de recuperação.
    assert "Não pague este código" in JS
    assert "site ou no aplicativo oficial" in JS
