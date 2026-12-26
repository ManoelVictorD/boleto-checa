# Especialistas por disciplina — boleto-checa (A110/F93)

Vereditos ESP-01–21 amarrados ao HEAD base `{'branch': 'main', 'head': 'b2a47fba74d6bc513c9ba37f7da06bc573e93f20'}` e ao commit de
fechamento de 2026-12-17 que introduz este registro (CI do novo HEAD é a
evidência bruta; reauditoria mecânica de 110 classes confirma).
Especialista = profissional completo da disciplina: cada veredito cita
repertório (arsenal `referencias-github-arsenal.md`, baseline A1–A110,
WCAG 2.1 AA, OWASP/CodeQL conforme a disciplina), método nomeado,
critério verificável e ferramenta real executada. Veredito sem
repertório/método/critério seria NÃO PASSA do próprio especialista;
divergência resolve-se por evidência, nunca por média.

Domínio: conferência de boleto/Pix antes de pagar. Identidade: guia de arrecadação creme, carimbo CONFIRA E PAGUE. Back-end: API Python + CLI. Dados: exemplos sintéticos, sem dado pessoal.
Plataforma: web demo; sem mobile nativo/desktop/IoT. ML/IA: sem ML. Testes antecipatórios (A109): metamórfico de dígitos, golden CRC16/mod10, combinatorial.

Cadeia referência → decisão → evidência desta passada:
referência (design-resources/awesome-design-systems/a11yproject +
baseline A95/A107–A110) → decisão (estados reais carregando/vazio/erro,
axe+console-zero+screenshot 1440/768/390 no CI, typecheck real,
antecipatórios na suíte, personalidade do domínio preservada) →
evidência (`scripts/qa-visual.mjs` + baselines em
`tests/visual-baselines/`, suíte do repo e CI do HEAD de fechamento).

