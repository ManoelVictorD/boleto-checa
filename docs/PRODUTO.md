# Produto — boleto-checa — confira antes de pagar



## Persona
Quem sente a dor que este projeto resolve, no contexto de uso real
descrito no README. Sem persona inventada além do uso documentado.

## Métrica de sucesso
A tarefa principal conclui sem erro e sem vazamento: suíte verde,
console limpo, demonstração abrindo e fluxo principal executável de
ponta a ponta por um usuário novo seguindo o "Como usar".

## Critérios de aceite
- Fluxo principal funciona como documentado, com estados de erro claros.
- Nenhum dado sai do dispositivo/serviço sem necessidade declarada
  (ver PRIVACY.md quando aplicável).
- Acessível por teclado, com foco visível e movimento reduzido.
- Regressão coberta por teste automatizado no CI.

## Árvore de oportunidade e solução (OST)

Método de Teresa Torres (Product Talk), registrado em 2026-12-21 na
passada ESP-01. A North Star já declarada neste documento é a tarefa
principal concluir sem erro e sem vazamento; para este produto ela se
mede, como definição registrada e sem telemetria de uso, pelo número de
códigos conferidos até o veredito em sessões de teste acompanhadas e
pela suíte verde no CI. Nenhum código conferido é coletado para medir:
a privacidade é parte do resultado, não custo dele.

Resultado mensurável buscado: quem recebe uma guia de IPVA ou IPTU
suspeita consegue, antes de pagar, dizer se o recebedor bate com o
órgão esperado e o que fazer em seguida, sem enviar o código para
servidor algum na conferência pelo navegador.

Oportunidades do cliente, derivadas da dor documentada no README:

1. O dígito verificador válido cria falsa confiança: a guia falsa tem
   código de barras correto e mesmo assim paga o golpista.
2. O recebedor real fica escondido dentro do código: chave Pix, segmento
   de arrecadação e valor não aparecem em linguagem simples.
3. Quem confere não tem referência do esperado: sem dizer qual tributo
   e qual valor aguardava, divergência de recebedor passa despercebida.

Soluções comparadas para a oportunidade principal (a primeira):

| Solução | Como atacaria | Decisão e motivo |
|---|---|---|
| Abrir o código e cruzar com o esperado, com veredito explicado (adotada) | Recalcula dígitos, expõe recebedor, segmento e valor, compara com tributo e valor informados e devolve risco de 0 a 100 com próximos passos | Adotada: ataca a falsa confiança no ponto da decisão, roda no navegador sem enviar o código e também serve por linha de comando e API |
| Lista de bloqueio de chaves e contas conhecidas de golpe | Consultar base de recebedores denunciados antes do pagamento | Descartada: exige base viva e compartilhada, chega depois do primeiro golpe e não ajuda com chave nova do golpista |
| Orientação genérica de conferência manual no aplicativo do banco | Ensinar a pessoa a comparar nome do recebedor na tela de confirmação | Descartada como solução única: depende de atenção sob pressa e não mostra segmento, valor nem divergência com o esperado; continua como passo final recomendado no veredito |

Teste de suposição antes da próxima evolução: a suposição mais arriscada
é que o veredito em três níveis muda a decisão de quem ia pagar. Antes
de construir qualquer ampliação (por exemplo, leitura de imagem do
código), testar com os exemplos fictícios já clicáveis na demonstração,
incluindo o golpe de Pix com CPF cobrando IPVA, em sessões acompanhadas.
Limiar declarado como hipótese, antes do teste: pelo menos 8 de 10
participantes identificam o exemplo de golpe como não pague e explicam
o motivo com as próprias palavras. Abaixo disso, corrige-se a explicação
do veredito antes de adicionar funcionalidade nova.

## Classificação de Kano das funcionalidades

Método de Kano e outros (1984), baseline A158. Origem desta
classificação: hipótese registrada com evidência do README e do código,
sem amostra de usuários; coeficientes de satisfação e de insatisfação
só entram quando houver amostra com o par de perguntas funcional e
disfuncional. Regra de decisão: funcionalidade obrigatória incompleta
reprova o lançamento; indiferente e reversa não entram sem justificativa
registrada neste documento.

| Funcionalidade | Classe | Justificativa |
|---|---|---|
| Recalcular dígitos de boleto e de guia de arrecadação e conferir o CRC16 do Pix | Obrigatória | Sem isso não há conferência; a ausência destrói a promessa do produto |
| Expor recebedor, segmento e valor em linguagem simples | Obrigatória | É o dado que desmascara a guia falsa; escondido, o veredito vira opinião |
| Cruzar com tributo e valor esperados e apontar divergência | Desempenho | Quanto melhor o cruzamento, maior a confiança; chave CPF cobrando tributo já é tratada como golpe quase certo |
| Veredito em três níveis com risco explicado e próximos passos | Desempenho | Clareza do veredito é o que separa conferir de decidir |
| Conferência 100% no navegador, sem enviar o código | Atrativa | Quem chega esperando enviar o código a um servidor se surpreende com a privacidade; viraria obrigatória se a promessa pública mudar |
| API com lote de até 50 códigos e código de saída 2 para script | Atrativa | Encanta quem integra em rotina própria, sem ser esperado por quem só confere uma guia |
| Cadastro de conta para guardar histórico de códigos conferidos | Reversa | Guardar código que identifica a pessoa contraria a privacidade que sustenta o produto; fora, sem justificativa que supere esse custo |
| Notificação promocional de época de IPVA | Indiferente | Não muda a decisão de pagar ou não; fora até haver evidência de demanda |
