"""Elevação onda 11 (16/12/2026): guarda anti-innerHTML dinâmico no demo,
anti-monolito de UI (>800 linhas) e frescor de dados (A87/A88/A89).
Pausa de design 10:26: nenhum arquivo de interface alterado nesta onda."""

import json
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
UI = [RAIZ / "demo" / "app.js", RAIZ / "demo" / "index.html"]


def test_sem_innerhtml_dinamico_no_demo():
    for arquivo in UI:
        codigo = arquivo.read_text()
        assert not re.search(r"\.(innerHTML|outerHTML)\s*\+?=", codigo), arquivo
        assert "document.write" not in codigo, arquivo
        assert "dangerouslySetInnerHTML" not in codigo, arquivo


def test_sem_monolito_de_ui():
    for arquivo in UI:
        linhas = arquivo.read_text().count("\n") + 1
        assert linhas <= 800, f"{arquivo}: {linhas} linhas"


def test_frescor_sem_dataset_real_embarcado():
    # Sem dataset real: demo é exemplo e a tabela de bancos é código
    # versionado (FEBRABAN). Premissa travada: se surgir data/, revisar.
    assert not (RAIZ / "data").exists()
    demo = json.loads((RAIZ / "demo" / "demo-data.json").read_text())
    assert demo


def test_mod11_boleto_valor_exato():
    # Mutante sobrevivente na elevação onda 11 (dv + 1 fora de 0/10/11):
    # a suíte só exigia faixa 1-9. Valor exato conhecido trava a regra.
    from boleto_checa.core.digitos import mod11_boleto

    assert mod11_boleto("1234567890123456789012345678901234567890123") == 5
    assert mod11_boleto("00193373700000001000500940144816060680935031") == 5
