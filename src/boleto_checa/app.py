"""API HTTP do boleto-checa (FastAPI).

Privacidade por desenho: o código enviado NÃO é gravado — a auditoria guarda
só o hash SHA-256, o tipo detectado e o veredito. Linha digitável e chave Pix
podem identificar a pessoa; não precisam viver em banco nenhum (LGPD).
"""

from __future__ import annotations

import hashlib
import hmac
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import __version__
from .config import Config
from .core.bancos import BANCOS, SEGMENTOS_ARRECADACAO
from .core.verificar import verificar


class Contexto(BaseModel):
    tributo: str = Field(default="", max_length=20)  # ipva | iptu | outro
    valor_esperado: str = Field(default="", max_length=20)
    recebedor_esperado: str = Field(default="", max_length=120)


class PedidoVerificacao(BaseModel):
    codigo: str = Field(min_length=1, max_length=2000)
    contexto: Contexto = Field(default_factory=Contexto)


class PedidoLote(BaseModel):
    codigos: list[str] = Field(min_length=1, max_length=50)
    contexto: Contexto = Field(default_factory=Contexto)


class Auditoria:
    """Trilha em memória: hash + tipo + veredito. Nunca o código em claro."""

    def __init__(self, capacidade: int = 1000) -> None:
        self._eventos: deque[dict[str, Any]] = deque(maxlen=capacidade)
        self._lock = Lock()
        self.total = 0
        self.por_veredito: dict[str, int] = defaultdict(int)

    def registrar(self, codigo: str, tipo: str, veredito: str) -> None:
        evento = {
            "hash": hashlib.sha256(codigo.encode("utf-8")).hexdigest()[:16],
            "tipo": tipo,
            "veredito": veredito,
            "quando": int(time.time()),
        }
        with self._lock:
            self._eventos.append(evento)
            self.total += 1
            self.por_veredito[veredito] += 1

    def estatisticas(self) -> dict[str, Any]:
        with self._lock:
            return {
                "total_verificacoes": self.total,
                "por_veredito": dict(self.por_veredito),
                "ultimos_eventos": list(self._eventos)[-10:],
            }


class RateLimit:
    def __init__(self, por_minuto: int) -> None:
        self.limite = por_minuto
        self._janelas: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def permitir(self, chave: str) -> bool:
        agora = time.monotonic()
        with self._lock:
            janela = self._janelas[chave]
            while janela and agora - janela[0] > 60:
                janela.popleft()
            if len(janela) >= self.limite:
                return False
            janela.append(agora)
            return True


def create_app(config: Config | None = None) -> FastAPI:
    cfg = config or Config.do_ambiente()
    app = FastAPI(
        title="boleto-checa",
        version=__version__,
        description="Confira linha digitável de boleto e Pix copia e cola antes de pagar.",
        docs_url="/docs" if cfg.docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if cfg.docs else None,
    )
    auditoria = Auditoria()
    limite = RateLimit(cfg.rate_limit_por_minuto)
    app.state.auditoria = auditoria

    @app.middleware("http")
    async def protecoes(request: Request, call_next):  # type: ignore[no-untyped-def]
        tamanho = request.headers.get("content-length")
        if tamanho and tamanho.isdigit() and int(tamanho) > cfg.max_body_bytes:
            return JSONResponse({"detail": "corpo grande demais"}, status_code=413)
        cliente = request.client.host if request.client else "desconhecido"
        if request.url.path.startswith("/v1/") and not limite.permitir(cliente):
            return JSONResponse(
                {"detail": "muitas verificações; aguarde um minuto"}, status_code=429
            )
        resposta = await call_next(request)
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["X-Frame-Options"] = "DENY"
        resposta.headers["Referrer-Policy"] = "no-referrer"
        resposta.headers["Cache-Control"] = "no-store"
        resposta.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return resposta

    def exigir_chave(x_api_key: str | None) -> None:
        if cfg.api_key and not hmac.compare_digest(x_api_key or "", cfg.api_key):
            raise HTTPException(status_code=401, detail="chave de API inválida ou ausente")

    def executar(codigo: str, contexto: Contexto) -> dict[str, Any]:
        resultado = verificar(codigo, contexto.model_dump())
        auditoria.registrar(codigo, resultado.tipo, resultado.veredito)
        return resultado.para_dict()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "versao": __version__}

    @app.get("/")
    def raiz() -> dict[str, Any]:
        return {
            "nome": "boleto-checa",
            "descricao": "Confira antes de pagar: boleto, guia de arrecadação e Pix.",
            "endpoints": [
                "POST /v1/verificar",
                "POST /v1/lote",
                "GET /v1/bancos",
                "GET /v1/segmentos",
                "GET /v1/estatisticas",
                "GET /health",
            ],
        }

    @app.post("/v1/verificar")
    def verificar_endpoint(
        pedido: PedidoVerificacao, x_api_key: str | None = Header(default=None)
    ) -> dict[str, Any]:
        exigir_chave(x_api_key)
        return executar(pedido.codigo, pedido.contexto)

    @app.post("/v1/lote")
    def lote(pedido: PedidoLote, x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
        exigir_chave(x_api_key)
        resultados = [executar(c, pedido.contexto) for c in pedido.codigos]
        return {"quantidade": len(resultados), "resultados": resultados}

    @app.get("/v1/bancos")
    def bancos() -> dict[str, Any]:
        return {"bancos": BANCOS}

    @app.get("/v1/segmentos")
    def segmentos() -> dict[str, Any]:
        return {"segmentos": SEGMENTOS_ARRECADACAO}

    @app.get("/v1/estatisticas")
    def estatisticas() -> dict[str, Any]:
        return auditoria.estatisticas()

    @app.exception_handler(Exception)
    async def erro_generico(request: Request, exc: Exception) -> JSONResponse:
        # A8: erro sem vazar detalhe interno.
        return JSONResponse({"detail": "erro interno; tente de novo"}, status_code=500)

    return app
