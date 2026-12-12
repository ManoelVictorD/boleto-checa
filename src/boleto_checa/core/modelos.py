"""Modelos de resultado — linguagem simples, sem jargão desnecessário."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

NIVEIS = ("ok", "atencao", "perigo")


@dataclass
class Achado:
    codigo: str
    nivel: str  # ok | atencao | perigo
    titulo: str
    explicacao: str
    peso: int = 0  # quanto soma no risco (0..100)


@dataclass
class Campo:
    nome: str
    valor: str
    detalhe: str = ""


@dataclass
class Resultado:
    tipo: str  # boleto_bancario | arrecadacao | pix | desconhecido
    valido_estrutural: bool
    veredito: str  # pode_conferir | atencao | nao_pague
    risco: int  # 0 (baixo) .. 100 (alto)
    resumo: str
    campos: list[Campo] = field(default_factory=list)
    achados: list[Achado] = field(default_factory=list)
    proximos_passos: list[str] = field(default_factory=list)
    dados: dict[str, Any] = field(default_factory=dict)

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)


def fechar_veredito(resultado: Resultado) -> Resultado:
    """Calcula risco/veredito a partir dos achados e monta os próximos passos."""
    risco = min(100, sum(a.peso for a in resultado.achados))
    if not resultado.valido_estrutural:
        risco = max(risco, 85)
    resultado.risco = risco
    grave = any(a.nivel == "perigo" and a.peso >= 40 for a in resultado.achados)
    if not resultado.valido_estrutural or risco >= 60 or grave:
        resultado.veredito = "nao_pague"
        resultado.resumo = (
            "Não pague este código. Algo aqui não fecha — confira direto no site ou "
            "no aplicativo oficial do órgão (IPVA/IPTU) antes de qualquer pagamento."
        )
    elif risco >= 25:
        resultado.veredito = "atencao"
        resultado.resumo = (
            "O código é bem-formado, mas tem sinais de alerta. Antes de pagar, confira "
            "o nome de quem recebe na tela de confirmação do seu banco."
        )
    else:
        resultado.veredito = "pode_conferir"
        resultado.resumo = (
            "Nenhum sinal de golpe foi encontrado na estrutura. Mesmo assim, na tela "
            "de confirmação do banco, confira se quem recebe é mesmo o órgão esperado: "
            "dígito verificador certo não garante que o recebedor é o verdadeiro."
        )
    resultado.proximos_passos = [
        "Abra o aplicativo do seu banco e leia o código por lá (não pague por link recebido).",
        "Na tela de confirmação, leia o nome e o CNPJ de quem vai receber o dinheiro.",
        "Compare o valor e o vencimento com o documento oficial "
        "(site do Detran/SEFAZ ou da prefeitura).",
        "Se qualquer dado divergir, cancele e gere a guia de novo no site "
        "oficial — nunca pelo link da mensagem.",
    ]
    return resultado
