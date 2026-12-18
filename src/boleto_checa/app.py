"""API HTTP do boleto-checa (FastAPI).

Privacidade por desenho: o código enviado NÃO é gravado — a auditoria guarda
só o hash SHA-256, o tipo detectado e o veredito. Linha digitável e chave Pix
podem identificar a pessoa; não precisam viver em banco nenhum (LGPD).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Annotated, Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from . import __version__
from .config import Config
from .core.bancos import BANCOS, SEGMENTOS_ARRECADACAO
from .core.verificar import verificar


class Contexto(BaseModel):
    tributo: str = Field(default="", max_length=20)  # ipva | iptu | outro
    valor_esperado: str = Field(default="", max_length=20)
    recebedor_esperado: str = Field(default="", max_length=120)

    @field_validator("tributo")
    @classmethod
    def _tributo_valido(cls, valor: str) -> str:
        normalizado = valor.strip().lower()
        if normalizado not in ("", "ipva", "iptu", "outro"):
            raise ValueError("tributo deve ser ipva, iptu ou outro")
        return normalizado

    @field_validator("valor_esperado", "recebedor_esperado")
    @classmethod
    def _sem_espacos(cls, valor: str) -> str:
        return valor.strip()


class PedidoVerificacao(BaseModel):
    codigo: str = Field(min_length=1, max_length=2000)
    contexto: Contexto = Field(default_factory=Contexto)


class PedidoLote(BaseModel):
    codigos: list[Annotated[str, Field(max_length=2000)]] = Field(min_length=1, max_length=50)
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
        # Só agregados: hash/instante por evento viraria oráculo para
        # confirmar se um código específico foi verificado por outra pessoa.
        with self._lock:
            return {
                "total_verificacoes": self.total,
                "por_veredito": dict(self.por_veredito),
            }


class RateLimit:
    def __init__(self, por_minuto: int) -> None:
        self.limite = por_minuto
        self._janelas: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def permitir(self, chave: str, custo: int = 1) -> bool:
        """Custo por código verificado (lote de 50 conta 50, não 1)."""
        agora = time.monotonic()
        with self._lock:
            if len(self._janelas) > 10_000:
                expiradas = [k for k, j in self._janelas.items() if not j or agora - j[-1] > 60]
                for k in expiradas:
                    del self._janelas[k]
                # Teto duro (15/12): mesmo com chaves ativas, despeja as
                # mais antigas — mapa nunca passa de 10.000 chaves.
                while len(self._janelas) > 10_000 and chave not in self._janelas:
                    self._janelas.pop(next(iter(self._janelas)))
            janela = self._janelas[chave]
            while janela and agora - janela[0] > 60:
                janela.popleft()
            if len(janela) + custo > self.limite:
                return False
            janela.extend([agora] * custo)
            return True


_HEADERS_SEGURANCA = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"cache-control", b"no-store"),
    (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'"),
]


_LOG = logging.getLogger("boleto_checa.http")


class ProtecoesMiddleware:
    """Middleware ASGI puro: teto de corpo, rate limit e headers sempre.

    ASGI puro (não BaseHTTPMiddleware) para contar os bytes do stream —
    chunked sem Content-Length não fura o teto — e devolver o corpo
    bufferizado ao downstream sem gambiarra de _receive.
    """

    def __init__(self, app: Any, cfg: Config, limite: RateLimit) -> None:
        self.app = app
        self.cfg = cfg
        self.limite = limite

    async def _responder(self, send: Any, status: int, detalhe: str) -> None:
        corpo = json.dumps({"detail": detalhe}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(corpo)).encode()),
                    *_HEADERS_SEGURANCA,
                ],
            }
        )
        await send({"type": "http.response.body", "body": corpo})

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        tamanho = headers.get("content-length")
        if tamanho is not None and not tamanho.isdigit():
            await self._responder(send, 400, "content-length inválido")
            return
        if tamanho is not None and int(tamanho) > self.cfg.max_body_bytes:
            await self._responder(send, 413, "corpo grande demais")
            return
        corpo = b""
        while True:
            mensagem = await receive()
            if mensagem["type"] == "http.disconnect":
                return
            corpo += mensagem.get("body", b"")
            if len(corpo) > self.cfg.max_body_bytes:
                await self._responder(send, 413, "corpo grande demais")
                return
            if not mensagem.get("more_body"):
                break
        custo = 1
        if scope.get("path") == "/v1/lote" and corpo:
            try:
                codigos = json.loads(corpo).get("codigos")
                if isinstance(codigos, list):
                    custo = max(1, min(len(codigos), 50))
            except (ValueError, AttributeError):
                custo = 1
        cliente = (scope.get("client") or ("desconhecido",))[0]
        # /health fora do rate limit (auditoria 13/12): health check do
        # orquestrador não pode morrer junto numa rajada do mesmo IP.
        # O teto de corpo acima continua valendo para ele.
        eh_health = scope.get("path") == "/health" and scope.get("method") == "GET"
        if not eh_health and not self.limite.permitir(str(cliente), custo):
            await self._responder(send, 429, "muitas verificações; aguarde um minuto")
            return
        entregue = False

        async def receive_bufferizado() -> dict[str, Any]:
            nonlocal entregue
            if entregue:
                return {"type": "http.request", "body": b"", "more_body": False}
            entregue = True
            return {"type": "http.request", "body": corpo, "more_body": False}

        request_id = secrets.token_hex(8)
        inicio = time.monotonic()

        async def send_com_headers(mensagem: dict[str, Any]) -> None:
            if mensagem["type"] == "http.response.start":
                # Observabilidade (ESP-05/20): request-id + log JSON sem
                # corpo, sem IP e sem codigo — nada de PII no log.
                _LOG.info(
                    json.dumps(
                        {
                            "request_id": request_id,
                            "metodo": scope.get("method"),
                            "rota": scope.get("path"),
                            "status": mensagem.get("status"),
                            "duracao_ms": round((time.monotonic() - inicio) * 1000, 1),
                        }
                    )
                )
                mensagem = {
                    **mensagem,
                    "headers": [
                        *mensagem.get("headers", []),
                        (b"x-request-id", request_id.encode()),
                    ],
                }
                existentes = {k.lower() for k, _ in mensagem.get("headers", [])}
                mensagem = {
                    **mensagem,
                    "headers": [
                        *mensagem.get("headers", []),
                        *[h for h in _HEADERS_SEGURANCA if h[0] not in existentes],
                    ],
                }
            await send(mensagem)

        await self.app(scope, receive_bufferizado, send_com_headers)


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

    app.add_middleware(ProtecoesMiddleware, cfg=cfg, limite=limite)

    def exigir_chave(x_api_key: str | None) -> None:
        # Comparar em bytes: header não-ASCII não pode virar TypeError/500.
        if cfg.api_key and not hmac.compare_digest(
            (x_api_key or "").encode("utf-8"), cfg.api_key.encode("utf-8")
        ):
            raise HTTPException(status_code=401, detail="chave de API inválida ou ausente")

    def executar(codigo: str, contexto: Contexto) -> dict[str, Any]:
        resultado = verificar(codigo, contexto.model_dump())
        auditoria.registrar(codigo, resultado.tipo, resultado.veredito)
        return resultado.para_dict()

    @app.get("/metrics")
    def metrics() -> dict[str, Any]:
        # Agregados apenas (RED): total e por veredito, sem evento individual.
        return {"auditoria": auditoria.estatisticas()}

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
    def estatisticas(x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
        exigir_chave(x_api_key)
        return auditoria.estatisticas()

    @app.exception_handler(Exception)
    async def erro_generico(request: Request, exc: Exception) -> JSONResponse:
        # A8: erro sem vazar detalhe interno (headers entram no middleware).
        return JSONResponse({"detail": "erro interno; tente de novo"}, status_code=500)

    return app
