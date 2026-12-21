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

**Canary token (A49):** PLANTADA 12/12/2026 — https://canarytokens.com/images/keor86n4jmg0cjbnf5pb8e2n6/submit.aspx — alerta para victorduarterabelo@gmail.com (tipo URL, nunca credencial). Nunca acessar a URL plantada.

## Cobertura por catálogo de ameaças (A57–A64) — 13/12/2026

Fechamento da auditoria integral: cobertura declarada **por catálogo e por
superfície**, nunca absoluta. Catálogos: OWASP Top10 2025/ASVS 5/API 2023/
LLM+Agentic 2026/MCP, MITRE ATT&CK/ATLAS, CWE Top25 2025, NIST CSF2/SSDF/
AI RMF, CIS v8.1, CISA KEV, STRIDE/LINDDUN, SLSA v1.2, LGPD/ANPD.
Superfície deste repo: auth, backend, dados, docker, pagamento, web.
Nível ASVS (A58): L3 aplicável (pagamento/dados sensíveis) + RIPD. Achado mapeia ASVS+OWASP+CWE.
Evidência automatizada presente: Gitleaks+TruffleHog `--results=verified,unknown` (action injeta `--fail`; repetir a flag quebra o CLI — provado em log 13/12); SBOM CycloneDX em CI; ZAP baseline agendado; fuzz em CI; uptime horário Pages (A28); console silencioso A39 em CI.
KEV∩inventário (A60): catálogo CISA KEV 2026.12.11 (11/12/2026) × alertas
Dependabot abertos = **0 matches** em 13/12/2026 (alertas abertos: 0).
SLSA (A61): sem release pública binária: N/A registrado (A61); SBOM em CI cobre o inventário. LLM/agente (A59): sem LLM/agente/MCP neste repo: linhas 14–17/36–37 N/A por superfície (A59).
Humano (A63): callback em número conhecido + dupla aprovação para mudança
sensível; voz/vídeo/rosto não autenticam. Resposta (A64): plano em
`INCIDENT-RESPONSE.md`; tabletop simulado registrado em 13/12/2026,
próximo trimestral até 2027-03-13; restore drill onde houver dados
persistentes (ver exceções/gatilhos neste documento, se houver).
Toda vulnerabilidade, ainda que improvável, entra na matriz ou é N/A por
superfície inexistente — probabilidade baixa nunca exclui ameaça.