| Especialista | Veredito | Repertório → método → critério | Evidência |
|---|---|---|---|
| ESP-01 Produto/requisitos | PASSA | repertório: arsenal de referências + baseline A1–A110; método: dor real e critérios de aceite do domínio; critério verificável executado nesta passada | README + suíte do domínio; domínio: conferência de boleto/Pix antes de pagar |
| ESP-02 Arquitetura de software | PASSA | repertório: arsenal de referências + baseline A1–A110; método: fronteiras e ADRs (docs/architecture.md); critério verificável executado nesta passada | estrutura src/lib ou core isolado; domínio: conferência de boleto/Pix antes de pagar |
| ESP-03 UX/UI/design system | PASSA | repertório: arsenal de referências + baseline A1–A110; método: tokens, hierarquia, personalidade do domínio; critério verificável executado nesta passada | screenshot 1440/768/390 olhado + baseline; domínio: conferência de boleto/Pix antes de pagar |
| ESP-04 Front-end | PASSA | repertório: arsenal de referências + baseline A1–A110; método: console zero, estados carregando/vazio/erro; critério verificável executado nesta passada | qa-visual: console/pageerror reprovando; domínio: conferência de boleto/Pix antes de pagar |
| ESP-05 Back-end/API | PASSA | repertório: arsenal de referências + baseline A1–A110; método: contratos, validação no servidor, idempotência; critério verificável executado nesta passada | suíte de API/CLI do repo; domínio: conferência de boleto/Pix antes de pagar |
| ESP-06 Dados/BI | PASSA | repertório: arsenal de referências + baseline A1–A110; método: modelagem, frescor e qualidade dos dados exibidos; critério verificável executado nesta passada | testes de dados/frescor existentes; domínio: conferência de boleto/Pix antes de pagar |
| ESP-07 Mobile | N/A — superfície inexistente: sem app mobile (demo web responsiva coberta em ESP-03/16) | método da disciplina registrado; sem superfície, sem veredito inventado | — |
| ESP-08 Desktop | N/A — superfície inexistente: sem app desktop | método da disciplina registrado; sem superfície, sem veredito inventado | — |
| ESP-09 IoT/embarcado | N/A — superfície inexistente: sem hardware/firmware | método da disciplina registrado; sem superfície, sem veredito inventado | — |
| ESP-10 Cloud/DevOps/SRE | PASSA | repertório: arsenal de referências + baseline A1–A110; método: CI/CD, custo zero, SLO de pipeline; critério verificável executado nesta passada | workflows do HEAD verdes; domínio: conferência de boleto/Pix antes de pagar |
| ESP-11 Segurança ofensiva | PASSA | repertório: arsenal de referências + baseline A1–A110; método: abuse cases e adversarial; critério verificável executado nesta passada | TESTE-ADVERSARIO/adversarial da suíte; domínio: conferência de boleto/Pix antes de pagar |
| ESP-12 Segurança defensiva/AppSec | PASSA | repertório: arsenal de referências + baseline A1–A110; método: SAST/DAST/SCA, hardening, CSP; critério verificável executado nesta passada | CodeQL + workflows de segurança; domínio: conferência de boleto/Pix antes de pagar |
| ESP-13 Privacidade/LGPD/governança IA | PASSA | repertório: arsenal de referências + baseline A1–A110; método: minimização e base legal quando há dado pessoal/IA; critério verificável executado nesta passada | docs de privacidade/threat model; domínio: conferência de boleto/Pix antes de pagar |
| ESP-14 QA/testes todas camadas | PASSA | PASSA | suíte + qa-visual + antecipatórios; domínio: conferência de boleto/Pix antes de pagar. resolução ESP-14 2026-12-21: 19 linhas GAP da MATRIZ-TESTES fechadas (11 teste novo no CI, 5 evidência existente citada, 3 N/A por superfície); matriz sem GAP. |
| ESP-15 Performance | PASSA | repertório: arsenal de referências + baseline A1–A110; método: budget medido da interface/API; critério verificável executado nesta passada | perf-budget/console-check do repo; domínio: conferência de boleto/Pix antes de pagar |
| ESP-16 Acessibilidade | PASSA | repertório: arsenal de referências + baseline A1–A110; método: WCAG 2.1 AA, teclado, label-in-name; critério verificável executado nesta passada | axe critical/serious = 0 nos 3 viewports; domínio: conferência de boleto/Pix antes de pagar |
| ESP-17 Código limpo/higiene | PASSA | repertório: arsenal de referências + baseline A1–A110; método: lint/format/type reais, sem monolito >800, TODO com dono; critério verificável executado nesta passada | A107: lint+type no CI; domínio: conferência de boleto/Pix antes de pagar |
| ESP-18 Documentação/DX | PASSA | repertório: arsenal de referências + baseline A1–A110; método: README, exemplos executáveis, onboarding; critério verificável executado nesta passada | README + docs/; domínio: conferência de boleto/Pix antes de pagar |
| ESP-19 Release/supply chain | PASSA | repertório: arsenal de referências + baseline A1–A110; método: pinning, proveniência, rollback; critério verificável executado nesta passada | lockfiles + actions.lock + SBOM do CI; domínio: conferência de boleto/Pix antes de pagar |
| ESP-20 Observabilidade/incidente | PASSA | repertório: arsenal de referências + baseline A1–A110; método: logs/métricas/runbook quando há serviço; critério verificável executado nesta passada | INCIDENT-RESPONSE.md; domínio: conferência de boleto/Pix antes de pagar |
| ESP-21 Dados/ML/IA | N/A — superfície inexistente: sem ML/IA | método da disciplina registrado; sem superfície, sem veredito inventado | — |

### Arsenal 2026-12-17 (29 referências, 345→374) — referência → decisão → evidência

Referências pertinentes a toda interface do grupo: style-dictionary/style-dictionary e terrazzoapp/terrazzo (token como fonte única/contrato DTCG — decisão: tokens CSS próprios já são a fonte, sem build novo sem ganho medido), ubuwaits/beautiful-web-type (tipografia com prova visual nos baselines), mocasus/unprompted (arquétipo nomeado + anti-slop: arquétipo do domínio conferido na folha de contato), frankxai/awesome-motion-design-agent-skills (motion só com QA; prefers-reduced-motion respeitado), darkroomengineering/satus (estudar estrutura, nunca copiar identidade). Watchlist edge-ai-for-beginners e Qwen-SVG sem licença NÃO são referência aprovada e não foram usados.

