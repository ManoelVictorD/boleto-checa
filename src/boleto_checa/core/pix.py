"""Pix copia e cola (BR Code / EMV): leitura campo a campo + CRC16.

O golpe clássico de IPVA/IPTU falso troca a chave Pix mantendo o visual da
guia. Aqui a chave, o recebedor e o CRC são expostos em linguagem simples.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from .bancos import TERMOS_ORGAO_PUBLICO
from .digitos import cnpj_valido, cpf_valido, crc16_ccitt, formatar_cnpj, somente_digitos
from .modelos import Achado, Campo, Resultado, fechar_veredito

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _ler_tlv(texto: str) -> dict[str, str] | None:
    campos: dict[str, str] = {}
    i = 0
    while i < len(texto):
        if (
            i + 4 > len(texto)
            or not texto[i : i + 2].isdigit()
            or not texto[i + 2 : i + 4].isdigit()
        ):
            return None
        tag, tamanho = texto[i : i + 2], int(texto[i + 2 : i + 4])
        valor = texto[i + 4 : i + 4 + tamanho]
        if len(valor) != tamanho:
            return None
        campos[tag] = valor
        i += 4 + tamanho
    return campos if i == len(texto) else None


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def classificar_chave(chave: str) -> tuple[str, bool]:
    """Devolve (tipo, documento_valido) da chave Pix."""
    digitos = somente_digitos(chave)
    if _UUID_RE.match(chave):
        return "aleatória (EVP)", True
    if _EMAIL_RE.match(chave):
        return "e-mail", True
    if chave.startswith("+") and 12 <= len(digitos) <= 13:
        return "telefone", True
    if len(digitos) == 14 and digitos == chave:
        return "CNPJ", cnpj_valido(chave)
    if len(digitos) == 11 and digitos == chave:
        return "CPF", cpf_valido(chave)
    return "desconhecida", False


def analisar_pix(codigo: str, contexto: dict | None = None) -> Resultado:
    contexto = contexto or {}
    texto = codigo.strip()
    achados: list[Achado] = []
    campos = _ler_tlv(texto)
    if campos is None or "00" not in campos:
        resultado = Resultado(
            tipo="pix",
            valido_estrutural=False,
            veredito="",
            risco=0,
            resumo="",
            achados=[
                Achado(
                    "formato",
                    "perigo",
                    "Este texto não é um Pix copia e cola válido",
                    "A estrutura do código está quebrada. Não pague; gere o código "
                    "de novo no canal oficial do órgão.",
                    60,
                )
            ],
        )
        return fechar_veredito(resultado)

    crc_informado = campos.get("63", "")
    crc_ok = bool(crc_informado) and texto[-4:].upper() == crc16_ccitt(texto[:-4])
    if not crc_ok:
        achados.append(
            Achado(
                "crc",
                "perigo",
                "O código de conferência (CRC) não fecha",
                "Alguém alterou o código depois que ele foi gerado — é exatamente o que "
                "acontece quando trocam a chave Pix de uma guia verdadeira. Não pague.",
                55,
            )
        )
    conta = _ler_tlv(campos.get("26", "")) or {}
    gui = conta.get("00", "")
    chave = conta.get("01", "")
    url_dinamica = conta.get("25", "")
    if gui.lower() != "br.gov.bcb.pix":
        achados.append(
            Achado(
                "gui",
                "perigo",
                "Identificador Pix incorreto",
                f"O código deveria trazer br.gov.bcb.pix e traz '{gui or 'nada'}'.",
                45,
            )
        )
    nome = campos.get("59", "")
    cidade = campos.get("60", "")
    valor_txt = campos.get("54", "")
    txid = (_ler_tlv(campos.get("62", "")) or {}).get("05", "")
    tipo_chave, doc_ok = classificar_chave(chave) if chave else ("ausente", False)

    if url_dinamica and not chave:
        achados.append(
            Achado(
                "dinamico",
                "atencao",
                "Pix dinâmico (cobrança via endereço externo)",
                "O recebedor só aparece depois que o banco consulta o endereço do código. "
                "Confira nome e CNPJ na tela de confirmação antes de concluir.",
                15,
            )
        )
    if chave and tipo_chave == "desconhecida":
        achados.append(
            Achado(
                "chave_estranha",
                "perigo",
                "Chave Pix em formato estranho",
                "A chave não é CPF, CNPJ, e-mail, telefone nem chave aleatória válida.",
                40,
            )
        )
    if chave and tipo_chave in ("CPF", "CNPJ") and not doc_ok:
        achados.append(
            Achado(
                "documento_invalido",
                "perigo",
                f"O {tipo_chave} da chave não é válido",
                "Os dígitos de conferência do documento não fecham — chave montada à mão.",
                45,
            )
        )
    tributo = str(contexto.get("tributo", "")).lower()
    if tributo in ("ipva", "iptu"):
        if tipo_chave == "CPF":
            achados.append(
                Achado(
                    "cpf_tributo",
                    "perigo",
                    "Tributo cobrado em chave CPF de pessoa física",
                    f"{tributo.upper()} é pago ao Estado/prefeitura, nunca a uma pessoa. "
                    "Chave CPF aqui é golpe quase certo.",
                    55,
                )
            )
        elif tipo_chave == "aleatória (EVP)":
            achados.append(
                Achado(
                    "evp_tributo",
                    "atencao",
                    "Chave aleatória para tributo",
                    "Órgãos públicos costumam cobrar com chave CNPJ identificável. "
                    "Confira o recebedor na tela do banco: tem que ser o órgão.",
                    25,
                )
            )
        nome_norm = _sem_acento(nome).upper()
        if nome and not any(t in nome_norm for t in TERMOS_ORGAO_PUBLICO):
            achados.append(
                Achado(
                    "recebedor_nao_orgao",
                    "perigo",
                    "O recebedor não parece ser um órgão público",
                    f"Quem recebe é '{nome}'. Para {tributo.upper()}, o esperado é "
                    "prefeitura, secretaria da fazenda, Detran ou similar.",
                    45,
                )
            )
    valor: Decimal | None = None
    if valor_txt:
        try:
            valor = Decimal(valor_txt)
        except InvalidOperation:
            achados.append(
                Achado(
                    "valor_invalido",
                    "perigo",
                    "Valor ilegível no código",
                    "O campo de valor não é um número válido.",
                    40,
                )
            )
    else:
        achados.append(
            Achado(
                "sem_valor",
                "atencao",
                "Código sem valor fechado",
                "Você digita quanto paga. Guia de tributo traz o valor fechado.",
                20,
            )
        )
    if campos.get("53") not in (None, "986"):
        achados.append(
            Achado(
                "moeda",
                "perigo",
                "Moeda diferente de real",
                "O código de moeda do Pix brasileiro é 986.",
                40,
            )
        )
    if campos.get("58") not in (None, "BR"):
        achados.append(
            Achado(
                "pais",
                "atencao",
                "País diferente de BR",
                "Código Pix brasileiro traz o país BR.",
                15,
            )
        )
    if crc_ok and gui.lower() == "br.gov.bcb.pix":
        achados.append(
            Achado(
                "crc_ok",
                "ok",
                "CRC e estrutura do Pix fecham",
                "O código não foi alterado depois de gerado. Isso não garante que a "
                "chave é do órgão — confira o recebedor abaixo.",
                0,
            )
        )

    chave_exibicao = formatar_cnpj(chave) if tipo_chave == "CNPJ" else (chave or url_dinamica)
    lista_campos = [
        Campo("Recebedor", nome or "(não informado)"),
        Campo("Cidade do recebedor", cidade or "(não informada)"),
        Campo("Chave Pix", chave_exibicao or "(dinâmico)", f"tipo: {tipo_chave}"),
        Campo(
            "Valor",
            f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            if valor is not None
            else "em aberto",
        ),
        Campo("Identificador (txid)", txid or "(sem txid)"),
        Campo("CRC de conferência", "fecha" if crc_ok else "NÃO fecha"),
    ]
    resultado = Resultado(
        tipo="pix",
        valido_estrutural=crc_ok and gui.lower() == "br.gov.bcb.pix",
        veredito="",
        risco=0,
        resumo="",
        campos=lista_campos,
        achados=achados,
        dados={
            "recebedor": nome,
            "cidade": cidade,
            "chave": chave,
            "tipo_chave": tipo_chave,
            "valor": str(valor) if valor is not None else None,
            "txid": txid,
            "crc_ok": crc_ok,
            "dinamico": bool(url_dinamica),
        },
    )
    return fechar_veredito(resultado)


def _tlv(tag: str, valor: str) -> str:
    return f"{tag}{len(valor):02d}{valor}"


def gerar_pix(
    chave: str, nome: str, cidade: str, valor: str | None = None, txid: str = "***"
) -> str:
    """Monta um Pix copia e cola válido (exemplos e testes)."""
    conta = _tlv("00", "br.gov.bcb.pix") + _tlv("01", chave)
    partes = [_tlv("00", "01"), _tlv("26", conta), _tlv("52", "0000"), _tlv("53", "986")]
    if valor:
        partes.append(_tlv("54", valor))
    partes += [
        _tlv("58", "BR"),
        _tlv("59", nome[:25]),
        _tlv("60", cidade[:15]),
        _tlv("62", _tlv("05", txid)),
    ]
    corpo = "".join(partes) + "6304"
    return corpo + crc16_ccitt(corpo)
