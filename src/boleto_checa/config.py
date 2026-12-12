"""Configuração por variável de ambiente (B5: segredo nunca no código)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    ambiente: str = "dev"
    api_key: str = ""
    rate_limit_por_minuto: int = 120
    max_body_bytes: int = 65536
    docs: bool = False

    @classmethod
    def do_ambiente(cls) -> Config:
        ambiente = os.environ.get("BOLETO_ENV", "dev").strip().lower()
        api_key = os.environ.get("BOLETO_API_KEY", "")
        if ambiente == "prod" and not api_key:
            raise RuntimeError(
                "BOLETO_ENV=prod exige BOLETO_API_KEY (fail-closed: API pública "
                "sem chave não sobe)."
            )
        return cls(
            ambiente=ambiente,
            api_key=api_key,
            rate_limit_por_minuto=int(os.environ.get("BOLETO_RATE_LIMIT_PER_MINUTE", "120")),
            max_body_bytes=int(os.environ.get("BOLETO_MAX_BODY_BYTES", "65536")),
            docs=os.environ.get("BOLETO_DOCS", "false").strip().lower() == "true",
        )
