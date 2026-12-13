"""Pix copia e cola (BR Code / EMV): leitura campo a campo + CRC16.

O golpe clássico de IPVA/IPTU falso troca a chave Pix mantendo o visual da
guia. Aqui a chave, o recebedor e o CRC são expostos em linguagem simples.

Parser estrito (anti parser-diferencial): tag TLV duplicada, campo depois
do CRC (63), CRC fora do fim ou com tamanho != 4, campo obrigatório do
BR Code ausente e valor fora do formato ``1234.56`` são estrutura inválida
— nunca "pode_conferir". Banco que lê a primeira tag e conferente que lê a
última é exatamente o golpe que esta ferramenta existe para pegar.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

from .bancos import TERMOS_ORGAO_PUBLICO
from .digitos import cnpj_valido, cpf_valido, crc16_ccitt, formatar_cnpj, somente_digitos
from .modelos import Achado, Campo, Resultado, fechar_veredito

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Chave telefone Pix: +55 + DDD (1º dígito != 0) + celular 9XXXXXXXX.
_TELEFONE_RE = re.compile(r"^\+55[1-9][0-9]9[0-9]{8}$")
# Valor BR Code: decimal com ponto e exatamente 2 casas, sem sinal/expoente.
_VALOR_RE = re.compile(r"^[0-9]{1,12}\.[0-9]{2}$")
_VALOR_MAX = Decimal("999999999.99")
_TXID_RE = re.compile(r"^(\*\*\*|[A-Za-z0-9]{1,25})$")


def _ascii_digitos(texto: str) -> bool:
    return bool(texto) and all("0" <= c <= "9" for c in texto)


def _ler_tlv(texto: str) -> dict[str, str] | None:
    """Lê TLV EMV rejeitando duplicata e CRC (63) fora do lugar.

    Retorna None para: tag/tamanho não-ASCII, tamanho que estoura o texto,
    tag repetida, tag 63 com tamanho != 4 ou qualquer campo depois do 63.
    """
    campos: dict[str, str] = {}
    i = 0
    while i < len(texto):
        if i + 4 > len(texto):
            return None
        tag, tam_txt = texto[i : i + 2], texto[i + 2 : i + 4]
        if not _ascii_digitos(tag) or not _ascii_digitos(tam_txt):
            return None
        tamanho = int(tam_txt)
        valor = texto[i + 4 : i + 4 + tamanho]
        if len(valor) != tamanho:
            return None
        if tag in campos:  # duplicada: parser diferencial — inválido
            return None
        if tag == "63" and (tamanho != 4 or i + 4 + tamanho != len(texto)):
            return None
        campos[tag] = valor
        i += 4 + tamanho
    return campos if i == len(texto) else None


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def classificar_chave(chave: str) -> tuple[str, bool]:
    """Devolve (tipo, documento_valido) da chave Pix."""
    if not isinstance(chave, str) or not chave:
        return "desconhecida", False
    digitos = somente_digitos(chave)
    if _UUID_RE.match(chave):
        return "aleatória (EVP)", True
    if _EMAIL_RE.match(chave) and len(chave) <= 77 and ".." not in chave:
        return "e-mail", True
    if _TELEFONE_RE.match(chave):
        return "telefone", True
    if len(digitos) == 14 and digitos == chave:
        return "CNPJ", cnpj_valido(chave)
    if len(digitos) == 11 and digitos == chave:
        return "CPF", cpf_valido(chave)
    return "desconhecida", False


def _url_dinamica_hostil(url: str) -> str | None:
    """Motivo se o endereço do Pix dinâmico é hostil (auditoria 13/12).

    BR Code dinâmico é https implícito (sem esquema) num domínio do
    recebedor/PSP. http://, usuário/senha antes do @ (o host real é o que
    vem depois), IP literal, localhost/rede interna e host sem domínio
    não são endereço de cobrança legítimo — o banco consultaria um
    servidor qualquer e o recebedor só apareceria depois.
    """
    resto = url
    if "://" in url:
        esquema, resto = url.split("://", 1)
        if esquema.lower() != "https":
            return f"o endereço usa {esquema.lower()}:// em vez de https"
    autoridade = re.split(r"[/?#]", resto, maxsplit=1)[0]
    if "@" in autoridade:
        return "o endereço traz usuário/senha antes do @ (o site real é o que vem depois)"
    host = autoridade
    if host.startswith("["):
        return "o endereço é um IP literal, não um domínio"
    if ":" in host:
        host, _, porta = host.rpartition(":")
        if not porta.isdigit() or int(porta) != 443:
            return "o endereço usa porta fora do padrão https (443)"
    host = host.lower().rstrip(".")
    if not host or "." not in host:
        return "o endereço não traz um domínio completo"
    if re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,3}){3}", host) or re.fullmatch(
        r"0[xX][0-9a-fA-F]+", host
    ):
        return "o endereço é um IP literal, não um domínio"
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home")):
        return "o endereço aponta para rede interna/localhost"
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", host):
        return "o domínio do endereço tem formato estranho"
    return None


def _achado_obrigatorio(campo: str, detalhe: str) -> Achado:
    return Achado(
        "campo_obrigatorio",
        "perigo",
        f"Campo obrigatório do Pix ausente ou inválido: {campo}",
        detalhe + " Pix legítimo de banco/órgão sempre traz esse campo. Não pague.",
        45,
    )


def analisar_pix(codigo: str, contexto: dict | None = None) -> Resultado:
    contexto = contexto if isinstance(contexto, dict) else {}
    texto = codigo.strip() if isinstance(codigo, str) else ""
    achados: list[Achado] = []
    campos = _ler_tlv(texto) if texto else None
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
                    "A estrutura do código está quebrada (ou há campo repetido, "
                    "truque para o banco ler um recebedor e você ver outro). "
                    "Não pague; gere o código de novo no canal oficial do órgão.",
                    60,
                )
            ],
        )
        return fechar_veredito(resultado)

    crc_informado = campos.get("63", "")
    crc_ok = (
        len(crc_informado) == 4
        and texto[-8:-4] == "6304"
        and texto[-4:].upper() == crc16_ccitt(texto[:-4])
    )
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
    # Campos obrigatórios do BR Code (Manual BCB): 00="01", 26 (GUI + chave
    # ou URL dinâmica), 52, 53=986, 58=BR, 59 (nome), 60 (cidade), 63 (CRC).
    obrigatorios_ok = True
    if campos.get("00") != "01":
        obrigatorios_ok = False
        achados.append(_achado_obrigatorio("formato (00)", "O campo 00 deveria ser '01'."))
    conta_bruta = campos.get("26")
    conta = _ler_tlv(conta_bruta) if conta_bruta else None
    if conta is None:
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio("conta do recebedor (26)", "Falta a conta Pix do recebedor.")
        )
        conta = {}
    gui = conta.get("00", "")
    chave = conta.get("01", "")
    url_dinamica = conta.get("25", "")
    if gui.lower() != "br.gov.bcb.pix":
        obrigatorios_ok = False
        achados.append(
            Achado(
                "gui",
                "perigo",
                "Identificador Pix incorreto",
                f"O código deveria trazer br.gov.bcb.pix e traz '{gui or 'nada'}'.",
                45,
            )
        )
    if not chave and not url_dinamica:
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio(
                "chave Pix (26/01)", "O código não diz para qual chave o dinheiro vai."
            )
        )
    if chave and url_dinamica:
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio(
                "chave e endereço dinâmico ao mesmo tempo (26/01 + 26/25)",
                "Pix legítimo traz chave OU endereço de cobrança, nunca os dois.",
            )
        )
    if url_dinamica and not re.match(r"^[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+$", url_dinamica):
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio(
                "endereço dinâmico (26/25)", "O endereço traz caracteres inválidos."
            )
        )
    categoria = campos.get("52", "")
    if len(categoria) != 4 or not _ascii_digitos(categoria):
        obrigatorios_ok = False
        achados.append(_achado_obrigatorio("categoria (52)", "Falta a categoria do recebedor."))
    if campos.get("53") != "986":
        obrigatorios_ok = False
        achados.append(_achado_obrigatorio("moeda (53)", "A moeda do Pix brasileiro é 986 (real)."))
    if campos.get("58") != "BR":
        obrigatorios_ok = False
        achados.append(_achado_obrigatorio("país (58)", "O país do Pix brasileiro é BR."))
    nome = campos.get("59", "")
    cidade = campos.get("60", "")
    if not nome.strip():
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio("nome do recebedor (59)", "O código não diz quem recebe.")
        )
    if not cidade.strip():
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio("cidade do recebedor (60)", "Falta a cidade do recebedor.")
        )
    if len(nome) > 25 or len(cidade) > 15:
        achados.append(
            Achado(
                "nome_longo",
                "atencao",
                "Nome/cidade do recebedor acima do tamanho do padrão Pix",
                "O padrão limita nome a 25 e cidade a 15 caracteres; banco pode "
                "mostrar cortado e esconder parte do nome.",
                15,
            )
        )
    valor_txt = campos.get("54", "")
    adicional_bruto = campos.get("62")
    adicional = _ler_tlv(adicional_bruto) if adicional_bruto else {}
    if adicional_bruto and adicional is None:
        obrigatorios_ok = False
        achados.append(
            _achado_obrigatorio("dados adicionais (62)", "O campo 62 está quebrado ou repetido.")
        )
        adicional = {}
    txid = (adicional or {}).get("05", "")
    if txid and not _TXID_RE.match(txid):
        achados.append(
            Achado(
                "txid_estranho",
                "atencao",
                "Identificador (txid) fora do padrão",
                "Txid legítimo usa só letras e números (até 25) ou '***'.",
                15,
            )
        )
    tipo_chave, doc_ok = classificar_chave(chave) if chave else ("ausente", False)

    if url_dinamica and not chave:
        motivo_hostil = _url_dinamica_hostil(url_dinamica)
        if motivo_hostil:
            achados.append(
                Achado(
                    "dinamico_hostil",
                    "perigo",
                    "Endereço do Pix dinâmico é hostil",
                    f"Não pague: {motivo_hostil}. Cobrança dinâmica legítima mora "
                    "num domínio https do recebedor ou do banco dele — endereço "
                    "assim é montado para o recebedor real só aparecer depois.",
                    45,
                )
            )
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
    tributo = str(contexto.get("tributo", "")).strip().lower()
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
        elif tipo_chave in ("e-mail", "telefone"):
            # Auditoria 13/12: nome de órgão é texto livre do golpista;
            # chave pessoal (e-mail/telefone) para tributo é o mesmo
            # golpe do CPF — órgão cobra em CNPJ identificável.
            achados.append(
                Achado(
                    "chave_pessoal_tributo",
                    "perigo",
                    f"Tributo cobrado em chave {tipo_chave} pessoal",
                    f"{tributo.upper()} é pago ao Estado/prefeitura, nunca a uma "
                    f"pessoa. Chave {tipo_chave} aqui é golpe quase certo, mesmo "
                    "com nome de órgão escrito no código — o nome é texto livre "
                    "de quem montou o Pix.",
                    55,
                )
            )
        elif (
            tipo_chave == "CNPJ"
            and doc_ok
            and not str(contexto.get("recebedor_esperado", "")).strip()
        ):
            # CNPJ qualquer + nome de órgão forjado não pode sair só com
            # crc_ok (auditoria 13/12): sinaliza para conferir o CNPJ na
            # tela do banco contra o órgão esperado.
            achados.append(
                Achado(
                    "cnpj_tributo_conferir",
                    "atencao",
                    "Confira se o CNPJ da chave é mesmo o do órgão",
                    "O nome do recebedor é texto livre de quem gerou o código e "
                    "não prova nada. Na tela de confirmação do banco, o CNPJ "
                    f"tem que ser o do órgão que cobra o {tributo.upper()} — "
                    "qualquer outro CNPJ é golpe com nome forjado.",
                    15,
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
    valor_ok = True
    if valor_txt:
        if not _VALOR_RE.match(valor_txt):
            valor_ok = False
            achados.append(
                Achado(
                    "valor_invalido",
                    "perigo",
                    "Valor fora do formato do Pix",
                    "O campo de valor deveria ser como '987.65' (ponto, duas casas, "
                    "sem sinal nem expoente). Valor estranho é código montado à mão.",
                    45,
                )
            )
        else:
            valor = Decimal(valor_txt)
            if valor <= 0 or valor > _VALOR_MAX:
                valor_ok = False
                valor = None
                achados.append(
                    Achado(
                        "valor_invalido",
                        "perigo",
                        "Valor zerado, negativo ou absurdo no código",
                        "Guia legítima cobra um valor positivo e plausível.",
                        45,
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
    estrutural = crc_ok and obrigatorios_ok and valor_ok
    if estrutural:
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
        valido_estrutural=estrutural,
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
    if len(valor) > 99:
        raise ValueError(f"campo {tag} com {len(valor)} caracteres estoura o TLV (máx. 99)")
    return f"{tag}{len(valor):02d}{valor}"


def gerar_pix(
    chave: str, nome: str, cidade: str, valor: str | None = None, txid: str = "***"
) -> str:
    """Monta um Pix copia e cola válido (exemplos e testes).

    Valida a entrada e levanta ValueError em vez de gerar código malformado
    em silêncio (nome/cidade acima do padrão, valor fora do formato, txid
    inválido, chave vazia).
    """
    if not isinstance(chave, str) or not chave.strip():
        raise ValueError("chave Pix vazia")
    if not isinstance(nome, str) or not nome.strip() or len(nome) > 25:
        raise ValueError("nome do recebedor deve ter de 1 a 25 caracteres")
    if not isinstance(cidade, str) or not cidade.strip() or len(cidade) > 15:
        raise ValueError("cidade do recebedor deve ter de 1 a 15 caracteres")
    if valor is not None and (
        not _VALOR_RE.match(valor) or Decimal(valor) <= 0 or Decimal(valor) > _VALOR_MAX
    ):
        raise ValueError("valor deve ser como '987.65', positivo e plausível")
    if not _TXID_RE.match(txid or ""):
        raise ValueError("txid deve ser '***' ou até 25 letras/números")
    conta = _tlv("00", "br.gov.bcb.pix") + _tlv("01", chave)
    partes = [_tlv("00", "01"), _tlv("26", conta), _tlv("52", "0000"), _tlv("53", "986")]
    if valor:
        partes.append(_tlv("54", valor))
    partes += [
        _tlv("58", "BR"),
        _tlv("59", nome),
        _tlv("60", cidade),
        _tlv("62", _tlv("05", txid)),
    ]
    corpo = "".join(partes) + "6304"
    return corpo + crc16_ccitt(corpo)
