"""Estados da UI (A95): carregando/vazio/erro reais e testados.

Contrato sobre os arquivos reais da interface: o estado inicial
(exemplos e primeiro resultado) nasce pré-renderizado no HTML
(CLS AUD-04, 20/12/2026 — skeleton removido deslocava o conteúdo),
o estado vazio orienta a próxima ação e o erro é anunciado com
recuperação — nunca tela em branco.
"""

import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
HTML = (RAIZ / "demo/index.html").read_text(encoding="utf-8")
JS = (RAIZ / "demo/app.js").read_text(encoding="utf-8")
CSS = (RAIZ / "demo/styles.css").read_text(encoding="utf-8")


def test_sem_skeleton_inicial_que_desloca_o_conteudo():
    # CLS AUD-04 (20/12/2026): skeleton removido + resultado expandido
    # após a pintura deslocava guia/explicação (CLS local 0,272 desktop).
    assert 'id="estado-carregando"' not in HTML


def test_cls_aud04_estado_inicial_pre_renderizado():
    assert HTML.count("data-exemplo=") == 6
    assert '<div id="resultado" class="resultado">' in HTML
    assert "Guia de arrecadação" in HTML
    assert '<strong id="contador-total">1</strong>' in HTML
    assert 'style="' not in HTML  # CSP style-src 'self' bloqueia inline
    # JS liga os botões pré-renderizados sem duplicar e só confere na
    # abertura se o resultado não veio pré-renderizado.
    assert "data-exemplo" in JS and 'el("resultado").hidden' in JS


def test_estado_vazio_orienta_proxima_acao():
    # Conferir sem código: resultado vazio explica o que colar.
    assert "Nenhum código válido foi informado" in JS
    assert "Cole a linha digitável" in JS


def test_estado_erro_anunciado_com_recuperacao():
    # Código inválido: veredito de erro com caminho de recuperação.
    assert "Não pague este código" in JS
    assert "site ou no aplicativo oficial" in JS
