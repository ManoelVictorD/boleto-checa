"""CLI do boleto-checa: verificar, exemplos, bancos e servidor."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from .core.bancos import BANCOS
from .core.boleto import gerar_arrecadacao, gerar_linha_digitavel
from .core.pix import gerar_pix
from .core.verificar import verificar


def _limpar(texto: object) -> str:
    """Neutraliza escape de terminal vindo do código (ex.: nome com ESC).

    Nome do recebedor é dado do golpista: imprimir cru permitiria limpar a
    tela, mudar título ou forjar saída. Controle vira '�'.
    """
    return "".join(c if (c >= " " and c != "\x7f") or c in "\n\t" else "�" for c in str(texto))


def _imprimir(codigo: str, tributo: str, valor: str) -> int:
    resultado = verificar(codigo, {"tributo": tributo, "valor_esperado": valor})
    print(f"Tipo: {resultado.tipo} | Veredito: {resultado.veredito} | Risco: {resultado.risco}/100")
    print(_limpar(resultado.resumo))
    for campo in resultado.campos:
        detalhe = f" ({campo.detalhe})" if campo.detalhe else ""
        print(_limpar(f"  {campo.nome}: {campo.valor}{detalhe}"))
    for achado in resultado.achados:
        marca = {"ok": "[ok]", "atencao": "[!]", "perigo": "[X]"}[achado.nivel]
        print(_limpar(f"  {marca} {achado.titulo} — {achado.explicacao}"))
    return 0 if resultado.veredito != "nao_pague" else 2


def _porta(valor: str) -> int:
    porta = int(valor)
    if not 1 <= porta <= 65535:
        raise argparse.ArgumentTypeError("porta deve estar entre 1 e 65535")
    return porta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="boleto-checa", description="Confira boleto e Pix antes de pagar."
    )
    sub = parser.add_subparsers(dest="comando")
    p_ver = sub.add_parser("verificar", help="verifica um código")
    p_ver.add_argument(
        "codigo",
        nargs="?",
        help="código a verificar (ou use --stdin para não deixar no histórico)",
    )
    p_ver.add_argument(
        "--stdin",
        action="store_true",
        help="lê o código da entrada padrão (fora do histórico do shell e do ps)",
    )
    p_ver.add_argument("--tributo", default="", choices=["", "ipva", "iptu", "outro"])
    p_ver.add_argument("--valor-esperado", default="")
    p_ver.add_argument("--json", action="store_true")
    sub.add_parser("exemplos", help="mostra códigos de exemplo (fictícios)")
    sub.add_parser("bancos", help="lista bancos conhecidos")
    p_srv = sub.add_parser("servidor", help="sobe a API HTTP")
    p_srv.add_argument("--porta", type=_porta, default=8000)
    args = parser.parse_args(argv)

    if args.comando == "verificar":
        if args.stdin:
            args.codigo = sys.stdin.read().strip()
        if not args.codigo:
            p_ver.error("informe o código ou use --stdin")
        if args.json:
            resultado = verificar(
                args.codigo, {"tributo": args.tributo, "valor_esperado": args.valor_esperado}
            )
            print(json.dumps(resultado.para_dict(), ensure_ascii=False, indent=2))
            return 0 if resultado.veredito != "nao_pague" else 2
        return _imprimir(args.codigo, args.tributo, args.valor_esperado)
    if args.comando == "exemplos":
        print(
            "Guia IPVA fictícia (arrecadação):",
            gerar_arrecadacao("5", 98765, "0123", "2027001234567890123456789"),
        )
        print(
            "Boleto fictício:",
            gerar_linha_digitavel("001", date(2027, 1, 15), 123456, "1234567890123456789012345"),
        )
        print(
            "Pix fictício de órgão:",
            gerar_pix(
                "12345678000195", "SECRETARIA DA FAZENDA", "BELO HORIZONTE", "987.65", "IPVA2027"
            ),
        )
        print(
            "Pix de golpe fictício (CPF cobrando IPVA):",
            gerar_pix("52998224725", "JOAO DA SILVA", "SAO PAULO", "450.00", "IPVA2027"),
        )
        return 0
    if args.comando == "bancos":
        for codigo, nome in sorted(BANCOS.items()):
            print(f"{codigo}  {nome}")
        return 0
    if args.comando == "servidor":
        import uvicorn

        uvicorn.run("boleto_checa.app:create_app", factory=True, host="127.0.0.1", port=args.porta)
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
