# Changelog

## [Não publicado]

### Adicionado
- Elevações ESP-01–21 aplicadas (especialistas 2026-12-18): documentação de produto/arquitetura/privacidade/SLO/rollback, release fechada com SBOM e atestação, acessibilidade de teclado, lint/format reais e dependências vigiadas.

## 1.0.0 — 2026-12-12

- Primeira versão pública: verificação de boleto bancário (47 dígitos),
  guia de arrecadação (48) e Pix copia e cola (BR Code + CRC16), com
  cruzamento por tributo/valor/recebedor e veredito em linguagem simples.
- API FastAPI (`/v1/verificar`, `/v1/lote`, bancos, segmentos, estatísticas),
  CLI e demonstração web no GitHub Pages (conferência 100% no navegador).
- CI completo de Cybersecurity e testes (unitários, API, CLI, demo,
  adversários e fuzzing).
