# SLO e recuperação — boleto-checa — confira antes de pagar

- **Objetivo:** demonstração/serviço disponível e íntegro; orçamento
  de erro mensal de 1% das verificações de uptime (quando há uptime).
- **Detecção:** workflow de uptime/console do CI; falha abre alerta e
  só fecha com recuperação verificada, nunca por silêncio.
- **Recuperação:** rollback pela release anterior (docs/ROLLBACK.md);
  dado local do usuário não é tocado pela recuperação.
- **Revisão:** SLO e orçamento revistos a cada rotação de especialistas.

## Quando chamar uma pessoa (ESP-20, 2026-12-26)

Chama pessoa a demonstração fora do ar na sonda horária, porque a
conferência do boleto acontece minutos antes do pagamento e a alternativa
da pessoa é pagar sem conferir. Veredito que aceita boleto adulterado em
teste ou em relato chama na hora, com a ação de corrigir a regra e travar
release até o caso virar teste. Boleto recusado corretamente, chave de
API ausente em produção recusando a subida e limite de chamadas atingido
são proteções agindo como desenhado: registram, não acordam ninguém.
