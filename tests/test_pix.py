from boleto_checa.core.pix import analisar_pix, gerar_pix
from boleto_checa.core.verificar import verificar

PIX_ORGAO = gerar_pix(
    "12345678000195", "SECRETARIA DA FAZENDA", "BELO HORIZONTE", "987.65", "IPVA2027"
)
PIX_GOLPE = gerar_pix("52998224725", "JOAO DA SILVA", "SAO PAULO", "450.00", "IPVA2027")


def test_pix_orgao_valido():
    r = verificar(PIX_ORGAO, {"tributo": "ipva"})
    assert r.valido_estrutural and r.veredito == "pode_conferir"
    assert r.dados["tipo_chave"] == "CNPJ" and r.dados["crc_ok"]


def test_pix_golpe_cpf_ipva():
    r = verificar(PIX_GOLPE, {"tributo": "ipva"})
    assert r.veredito == "nao_pague" and r.risco >= 60
    codigos = {a.codigo for a in r.achados}
    assert "cpf_tributo" in codigos and "recebedor_nao_orgao" in codigos


def test_pix_adulterado_crc():
    adulterado = PIX_ORGAO.replace("987.65", "187.65")
    r = verificar(adulterado, {"tributo": "ipva"})
    assert not r.valido_estrutural and r.veredito == "nao_pague"
    assert any(a.codigo == "crc" for a in r.achados)


def test_pix_sem_valor_alerta():
    r = analisar_pix(gerar_pix("12345678000195", "PREFEITURA MUNICIPAL", "OURO PRETO"))
    assert any(a.codigo == "sem_valor" for a in r.achados)


def test_pix_chave_aleatoria_tributo():
    r = verificar(
        gerar_pix(
            "123e4567-e89b-12d3-a456-426614174000",
            "SECRETARIA DA FAZENDA",
            "BELO HORIZONTE",
            "100.00",
        ),
        {"tributo": "ipva"},
    )
    assert any(a.codigo == "evp_tributo" for a in r.achados)


def test_pix_cnpj_invalido():
    r = verificar(
        gerar_pix("12345678000196", "SECRETARIA DA FAZENDA", "BELO HORIZONTE", "100.00"),
        {"tributo": "ipva"},
    )
    assert any(a.codigo == "documento_invalido" for a in r.achados)


def test_pix_quebrado():
    assert analisar_pix("000201lixo").veredito == "nao_pague"
    assert analisar_pix("").veredito == "nao_pague"


def test_recebedor_esperado_divergente():
    r = verificar(PIX_ORGAO, {"tributo": "ipva", "recebedor_esperado": "PREFEITURA DE OURO PRETO"})
    assert r.veredito == "nao_pague"
