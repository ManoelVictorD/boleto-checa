# Política de Segurança — boleto-checa

## Versões suportadas

| Versão | Suporte |
|---|---|
| 1.0.x (atual: 1.0.0) | Sim, correções de segurança |
| anteriores a 1.0.0 | Não |

## Como reportar uma vulnerabilidade

Use o **private vulnerability reporting** do GitHub (aba Security →
"Report a vulnerability") ou escreva para victorduarterabelo@gmail.com.
Não abra issue pública com detalhe explorável antes da correção.
Resposta inicial em até 7 dias; correção publicada com crédito ao relator,
se desejado.

## Práticas aplicadas

- Nenhum segredo no código (Gitleaks + TruffleHog verificados em CI).
- Dependências fixadas, auditadas (pip-audit, Trivy, Socket.dev, Dependabot).
- SAST bloqueante (Semgrep + CodeQL security-extended) e DAST (ZAP) no site.
- API: validação de entrada, limite de corpo, rate limiting, headers de
  segurança, erro genérico sem vazar detalhe, chave de API obrigatória em
  produção (fail-closed), documentação interativa desligada por padrão.
- Privacidade: o código verificado nunca é gravado — só hash, tipo e veredito.
- Demonstração web: CSP restritiva, sem recursos externos, console silencioso.