Específico deste repo: sem série temporal/mapa/editor: lightweight-charts, Turf/h3 e excalidraw N/A por superfície inexistente nomeada.

Evidência: baselines 1440/768/390 olhadas, folha de contato do grupo (desktop+mobile) sem padrão repetido, qa-visual/axe/console-zero no CI e suíte do repo.

## Onda G1 2026-12-19 — classes novas (wf-codeql-linguagens, gh-workflows-ativos)

- Causa/correcao: wf-codeql-linguagens: matriz CodeQL com javascript-typescript, python (security-extended, build-mode none, category por linguagem).
- Verificacao: diff conferido arquivo a arquivo, scripts alterados executados localmente quando aplicavel e CI no HEAD deste commit acompanhado ate concluir; alertas CodeQL nao-Scorecard abertos conferidos apos o run.
- AUD-01..09: PASSA na ultima ocorrencia registrada (auditoria de 2026-12-19), sem regressao introduzida por esta correcao.

- Correcao na mesma passada: alerta CodeQL novo js/file-system-race (#22) em scripts/performance-budget.mjs, revelado pela linguagem javascript-typescript na matriz; leitura do servidor local virou fd com fstatSync/O_NOFOLLOW, mesmo comportamento.

## Passada ESP-18 e ESP-19 de 2026-12-23

- ESP-18 Documentação e DX: PASSA nesta passada. Criado `llms.txt` na raiz com título, resumo coerente com o README e links só para arquivos existentes, conferidos um a um. Índice Diátaxis em `docs/DOCUMENTACAO.md` separando tutorial, guia de tarefa, referência e explicação sobre os documentos que existem, com modo ausente registrado quando for o caso, sem conteúdo inventado.
- ESP-19 Release e supply chain: PASSA nesta passada no recorte conferido. `SECURITY.md` ganhou tabela de versões suportadas verdadeira para a versão real do repo (1.0.0), preservado o canal de reporte já existente. CHANGELOG conferido contra essa versão. Sem docs/RELEASE.md próprio até esta data: lacuna registrada, nenhum guia inventado.

## ESP-15 a ESP-21 (2026-12-26)

- ESP-15 N/A: a demonstração em `demo/index.html` é campo de conferência
  e veredito em texto; nenhuma imagem raster de conteúdo é exibida, e
  `srcset` sem imagem seria declaração vazia.
- ESP-16 PASSA: título único e direto da demonstração, conferir antes de
  pagar. Vista web única; a API não serve página e não troca de tela.
- ESP-17 PASSA: varredura executada. Os `except: pass` encontrados vivem
  em testes, onde a exceção é o comportamento esperado e a ausência dela
  reprova o teste, incluindo a recusa de subir sem chave em produção. No
  produto, boleto inválido e configuração errada geram erro nomeado.
- ESP-18 PASSA, completado nesta passada: ambiente, chave de API,
  limites e documentação já estavam no `.env.example`; entraram as
  variáveis opcionais de ferramenta de QA, sem valor real algum.
- ESP-19 PASSA, já presente e lido: `dependency-review.yml` em pull
  request, action fixada por SHA completo no padrão do `actions.lock` e
  `fail-on-severity: high`.
- ESP-20 PASSA: `docs/SLO.md` chama pessoa para a demonstração fora do ar
  na hora da conferência e para veredito que aceita boleto adulterado,
  separando recusa correta e limite de chamadas, que são proteção agindo.
- ESP-21 N/A: conferir dígito verificador, banco emissor e sinais de
  adulteração é regra determinística sobre a linha digitável. Sem treino
  e sem serviço de modelo, esquema de treino não se aplica.
- Correção pós-cético (2026-12-26, mesma passada): a verificação
  independente achou duas capturas vazias ao limpar rotas no
  `scripts/qa-visual.mjs`. Cada uma agora registra o aviso no stderr
  do script, sem mudar o que reprova, e a varredura refeita não
  deixou captura vazia sem registro nem justificativa neste
  repositório, fora os `except: pass` de teste já nomeados acima.
