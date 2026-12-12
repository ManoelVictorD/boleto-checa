"""python -m boleto_checa -> CLI (nunca sobe servidor sem pedir)."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
