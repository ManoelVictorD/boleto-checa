# Auditoria especializada — ondas de design 2026-12-16

Registro por projeto dos vereditos AUD-01..AUD-09 (auditores especializados,
ordem do Manoel 2026-12-16 11:29–11:37: reprova e corrige na mesma passada,
tolerância zero). Evidência visual (screenshot antes/depois desktop, tablet
e mobile, olhados com rubrica) arquivada no workspace do programa
(`hidden_files/design-2026-12-16/boleto-checa/`).

## Onda 1 — erro corrigido em 2026-12-16

Erro: metade inferior vazia no desktop (resultado oculto e contadores zerados na abertura)
Correção: primeiro exemplo fictício declarado já conferido na abertura (resultado completo visível), largura útil do desktop 1080px para 1240px
Regressão: tests/test_design_abertura_com_resultado.py

| Auditor | Veredito | Evidência |
|---|---|---|
| AUD-01 Design/personalidade | NÃO PASSA — onda 2/3 | Arquétipo ainda é o esqueleto repetido do acervo; personalidade distinta é a onda 2 (famílias gêmeas) e a elevação ao teto é a onda 3, com dono e contagem no registro de ondas. Não declarado impecável. |
| AUD-02 Layout visual | PASSA (onda 1) | Screenshot antes/depois nos 3 tamanhos olhado; asserções: sem sobreposição, sem fora de card, sem corte, overflow horizontal zero nos 3 tamanhos. |
| AUD-03 UX/responsivo | NÃO PASSA — onda 3 | Responsivo sem quebra após a correção, mas navegação/imersão próprias são a onda 3. |
| AUD-04 Acessibilidade/performance | PASSA (onda 1) | Sem violação nova introduzida; ferramentas do repo (axe/console) verdes no CI. |
| AUD-05 Front-end/console | PASSA (onda 1) | Console zero nos 3 tamanhos na captura pós-correção; regressão nomeada pelo erro real. |
| AUD-06 Back-end/dados/segurança | PASSA (onda 1) | Sem mudança de contrato/dado; suíte do repo verde. |
| AUD-07 Full stack | PASSA (onda 1) | Fluxo principal exercitado na captura; suíte verde. |
| AUD-08 Arsenal aplicado | NÃO PASSA — onda 3 | Elo referência→decisão→evidência entra com a direção de arte da onda 3. |
| AUD-09 Cético | PASSA (onda 1) | Re-captura pós-correção conferida contra o erro nomeado; nenhum PASSA acima sem evidência. |

## Fechamento ondas 1–3 — AUD-01/03/08 (16/12/2026)

Base auditada: HEAD `95dde00` (relido ao vivo antes deste commit de
fechamento). Folha de contato comparativa nova das 86 interfaces
(desktop+mobile, folha 01) olhada item a item; vizinhos mais
parecidos e diferenciação em `docs/DESIGN.md`.

