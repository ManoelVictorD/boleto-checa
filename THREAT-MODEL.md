# Modelo de ameaças — boleto-checa

## O que é e o que protege

Ferramenta que lê linha digitável de boleto, guia de arrecadação e Pix copia
e cola para alertar sobre golpe de IPVA/IPTU falso. Ativos: (1) a confiança
do veredito — um "pode pagar" errado custa dinheiro ao usuário; (2) os códigos
enviados, que podem identificar a pessoa; (3) a integridade do repositório e
do site publicado.

## Ameaças e controles

| Ameaça | Controle |
|---|---|
| Guia falsa com dígito válido e recebedor trocado | Exposição do recebedor/chave/segmento + cruzamento com tributo e valor esperados + orientação de conferir no banco; o veredito nunca promete autenticidade |
| Código adulterado (dígito/CRC trocado) | Recálculo completo módulo 10/11 e CRC16; qualquer divergência = "não pague" |
| Entrada hostil quebrando o serviço (DoS, injeção) | Validação Pydantic, teto de tamanho, rate limiting, parser TLV defensivo, fuzzing Atheris em CI, testes adversários |
| Vazamento dos códigos enviados (LGPD) | Código nunca gravado nem logado; auditoria só com hash truncado; demo 100% no navegador |
| API abusada como oráculo em massa | Rate limiting por cliente; chave de API obrigatória em produção (fail-closed) |
| Segredo vazado no repositório | Gitleaks com trava de configuração (A51), TruffleHog --verify, secret scanning + push protection, pre-commit |
| Dependência comprometida | Versões fixadas, pip-audit, Trivy, Socket.dev, Dependency Review, Dependabot com cooldown, SBOM |
| Workflow de CI adulterado / action comprometida | Actions fixadas por SHA, actions.lock verificado, zizmor, permissões mínimas por job |
| Site publicado com XSS/clique-jacking | CSP restritiva via meta, frame-buster, sem recursos externos, ZAP baseline, console silencioso verificado |
| Imagem Docker vulnerável | Base Alpine fixada por digest, usuário não-root, Trivy na imagem, compose read-only sem capabilities |

## Fora de escopo (limites declarados)

- Não consulta sistemas bancários nem órgãos: não confirma existência da guia.
- Não lê QR Code por imagem (o usuário cola o código); não executa pagamento.
- A decisão final de pagar é do usuário, com a conferência do recebedor no banco.

## Resposta a incidente

Reportes pelo private vulnerability reporting ou e-mail (SECURITY.md).
Correção na mesma passada em que o problema é confirmado, com teste de
regressão e CI verde antes de declarar resolvido.

**Canary token (A49):** a criação do token web foi tentada em 12/12/2026
pelo método padrão do programa (POST ao gerador do canarytokens.org), mas a
rede desta célula interrompe a sessão nessa requisição (duas tentativas,
sessão encerrada sem resposta) — evidência registrada no log de construção.
Procedimento de um passo para plantar: gerar token do tipo "Web bug/URL" em
canarytokens.org com o e-mail do mantenedor e colar a URL https resultante
nesta seção e na seção Segurança do README. Nunca acessar a URL plantada.

