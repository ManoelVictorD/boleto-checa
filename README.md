# boleto-checa — confira antes de pagar

[![CI](https://github.com/ManoelVictorD/boleto-checa/actions/workflows/ci.yml/badge.svg)](https://github.com/ManoelVictorD/boleto-checa/actions/workflows/ci.yml)
[![Deploy Pages](https://github.com/ManoelVictorD/boleto-checa/actions/workflows/pages.yml/badge.svg)](https://github.com/ManoelVictorD/boleto-checa/actions/workflows/pages.yml)
[![Scorecard](https://github.com/ManoelVictorD/boleto-checa/actions/workflows/scorecard.yml/badge.svg)](https://github.com/ManoelVictorD/boleto-checa/actions/workflows/scorecard.yml)

**Demonstração ao vivo:** https://manoelvictord.github.io/boleto-checa/

Todo ano, na época do IPVA e do IPTU, o golpe se repete: chega uma guia falsa —
por mensagem, e-mail ou site patrocinado — visualmente perfeita, com o valor
certo e o código de barras "válido". O dinheiro vai para o golpista. O detalhe
que quase ninguém sabe: **dígito verificador certo não prova que o recebedor é
o órgão** — o golpista monta a guia com dígito válido e a chave Pix dele.

O boleto-checa abre o código e mostra, em linguagem simples, o que está dentro
dele e quais sinais de golpe existem:

- **Linha digitável de boleto (47 dígitos)** — recalcula os dígitos de
  conferência bloco a bloco (módulo 10) e o dígito geral (módulo 11), mostra
  banco emissor, vencimento (fator FEBRABAN, incluindo o ciclo novo de 2025) e valor.
- **Guia de arrecadação (48 dígitos, começa com 8)** — o formato típico de
  IPVA/IPTU: segmento (prefeitura, órgão governamental, multas), valor e órgão.
- **Pix copia e cola (BR Code)** — lê campo a campo, confere o CRC16, classifica
  a chave (CPF, CNPJ, e-mail, telefone, aleatória) e expõe recebedor e cidade.
- **Cruzamento com o esperado** — você diz "isto deveria ser IPVA de R$ 987,65"
  e a ferramenta aponta divergência de segmento, de valor e de recebedor.
  Chave CPF cobrando tributo, por exemplo, é tratada como golpe quase certo.
- **Veredito claro** — "Confira e pague", "Atenção" ou "Não pague", com risco
  de 0 a 100, cada alerta explicado sem jargão e os próximos passos no banco.

## Como usar

### No navegador (sem instalar nada)

Abra a [demonstração](https://manoelvictord.github.io/boleto-checa/), cole o
código e confira. A conferência roda 100% no seu navegador — nenhum código sai
da página. Há exemplos fictícios clicáveis, incluindo um golpe de Pix com CPF
cobrando IPVA e um boleto com dígito trocado.

### Linha de comando

```bash
pip install -e .
boleto-checa exemplos
boleto-checa verificar 856500000091876501232022700123456787901234567898 --tributo ipva
boleto-checa verificar "<pix copia e cola>" --tributo iptu --valor-esperado 1542.30
# ou sem deixar o código no histórico do shell:
boleto-checa verificar --stdin --tributo ipva < guia.txt
```

Código de saída `2` quando o veredito é "não pague" — dá para usar em script.

### API HTTP

```bash
boleto-checa servidor            # 127.0.0.1:8000
curl -s -X POST localhost:8000/v1/verificar -H 'Content-Type: application/json' \
  -d '{"codigo":"856500000091876501232022700123456787901234567898","contexto":{"tributo":"ipva"}}'
```

| Endpoint | O que faz |
|---|---|
| `POST /v1/verificar` | Verifica um código (boleto, arrecadação ou Pix) |
| `POST /v1/lote` | Verifica até 50 códigos de uma vez |
| `GET /v1/bancos` | Bancos conhecidos por código FEBRABAN |
| `GET /v1/segmentos` | Segmentos de arrecadação |
| `GET /v1/estatisticas` | Totais por veredito (exige a chave quando configurada; só agregados — nunca código, hash ou instante por evento) |
| `GET /health` | Saúde do serviço |

Com Docker: `BOLETO_API_KEY=<chave longa> docker compose up --build`
(em produção a API não sobe sem chave — fail-closed).

## Privacidade

Linha digitável e chave Pix podem identificar a pessoa. Por isso a API **não
grava o código enviado**: a auditoria guarda só hash SHA-256 truncado, tipo e
veredito. A demonstração web nem envia o código — tudo acontece no navegador.

## Limites honestos

- Esta ferramenta lê a **estrutura** do código. Ela não consulta o banco nem o
  órgão, então não confirma se a guia existe nos sistemas oficiais.
- Um código bem-formado com recebedor plausível ainda pode ser golpe. A última
  conferência é sempre a tela de confirmação do seu banco: nome e CNPJ de quem
  recebe têm que ser do órgão.
- Não é canal oficial de nenhum órgão. Na dúvida, gere a guia no site oficial
  do Detran, da SEFAZ ou da prefeitura — nunca pelo link da mensagem.

## Segurança

Este projeto segue a baseline de Cybersecurity do autor: CI bloqueante com
Gitleaks (com trava de configuração), TruffleHog com verificação, Semgrep,
CodeQL (security-extended), Trivy (filesystem + imagem), ZAP contra o site
publicado, OSSF Scorecard, Socket.dev, fuzzing com Atheris, SBOM CycloneDX,
actions fixadas por SHA com lockfile verificado, Dependabot, secret scanning
com push protection, branch protection e console do navegador silencioso
verificado de verdade em Chromium headless. Detalhes em
[SECURITY.md](SECURITY.md) e [THREAT-MODEL.md](THREAT-MODEL.md).

**Canary token (A49):** tripwire de detecção — https://canarytokens.com/images/keor86n4jmg0cjbnf5pb8e2n6/submit.aspx — PLANTADA 12/12/2026; se alguém acessar essa URL, um alerta vai para o e-mail de monitoramento. Nunca acesse a URL plantada.


## Desenvolvimento

```bash
pip install --require-hashes -r requirements-dev.txt
PYTHONPATH=src python -m pytest -q  # ou exporte PYTHONPATH=src
ruff check . && ruff format --check .
python -m pytest -q
python scripts/console_check.py   # console silencioso (A39)
```

## Licença

MIT — veja [LICENSE](LICENSE). Autor: Manoel Victor Duarte.


Matriz de camadas de testes (baseline A65): [docs/MATRIZ-TESTES.md](docs/MATRIZ-TESTES.md).
