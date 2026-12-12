"""Boleto bancário (47 dígitos) e arrecadação/concessionária (48 dígitos).

Estrutura FEBRABAN. O ponto central contra golpe: dígito verificador válido
prova só que o código foi bem montado — golpista monta código válido com o
recebedor dele. Por isso o resultado sempre orienta conferir o recebedor.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from .bancos import BANCOS, SEGMENTOS_ARRECADACAO
from .digitos import mod10, mod11_arrecadacao, mod11_boleto
from .modelos import Achado, Campo, Resultado, fechar_veredito

BASE_FATOR_ANTIGO = date(1997, 10, 7)
BASE_FATOR_NOVO = date(2025, 2, 22)  # fator volta a 1000 nesta data (FEBRABAN)


def decodificar_fator(fator: int, referencia: date | None = None) -> date | None:
    """Converte o fator de vencimento em data.

    Desde 22/02/2025 o fator reiniciou em 1000, então o mesmo fator pode
    apontar para duas datas (ciclo antigo e ciclo novo). Escolhe a data do
    ciclo novo quando o fator >= 1000 e ela não está absurdamente longe da
    referência; boletos de IPVA/IPTU 2027 caem no ciclo novo.
    """
    if fator == 0:
        return None
    ref = referencia or date.today()
    novo = BASE_FATOR_NOVO + timedelta(days=fator - 1000) if fator >= 1000 else None
    antigo = BASE_FATOR_ANTIGO + timedelta(days=fator)
    if novo is not None and abs((novo - ref).days) <= abs((antigo - ref).days):
        return novo
    return antigo


def fator_para_data(vencimento: date) -> int:
    if vencimento >= BASE_FATOR_NOVO:
        return 1000 + (vencimento - BASE_FATOR_NOVO).days
    return (vencimento - BASE_FATOR_ANTIGO).days


def _reais(centavos: int) -> str:
    valor = Decimal(centavos) / Decimal(100)
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _exigir_codigo(digitos: str, tamanhos: tuple[int, ...], rotulo: str) -> None:
    if (
        not isinstance(digitos, str)
        or len(digitos) not in tamanhos
        or any(not ("0" <= c <= "9") for c in digitos)
    ):
        raise ValueError(f"{rotulo}: esperado {' ou '.join(map(str, tamanhos))} dígitos ASCII")


def analisar_boleto_bancario(digitos: str, referencia: date | None = None) -> Resultado:
    """Linha digitável de 47 dígitos ou código de barras de 44."""
    _exigir_codigo(digitos, (44, 47), "boleto bancário")
    if len(digitos) == 44:
        barras = digitos
        campo_livre = barras[19:44]
        c1 = barras[0:4] + campo_livre[0:5]
        c2 = campo_livre[5:15]
        c3 = campo_livre[15:25]
        linha = (
            c1
            + str(mod10(c1))
            + c2
            + str(mod10(c2))
            + c3
            + str(mod10(c3))
            + barras[4]
            + barras[5:19]
        )
    else:
        linha = digitos
        campo_livre = linha[4:9] + linha[10:20] + linha[21:31]
        barras = linha[0:4] + linha[32] + linha[33:47] + campo_livre

    banco, moeda = barras[0:3], barras[3]
    dv_geral = int(barras[4])
    fator = int(barras[5:9])
    centavos = int(barras[9:19])
    vencimento = decodificar_fator(fator, referencia)

    achados: list[Achado] = []
    campos_ok = True
    for nome, campo, dv in (
        ("1º bloco", linha[0:9], linha[9]),
        ("2º bloco", linha[10:20], linha[20]),
        ("3º bloco", linha[21:31], linha[31]),
    ):
        esperado = mod10(campo)
        if esperado != int(dv):
            campos_ok = False
            achados.append(
                Achado(
                    "dv_bloco",
                    "perigo",
                    f"O dígito de conferência do {nome} não fecha",
                    "Alguém alterou ou digitou errado um número deste bloco. "
                    "Boleto legítimo nunca tem esse erro — não pague e peça a guia de novo "
                    "no canal oficial.",
                    45,
                )
            )
    dv_esperado = mod11_boleto(barras[0:4] + barras[5:44])
    geral_ok = dv_esperado == dv_geral
    if not geral_ok:
        achados.append(
            Achado(
                "dv_geral",
                "perigo",
                "O dígito verificador geral não fecha",
                "O código foi adulterado ou montado errado. Não pague.",
                50,
            )
        )
    if campos_ok and geral_ok:
        achados.append(
            Achado(
                "dv_ok",
                "ok",
                "Todos os dígitos verificadores fecham",
                "Isso prova que o código foi bem montado — mas NÃO prova que o dinheiro "
                "vai para o órgão certo. Golpista também monta código com dígito certo; "
                "o que denuncia o golpe é o nome de quem recebe.",
                0,
            )
        )
    if moeda != "9":
        achados.append(
            Achado(
                "moeda",
                "perigo",
                "Moeda diferente de real",
                f"O código de moeda é {moeda} (o real é 9). Boleto brasileiro legítimo usa 9.",
                40,
            )
        )
    nome_banco = BANCOS.get(banco)
    if nome_banco is None:
        achados.append(
            Achado(
                "banco_desconhecido",
                "atencao",
                f"Banco emissor {banco} fora da lista conhecida",
                "Pode ser banco pequeno legítimo, mas para IPVA/IPTU o esperado é banco "
                "conhecido ou arrecadação do órgão. Confira o recebedor com atenção redobrada.",
                20,
            )
        )
    if centavos == 0:
        achados.append(
            Achado(
                "valor_aberto",
                "atencao",
                "Valor em aberto (R$ 0,00 no código)",
                "Quem paga digita o valor. Em guia de IPVA/IPTU o valor vem fechado; "
                "valor aberto é sinal clássico de golpe.",
                30,
            )
        )
    ref = referencia or date.today()
    if vencimento is not None and vencimento < ref - timedelta(days=180):
        achados.append(
            Achado(
                "vencido_antigo",
                "atencao",
                "Vencimento muito antigo",
                f"O vencimento é {vencimento.strftime('%d/%m/%Y')}. Guia de tributo do ano "
                "não vence há tanto tempo — pode ser código reaproveitado.",
                15,
            )
        )

    campos = [
        Campo("Banco emissor", f"{banco} — {nome_banco or 'não identificado'}"),
        Campo("Moeda", "Real (9)" if moeda == "9" else moeda),
        Campo(
            "Vencimento",
            vencimento.strftime("%d/%m/%Y") if vencimento else "sem vencimento",
            f"fator {fator}",
        ),
        Campo("Valor", _reais(centavos)),
        Campo("Código de barras", barras),
        Campo("Linha digitável", linha),
    ]
    resultado = Resultado(
        tipo="boleto_bancario",
        valido_estrutural=campos_ok and geral_ok and moeda == "9",
        veredito="",
        risco=0,
        resumo="",
        campos=campos,
        achados=achados,
        dados={
            "banco": banco,
            "nome_banco": nome_banco,
            "valor_centavos": centavos,
            "vencimento": vencimento.isoformat() if vencimento else None,
            "codigo_barras": barras,
            "linha_digitavel": linha,
        },
    )
    return fechar_veredito(resultado)


def analisar_arrecadacao(digitos: str, referencia: date | None = None) -> Resultado:
    """Guia de arrecadação (48 dígitos na linha, 44 no código de barras, começa com 8)."""
    _exigir_codigo(digitos, (44, 48), "arrecadação")
    if len(digitos) == 48:
        blocos = [(digitos[i : i + 11], digitos[i + 11]) for i in range(0, 48, 12)]
        barras = "".join(b for b, _ in blocos)
    else:
        barras = digitos
        blocos = []
    segmento, tipo_valor, dv_geral = barras[1], barras[2], int(barras[3])
    centavos = int(barras[4:15])
    empresa = barras[15:19]
    usa_mod10 = tipo_valor in ("6", "7")
    achados: list[Achado] = []
    blocos_ok = True
    for i, (bloco, dv) in enumerate(blocos, start=1):
        esperado = mod10(bloco) if usa_mod10 else mod11_arrecadacao(bloco)
        if esperado != int(dv):
            blocos_ok = False
            achados.append(
                Achado(
                    "dv_bloco",
                    "perigo",
                    f"O dígito de conferência do bloco {i} não fecha",
                    "Número alterado ou digitado errado. Guia legítima nunca tem esse erro.",
                    45,
                )
            )
    sem_dv = barras[0:3] + barras[4:44]
    dv_esperado = mod10(sem_dv) if usa_mod10 else mod11_arrecadacao(sem_dv)
    geral_ok = dv_esperado == dv_geral
    if not geral_ok:
        achados.append(
            Achado(
                "dv_geral",
                "perigo",
                "O dígito verificador geral não fecha",
                "O código foi adulterado ou montado errado. Não pague.",
                50,
            )
        )
    if blocos_ok and geral_ok:
        achados.append(
            Achado(
                "dv_ok",
                "ok",
                "Todos os dígitos verificadores fecham",
                "Estrutura correta de guia de arrecadação. Ainda assim, confira quem "
                "recebe na tela do banco — dígito certo não garante recebedor certo.",
                0,
            )
        )
    if tipo_valor not in ("6", "7", "8", "9"):
        achados.append(
            Achado(
                "tipo_valor",
                "perigo",
                "Tipo de valor inválido",
                f"O identificador de valor é {tipo_valor}; o válido é 6, 7, 8 ou 9.",
                40,
            )
        )
    if tipo_valor in ("7", "9"):
        achados.append(
            Achado(
                "valor_referencia",
                "atencao",
                "Valor de referência (não é o valor final)",
                "Neste tipo de guia o número no código não é o valor a pagar — confira "
                "o valor na tela do banco com o documento oficial.",
                15,
            )
        )
    if centavos == 0:
        achados.append(
            Achado(
                "valor_aberto",
                "atencao",
                "Valor zerado no código",
                "Guia de IPVA/IPTU traz o valor fechado. Valor zerado é sinal de alerta.",
                30,
            )
        )
    if barras[0] != "8":
        achados.append(
            Achado(
                "produto",
                "perigo",
                "Código não é de arrecadação",
                "Guia de arrecadação começa com 8 no código de barras.",
                45,
            )
        )
    nome_segmento = SEGMENTOS_ARRECADACAO.get(segmento, "Segmento desconhecido")
    if segmento not in SEGMENTOS_ARRECADACAO:
        achados.append(
            Achado(
                "segmento",
                "perigo",
                "Segmento de arrecadação desconhecido",
                f"O segmento {segmento} não existe na tabela oficial.",
                40,
            )
        )
    campos = [
        Campo("Tipo", "Guia de arrecadação (órgão/concessionária)"),
        Campo("Segmento", f"{segmento} — {nome_segmento}"),
        Campo("Valor", _reais(centavos)),
        Campo("Código do órgão/empresa", empresa),
        Campo("Código de barras", barras),
    ]
    resultado = Resultado(
        tipo="arrecadacao",
        valido_estrutural=barras[0] == "8"
        and blocos_ok
        and geral_ok
        and segmento in SEGMENTOS_ARRECADACAO
        and tipo_valor in ("6", "7", "8", "9"),
        veredito="",
        risco=0,
        resumo="",
        campos=campos,
        achados=achados,
        dados={
            "segmento": segmento,
            "nome_segmento": nome_segmento,
            "valor_centavos": centavos,
            "empresa": empresa,
            "codigo_barras": barras,
        },
    )
    return fechar_veredito(resultado)


def _validar_centavos(centavos: int, maximo: int) -> None:
    if isinstance(centavos, bool) or not isinstance(centavos, int):
        raise ValueError("centavos deve ser inteiro")
    if not 0 <= centavos <= maximo:
        raise ValueError(f"centavos fora da faixa 0..{maximo}")


def _validar_campo_livre(campo_livre: str) -> str:
    if (
        not isinstance(campo_livre, str)
        or len(campo_livre) != 25
        or any(not ("0" <= c <= "9") for c in campo_livre)
    ):
        raise ValueError("campo livre deve ter exatamente 25 dígitos ASCII")
    return campo_livre


def gerar_linha_digitavel(banco: str, vencimento: date, centavos: int, campo_livre: str) -> str:
    """Monta uma linha digitável válida (exemplos e testes).

    Levanta ValueError para entrada que geraria código malformado (banco
    fora de 3 dígitos, centavos fora da faixa, vencimento cujo fator não
    cabe em 4 casas, campo livre != 25 dígitos).
    """
    if not isinstance(banco, str) or len(banco) != 3 or not banco.isascii() or not banco.isdigit():
        raise ValueError("banco deve ter exatamente 3 dígitos")
    if not isinstance(vencimento, date):
        raise ValueError("vencimento deve ser uma data")
    _validar_centavos(centavos, 9_999_999_999)
    campo_livre = _validar_campo_livre(campo_livre)
    fator_num = fator_para_data(vencimento)
    if not 0 <= fator_num <= 9999:
        raise ValueError("vencimento fora da faixa do fator FEBRABAN (0..9999)")
    fator = f"{fator_num:04d}"
    valor = f"{centavos:010d}"
    sem_dv = banco + "9" + fator + valor + campo_livre
    dv = mod11_boleto(sem_dv)
    barras = banco + "9" + str(dv) + fator + valor + campo_livre
    c1 = barras[0:4] + campo_livre[0:5]
    c2, c3 = campo_livre[5:15], campo_livre[15:25]
    return c1 + str(mod10(c1)) + c2 + str(mod10(c2)) + c3 + str(mod10(c3)) + str(dv) + fator + valor


def gerar_arrecadacao(
    segmento: str, centavos: int, empresa: str, campo_livre: str, tipo_valor: str = "6"
) -> str:
    """Monta uma linha de arrecadação de 48 dígitos válida (exemplos e testes).

    Levanta ValueError para segmento/tipo inexistente, empresa fora de 4
    dígitos, centavos fora da faixa ou campo livre != 25 dígitos.
    """
    if segmento not in SEGMENTOS_ARRECADACAO:
        raise ValueError(f"segmento de arrecadação inexistente: {segmento!r}")
    if tipo_valor not in ("6", "7", "8", "9"):
        raise ValueError("tipo_valor deve ser 6, 7, 8 ou 9")
    if (
        not isinstance(empresa, str)
        or len(empresa) != 4
        or any(not ("0" <= c <= "9") for c in empresa)
    ):
        raise ValueError("empresa/órgão deve ter exatamente 4 dígitos")
    _validar_centavos(centavos, 99_999_999_999)
    campo_livre = _validar_campo_livre(campo_livre)
    sem_dv = "8" + segmento + tipo_valor + f"{centavos:011d}" + empresa + campo_livre
    dv = mod10(sem_dv) if tipo_valor in ("6", "7") else mod11_arrecadacao(sem_dv)
    barras = "8" + segmento + tipo_valor + str(dv) + sem_dv[3:]
    linha = ""
    for i in range(0, 44, 11):
        bloco = barras[i : i + 11]
        linha += bloco + str(mod10(bloco) if tipo_valor in ("6", "7") else mod11_arrecadacao(bloco))
    return linha
