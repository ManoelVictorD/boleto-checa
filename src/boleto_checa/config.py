"""Configuração por variável de ambiente (B5: segredo nunca no código).

Fail-closed de verdade: ambiente desconhecido (inclusive a grafia natural
"production", que é mapeada para prod) nunca sobe sem chave por engano;
chave só com espaços conta como ausente; limites fora da faixa ou não
numéricos param a subida com erro claro, nunca viram valor silencioso.
"""

from __future__ import annotations

import math
import os
from collections import Counter
from dataclasses import dataclass

_AMBIENTES = {
    "dev": "dev",
    "development": "dev",
    "desenvolvimento": "dev",
    "prod": "prod",
    "production": "prod",
    "producao": "prod",
    "produção": "prod",
}


def _inteiro_env(nome: str, padrao: int, minimo: int, maximo: int) -> int:
    bruto = os.environ.get(nome)
    if bruto is None or not bruto.strip():
        return padrao
    try:
        valor = int(bruto.strip())
    except ValueError:
        raise RuntimeError(f"{nome} deve ser um inteiro (veio {bruto!r}).") from None
    if not minimo <= valor <= maximo:
        raise RuntimeError(f"{nome} fora da faixa {minimo}..{maximo} (veio {valor}).")
    return valor


@dataclass(frozen=True)
class Config:
    ambiente: str = "dev"
    api_key: str = ""
    rate_limit_por_minuto: int = 120
    max_body_bytes: int = 65536
    docs: bool = False

    @classmethod
    def do_ambiente(cls) -> Config:
        ambiente_bruto = os.environ.get("BOLETO_ENV", "dev").strip().lower()
        ambiente = _AMBIENTES.get(ambiente_bruto)
        if ambiente is None:
            raise RuntimeError(f"BOLETO_ENV desconhecido: {ambiente_bruto!r} (use dev ou prod).")
        api_key = os.environ.get("BOLETO_API_KEY", "").strip()
        # Força mínima (15/12): comprimento não basta — chave repetida
        # ("aaaa…") tem entropia ~0. Exige >=32, >=12 distintos, sem
        # espaços e entropia de Shannon estimada >=128 bits.
        if api_key:
            contagem = Counter(api_key)
            entropia = (
                -sum(
                    (n / len(api_key)) * math.log2(n / len(api_key))
                    for n in contagem.values()
                )
                * len(api_key)
            )
            fraca = (
                len(api_key) < 32
                or len(contagem) < 12
                or any(c.isspace() for c in api_key)
                or entropia < 128
            )
            if fraca:
                raise RuntimeError(
                    "BOLETO_API_KEY fraca: use 32+ caracteres aleatórios "
                    "(secrets.token_urlsafe(32))."
                )
        if ambiente == "prod" and not api_key:
            raise RuntimeError(
                "BOLETO_ENV=prod exige BOLETO_API_KEY (fail-closed: API pública "
                "sem chave não sobe)."
            )
        docs_bruto = os.environ.get("BOLETO_DOCS", "false").strip().lower()
        if docs_bruto not in ("true", "false", "1", "0", "sim", "nao", "não"):
            raise RuntimeError(f"BOLETO_DOCS deve ser true/false (veio {docs_bruto!r}).")
        return cls(
            ambiente=ambiente,
            api_key=api_key,
            rate_limit_por_minuto=_inteiro_env("BOLETO_RATE_LIMIT_PER_MINUTE", 120, 1, 100_000),
            max_body_bytes=_inteiro_env("BOLETO_MAX_BODY_BYTES", 65536, 1024, 10_000_000),
            docs=docs_bruto in ("true", "1", "sim"),
        )
