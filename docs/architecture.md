# Arquitetura — boleto-checa

```
demo/ (HTML/CSS/JS puro, GitHub Pages)     src/boleto_checa/
  app.js — mesmas regras no navegador       core/digitos.py   módulo 10/11, CRC16, CPF/CNPJ
                                            core/boleto.py    boleto 47 + arrecadação 48
                                            core/pix.py       BR Code (TLV) + chave + recebedor
                                            core/verificar.py detecção + contexto + veredito
                                            core/modelos.py   Achado/Campo/Resultado
                                            app.py            API FastAPI (rate limit, headers)
                                            cli.py            verificar/exemplos/bancos/servidor
                                            config.py         ambiente (fail-closed em prod)
```

Decisões:

- **Núcleo sem dependências**: `core/` é Python puro — testável, fuzzável e
  espelhável em JavaScript para a demo sem divergência de regra (os exemplos
  da demo são conferidos contra o núcleo em teste).
- **Sem banco de dados**: verificar é função pura do código + contexto. A
  auditoria em memória guarda só hash/tipo/veredito (LGPD por desenho).
- **Veredito honesto**: estrutura válida nunca vira "autêntico"; o texto
  sempre manda conferir o recebedor no banco.
- **Fator de vencimento**: ciclo novo FEBRABAN (1000 em 22/02/2025) tratado
  explicitamente — guias de 2027 decodificam para a data certa.