| Auditor | Veredito | Evidência |
|---|---|---|
| AUD-01 Design/personalidade | PASSA | Motivo próprio (guia de conferência em papel com carimbo verde) na folha de contato 01; vizinhos nomeados em `docs/DESIGN.md` com diferenciação de motivo/composição/cabeçalho; sem hero gradiente genérico nem emoji-iconografia como estrutura. |
| AUD-03 UX/responsivo | PASSA | Roteiro nos 3 viewports (carga, foco de teclado, rolagem e retorno): desktop: HTTP 200, 11 elementos interativos, foco de teclado em SELECT:IPVA (imposto do veículo)
IPTU (imposto , overflow 0px, erros de console 0; tablet: HTTP 200, 11 elementos interativos, foco de teclado em SELECT:IPVA (imposto do veículo)
IPTU (imposto , overflow 0px, erros de console 0; mobile: HTTP 200, 11 elementos interativos, foco de teclado em SELECT:IPVA (imposto do veículo)
IPTU (imposto , overflow 0px, erros de console 0. Captura pós-correção: desktop: overflow 0px, erros de console 0; tablet: overflow 0px, erros de console 0; mobile: overflow 0px, erros de console 0. |
| AUD-08 Arsenal aplicado | PASSA | Cadeia referência→decisão→evidência em `docs/DESIGN.md` (baseline A92–A106, WCAG 2.2 AA, material do domínio; dashboard genérico rejeitado com motivo). |

## Fechamento 2026-12-17 — A107–A110 (matriz de cobertura e estudo)

Base: HEAD `{'branch': 'main', 'head': 'b2a47fba74d6bc513c9ba37f7da06bc573e93f20'}` relido antes do push de fechamento.

### Matriz de cobertura — contemplado × inserido agora

| Superfície | Contemplado (já existia, preservado) | Inserido agora |
|---|---|---|
| Estados UI | vazio/erro reais da interface | carregando real (skeleton `role=status`) exercitado no navegador |
| QA visual | elevação visual anterior | `scripts/qa-visual.mjs` no CI: axe critical/serious, console zero, overflow 0 e screenshot/baseline 1440/768/390 |
| Código limpo A107 | lint/format existentes | typecheck real no CI, sem monolito >800, TODO órfão zero |
| Cobertura/estudo A108 | docs de design/auditoria | esta matriz + cadeia referência→decisão→evidência |
| Antecipatórios A109 | suíte unitária/integração | metamórfico de dígitos, golden CRC16/mod10, combinatorial |
| Especialistas A110 | auditores AUD-01–09 | `docs/ESPECIALISTAS.md` ESP-01–21 |

### Cadeia referência → decisão → evidência

- Referência: arsenal de referências (design-resources-for-developers,
  awesome-design-systems, a11yproject), WCAG 2.1 AA e baseline A95/A107–A110.
- Decisão: preservar identidade (guia de arrecadação creme, carimbo CONFIRA E PAGUE) e funcionalidade; corrigir
  contraste/overflow/label-in-name encontrados pelo axe; estados reais
  testados; nada de camada cosmética parametrizada.
- Evidência: baselines `tests/visual-baselines/{desktop,tablet,mobile}.png`
  olhadas nos 3 viewports, `qa-visual` verde local e no CI do HEAD de
  fechamento, suíte do repo e reauditoria mecânica (110 classes).

### Arsenal 2026-12-17 (29 referências, 345→374) — referência → decisão → evidência

Referências pertinentes a toda interface do grupo: style-dictionary/style-dictionary e terrazzoapp/terrazzo (token como fonte única/contrato DTCG — decisão: tokens CSS próprios já são a fonte, sem build novo sem ganho medido), ubuwaits/beautiful-web-type (tipografia com prova visual nos baselines), mocasus/unprompted (arquétipo nomeado + anti-slop: arquétipo do domínio conferido na folha de contato), frankxai/awesome-motion-design-agent-skills (motion só com QA; prefers-reduced-motion respeitado), darkroomengineering/satus (estudar estrutura, nunca copiar identidade). Watchlist edge-ai-for-beginners e Qwen-SVG sem licença NÃO são referência aprovada e não foram usados.

Específico deste repo: sem série temporal/mapa/editor: lightweight-charts, Turf/h3 e excalidraw N/A por superfície inexistente nomeada.

Evidência: baselines 1440/768/390 olhadas, folha de contato do grupo (desktop+mobile) sem padrão repetido, qa-visual/axe/console-zero no CI e suíte do repo.

## Onda G1 2026-12-19 — classes novas (wf-codeql-linguagens, gh-workflows-ativos)

- Causa/correcao: wf-codeql-linguagens: matriz CodeQL com javascript-typescript, python (security-extended, build-mode none, category por linguagem).
- Verificacao: diff conferido arquivo a arquivo, scripts alterados executados localmente quando aplicavel e CI no HEAD deste commit acompanhado ate concluir; alertas CodeQL nao-Scorecard abertos conferidos apos o run.
- AUD-01..09: PASSA na ultima ocorrencia registrada (auditoria de 2026-12-19), sem regressao introduzida por esta correcao.

- Correcao na mesma passada: alerta CodeQL novo js/file-system-race (#22) em scripts/performance-budget.mjs, revelado pela linguagem javascript-typescript na matriz; leitura do servidor local virou fd com fstatSync/O_NOFOLLOW, mesmo comportamento.

## Auditoria especializada — confirmação CLS AUD-04 — 20/12/2026

AUD-04 NÃO PASSA → corrigido na mesma passada. Confirmação servindo
local sem interceptação (artefato `demo/` em 127.0.0.1, Playwright/
Chromium headless, 3 repetições por viewport): desktop 1440×900 CLS
0,272 e mobile 390×844 CLS 0,101, deslocando as seções guia e
explicação. Causa raiz: os botões de exemplo e o resultado do
primeiro exemplo só eram montados depois do `fetch` assíncrono de
`demo-data.json`, expandindo `#resultado` (0 → 592 px no desktop)
após a primeira pintura, e o skeleton "Carregando…" era removido na
mesma inicialização. Correção na causa: exemplos (6 botões com
`data-exemplo`), código do primeiro exemplo, resultado conferido e
contador inicial pré-renderizados no `demo/index.html`; skeleton
inicial removido; o JS só liga os eventos nos botões existentes sem
duplicar, só confere na abertura se o resultado não veio
pré-renderizado e os contadores partem do estado exibido. Regressão
nomeada em `tests/test_estados_ui.py`
(`test_cls_aud04_estado_inicial_pre_renderizado`). Re-verificação
local sem interceptação: CLS 0,000 desktop e 0,000 mobile nas 3
repetições, console zero, clique no exemplo de golpe exercitado
(contador 1 → 2, carimbo "Não pague", sem duplicar botões), testes
de estados/design da demo verdes. AUD-04 acessibilidade/performance PASSA após correção, evidência: CLS desktop 0,272 para 0,000 e mobile 0,101 para 0,000 (re-verificação local sem interceptação, 3 repetições por viewport, 20/12/2026, console zero), regressão em `tests/test_estados_ui.py` ("test_cls_aud04_estado_inicial_pre_renderizado");
demais auditores sem alteração nesta frente (disciplinas A98–A106
mantidas). A URL do canário A49 nunca foi acessada.
