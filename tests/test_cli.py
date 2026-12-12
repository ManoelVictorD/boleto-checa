import subprocess
import sys


def _rodar(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "boleto_checa", *args], capture_output=True, text=True, timeout=20
    )


def test_exemplos_termina():
    r = _rodar("exemplos")
    assert r.returncode == 0 and "Guia IPVA" in r.stdout


def test_bancos_termina():
    r = _rodar("bancos")
    assert r.returncode == 0 and "Banco do Brasil" in r.stdout


def test_verificar_golpe_codigo_saida():
    exemplos = _rodar("exemplos").stdout
    pix_golpe = exemplos.split("Pix de golpe fictício (CPF cobrando IPVA): ")[1].strip()
    r = _rodar("verificar", pix_golpe, "--tributo", "ipva")
    assert r.returncode == 2 and "nao_pague" in r.stdout


def test_help_nao_sobe_servidor():
    r = _rodar("--help")
    assert r.returncode == 0 and "boleto-checa" in r.stdout
