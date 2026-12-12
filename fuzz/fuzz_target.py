"""Fuzzing (A46): verificar() nunca pode quebrar com entrada arbitrária."""

import sys

import atheris

sys.path.insert(0, "src")

from boleto_checa.core.verificar import verificar  # noqa: E402


def testar(dados: bytes) -> None:
    texto = dados.decode("utf-8", errors="ignore")[:2000]
    resultado = verificar(texto, {"tributo": "ipva", "valor_esperado": "10.00"})
    assert resultado.veredito in ("pode_conferir", "atencao", "nao_pague")
    assert 0 <= resultado.risco <= 100


if __name__ == "__main__":
    atheris.Setup(sys.argv, testar)
    atheris.Fuzz()
