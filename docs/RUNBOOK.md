# Runbook de operação: boleto-checa

Procedimento de operação derivado do README, dos workflows em
`.github/workflows/` e de `docs/ROLLBACK.md` e `docs/SLO.md` deste
repositório. Sem endpoint, contato ou etapa inventados: o que não
existe aqui não está neste roteiro.

## Escopo

Conferência de boleto antes de pagar, com demonstração pública e API auto-hospedada. O veredito nunca pode depender só da cor do carimbo, nem na tela nem na operação.

## Subida local

- Servidor local: `boleto-checa servidor` escuta em `127.0.0.1:8000`;
  confira com `curl -s -X POST localhost:8000/v1/verificar` e o corpo
  JSON do exemplo do README.
- Com Docker, a chave da API vai na variável `BOLETO_API_KEY` do
  ambiente, nunca no repositório; há `Dockerfile` e
  `docker-compose.yml` na raiz.
- Testes: `PYTHONPATH=src python -m pytest -q` e
  `python scripts/console_check.py`.

## Publicação

- Push na `main` dispara `.github/workflows/pages.yml`, publicando a
  demonstração em https://manoelvictord.github.io/boleto-checa/ .
- Release sai por tag, pelo workflow `release.yml`. A API é
  auto-hospedada por quem a usa.

## Saúde e verificação

- `uptime.yml` roda de hora em hora contra a demonstração e o
  `.well-known/security.txt` publicados.
- Antes de publicar: suíte verde, console silencioso e conferência do
  carimbo de resultado em texto, não só em cor.

## Incidente

- Veredito errado é o incidente grave deste serviço: reproduza com o boleto do relato sem dado pessoal, corrija com teste de regressão e só então republique.
- Registre o que foi observado, o commit em produção e o horário
  antes de corrigir; correção entra pelo fluxo normal, com CI verde,
  nunca por edição direta no artefato publicado.
- Vulnerabilidade ou segredo exposto nunca vai para issue pública:
  siga o canal privado de `SECURITY.md` e o roteiro de
  `INCIDENT-RESPONSE.md` quando ele existir na raiz.

## Rollback

- Identifique a última release ou tag boa em GitHub Releases.
- Restaure o artefato dela (no Pages, redeploy do commit da tag; em
  serviço ou binário, a imagem ou o instalador da release), sem tocar
  dado do usuário, conforme `docs/ROLLBACK.md`.
- Verifique depois da restauração: página ou serviço abrindo, console
  limpo e suíte verde no commit restaurado.
- Registre causa e correção no `CHANGELOG.md` antes de nova release.

## Contatos e papéis

- Mantenedor: conta `ManoelVictorD` no GitHub, dona deste repositório.
- Dúvida de uso e bug: templates de issue do repositório, sem dado
  pessoal nem segredo, conforme `SUPPORT.md`.
- Segurança: somente o relato privado descrito em `SECURITY.md`.
- Não há plantão, telefone nem e-mail de suporte publicados neste
  repositório; não prometa prazo de resposta que não esteja em
  `SUPPORT.md` ou `docs/SLO.md`.