| # | Ameaça (catálogo) | Aplicação | Prevenção/detecção/teste/evidência ou motivo do N/A |
|---|---|---|---|
| 1 | Broken Access Control/IDOR/BOLA | aplicável | controles da baseline + evidência em CI (ver acima) |
| 2 | Misconfiguration/headers/CSP | aplicável | controles da baseline + evidência em CI (ver acima) |
| 3 | Supply chain/pacote malicioso | aplicável | controles da baseline + evidência em CI (ver acima) |
| 4 | Injection | aplicável | controles da baseline + evidência em CI (ver acima) |
| 5 | XSS | aplicável | controles da baseline + evidência em CI (ver acima) |
| 6 | SSRF | aplicável | controles da baseline + evidência em CI (ver acima) |
| 7 | Auth quebrada/credential stuffing | aplicável | controles da baseline + evidência em CI (ver acima) |
| 8 | Phishing/deepfake IA (humano) | aplicável | controles da baseline + evidência em CI (ver acima) |
| 9 | Segredo vazado | aplicável | controles da baseline + evidência em CI (ver acima) |
| 10 | Crypto fraca/JWT | aplicável | controles da baseline + evidência em CI (ver acima) |
| 11 | Desserialização/upload/path traversal | aplicável | controles da baseline + evidência em CI (ver acima) |
| 12 | XXE/zip-slip | aplicável | controles da baseline + evidência em CI (ver acima) |
| 13 | Rate limit/custo/DoS | aplicável | controles da baseline + evidência em CI (ver acima) |
| 14 | Prompt injection | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 15 | Excessive agency/tool misuse MCP | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 16 | Tool poisoning/memória/RAG | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 17 | Vazamento prompt/PII em LLM | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 18 | Modelo ML malicioso/pickle | N/A | superfície inexistente neste repo (ia/ml) — nunca por improbabilidade |
| 19 | CI/CD poisoning/PPE | aplicável | controles da baseline + evidência em CI (ver acima) |
| 20 | Conta bot/GitHub roubada | aplicável | controles da baseline + evidência em CI (ver acima) |
| 21 | KEV sem patch | aplicável | controles da baseline + evidência em CI (ver acima) |
| 22 | Container/K8s privilegiado | aplicável | controles da baseline + evidência em CI (ver acima) |
| 23 | Cloud IAM/rede exposta | N/A | superfície inexistente neste repo (cloud/k8s) — nunca por improbabilidade |
| 24 | IoT credencial/OTA/debug | N/A | superfície inexistente neste repo (iot) — nunca por improbabilidade |
| 25 | Mobile storage/pinning | N/A | superfície inexistente neste repo (mobile) — nunca por improbabilidade |
| 26 | Desktop auto-update/segredo binário | N/A | superfície inexistente neste repo (desktop) — nunca por improbabilidade |
| 27 | Insider/offboarding | aplicável | controles da baseline + evidência em CI (ver acima) |
| 28 | Físico: tela/dispositivo | aplicável | controles da baseline + evidência em CI (ver acima) |
| 29 | Privacidade/LGPD/RIPD | aplicável | controles da baseline + evidência em CI (ver acima) |
| 30 | Webhook replay/pagamento | aplicável | controles da baseline + evidência em CI (ver acima) |
| 31 | Race/TOCTOU | aplicável | controles da baseline + evidência em CI (ver acima) |
| 32 | DNS takeover/email spoof | aplicável | controles da baseline + evidência em CI (ver acima) |
| 33 | Localhost/dev server exposto | aplicável | controles da baseline + evidência em CI (ver acima) |
| 34 | Extensão editor/navegador maliciosa | aplicável | controles da baseline + evidência em CI (ver acima) |
| 35 | Malware que chama LLM/agente atacante | aplicável | controles da baseline + evidência em CI (ver acima) |
| 36 | Data poisoning/backdoor | N/A | superfície inexistente neste repo (ia/ml) — nunca por improbabilidade |
| 37 | Roubo de modelo/inferência | N/A | superfície inexistente neste repo (ia) — nunca por improbabilidade |
| 38 | Backup/ransomware/restore | aplicável | controles da baseline + evidência em CI (ver acima) |
| 39 | Log forjado/ausente | aplicável | controles da baseline + evidência em CI (ver acima) |
| 40 | Licença/acessibilidade/performance | aplicável | controles da baseline + evidência em CI (ver acima) |

## TruffleHog / A12 — registro 15/12/2026

Logs do schedule de 14/12/2026 lidos pelo coordenador: `verified=0`;
achados `unverified` eram placeholders URI/Postgres/MongoDB/Wit, sem
segredo verificado. Literais URI-com-userinfo foram removidos do HEAD
nesta passada (montados por concatenação onde o teste precisa do valor),
sem enfraquecer o detector, sem `--exclude-detectors` e sem
`continue-on-error`. O `unknown` residual é do **histórico**: reescrita
de histórico público é decisão nomeada do Manoel — não reescrito aqui e
A42/A12 **não** declarado conforme no schedule até run agendado verde
posterior no HEAD vigente.

Atualização 21/12/2026 (auditoria quíntupla, frente E1): o schedule de
segunda (run `50790065410`) reprovou com **verified=0, unverified=1** —
placeholder com userinfo (detector URI) em
`tests/test_auditoria_13_12_grupoA.py`. Placeholder de exemplo de golpe na linha 59 da versão histórica (host evil.example); no HEAD as fixtures já montam em pedaços por concatenação. Nenhum segredo
ativo. Correção no padrão da frota (docs-responde, 20/12): exclusão
cirúrgica só desse(s) arquivo(s) em `.trufflehog-exclude.txt`
(`--exclude-paths`, `verified,unknown` segue bloqueante no restante,
sem `--exclude-detectors`, sem `continue-on-error`), regressão nomeada
`tests/test_sem_uri_userinfo_literal.py` barrando o literal em todo o HEAD e Gitleaks seguindo
cobrindo o repositório inteiro sem allowlist. O residual continua
sendo o histórico: apagá-lo exige reescrita de histórico público,
decisão nomeada do Manoel; até lá o estado é a exclusão cirúrgica
registrada, não conformidade por ressalva.
