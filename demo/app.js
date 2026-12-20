/* boleto-checa — conferência 100% no navegador (mesmas regras da API Python).
   Nenhum código sai desta página. */
"use strict";

const BANCOS = {"001":"Banco do Brasil","033":"Santander","041":"Banrisul","070":"BRB","077":"Inter","104":"Caixa Econômica Federal","208":"BTG Pactual","212":"Banco Original","237":"Bradesco","260":"Nubank","290":"PagBank","323":"Mercado Pago","336":"C6 Bank","341":"Itaú","380":"PicPay","422":"Safra","623":"Pan","655":"Neon (Votorantim)","735":"Neon Pagamentos","748":"Sicredi","756":"Sicoob","021":"Banestes","025":"Alfa","037":"Banpará","047":"Banese","085":"Ailos","099":"Uniprime","136":"Unicred","197":"Stone","218":"BS2","246":"ABC Brasil","318":"BMG","364":"Gerencianet (Efi)","403":"Cora","461":"Asaas"};
const SEGMENTOS = {"1":"Prefeituras (IPTU, ISS e taxas municipais)","2":"Saneamento (água e esgoto)","3":"Energia elétrica e gás","4":"Telecomunicações","5":"Órgãos governamentais (IPVA, multas e taxas)","6":"Carnês e assemelhados","7":"Multas de trânsito","9":"Outros"};
const TERMOS_ORGAO = ["PREFEITURA","MUNICIPIO","SECRETARIA","SEFAZ","FAZENDA","DETRAN","ESTADO","GOVERNO","RECEITA","TESOURO","FUNDO","AUTARQUIA","DEPARTAMENTO"];

function mod10(campo){let total=0,peso=2;for(let i=campo.length-1;i>=0;i--){const p=Number(campo[i])*peso;total+=Math.floor(p/10)+(p%10);peso=peso===2?1:2;}const r=total%10;return r===0?0:10-r;}
function mod11Boleto(s){let total=0,peso=2;for(let i=s.length-1;i>=0;i--){total+=Number(s[i])*peso;peso=peso===9?2:peso+1;}const dv=11-(total%11);return (dv===0||dv===10||dv===11)?1:dv;}
function mod11Arrec(s){let total=0,peso=2;for(let i=s.length-1;i>=0;i--){total+=Number(s[i])*peso;peso=peso===9?2:peso+1;}const r=total%11;if(r===0||r===1)return 0;if(r===10)return 1;return 11-r;}
function crc16(texto){const bytes=new TextEncoder().encode(texto);let crc=0xFFFF;for(let i=0;i<bytes.length;i++){crc^=bytes[i]<<8;for(let b=0;b<8;b++){crc=(crc&0x8000)?((crc<<1)^0x1021)&0xFFFF:(crc<<1)&0xFFFF;}}return crc.toString(16).toUpperCase().padStart(4,"0");}
function reais(centavos){return "R$ "+(centavos/100).toLocaleString("pt-BR",{minimumFractionDigits:2,maximumFractionDigits:2});}
function semAcento(s){return s.normalize("NFKD").replace(/[̀-ͯ]/g,"");}
function dvDoc(base,pesos){let soma=0;for(let i=0;i<base.length;i++)soma+=Number(base[i])*pesos[i];const r=soma%11;return r<2?0:11-r;}
function cpfValido(d){if(d.length!==11||/^(\d)\1+$/.test(d))return false;return dvDoc(d.slice(0,9),[10,9,8,7,6,5,4,3,2])===Number(d[9])&&dvDoc(d.slice(0,10),[11,10,9,8,7,6,5,4,3,2])===Number(d[10]);}
function cnpjValido(d){if(d.length!==14||/^(\d)\1+$/.test(d))return false;const p1=[5,4,3,2,9,8,7,6,5,4,3,2];return dvDoc(d.slice(0,12),p1)===Number(d[12])&&dvDoc(d.slice(0,13),[6].concat(p1))===Number(d[13]);}

function fechar(r){
  let risco=Math.min(100,r.achados.reduce((s,a)=>s+a.peso,0));
  if(!r.valido)risco=Math.max(risco,85);
  r.risco=risco;
  if(!r.valido||risco>=60||r.achados.some(function(a){return a.nivel==="perigo"&&a.peso>=40;})){r.veredito="nao_pague";r.carimbo="Não pague";r.classe="perigo";
    r.resumo="Não pague este código. Algo aqui não fecha — confira direto no site ou no aplicativo oficial do órgão (IPVA/IPTU) antes de qualquer pagamento.";}
  else if(risco>=25){r.veredito="atencao";r.carimbo="Atenção";r.classe="atencao";
    r.resumo="O código é bem-formado, mas tem sinais de alerta. Antes de pagar, confira o nome de quem recebe na tela de confirmação do seu banco.";}
  else{r.veredito="pode_conferir";r.carimbo="Confira e pague";r.classe="ok";
    r.resumo="Nenhum sinal de golpe foi encontrado na estrutura. Mesmo assim, na tela de confirmação do banco, confira se quem recebe é mesmo o órgão esperado: dígito verificador certo não garante que o recebedor é o verdadeiro.";}
  return r;
}
function achado(codigo,nivel,titulo,explicacao,peso){return{codigo,nivel,titulo,explicacao,peso};}

function analisarBoleto(digitos){
  let linha,barras;
  if(digitos.length===44){barras=digitos;const cl=barras.slice(19,44);const c1=barras.slice(0,4)+cl.slice(0,5),c2=cl.slice(5,15),c3=cl.slice(15,25);
    linha=c1+mod10(c1)+c2+mod10(c2)+c3+mod10(c3)+barras[4]+barras.slice(5,19);}
  else{linha=digitos;const cl=linha.slice(4,9)+linha.slice(10,20)+linha.slice(21,31);
    barras=linha.slice(0,4)+linha[32]+linha.slice(33,47)+cl;}
  const banco=barras.slice(0,3),moeda=barras[3],dvGeral=Number(barras[4]);
  const fator=Number(barras.slice(5,9)),centavos=Number(barras.slice(9,19));
  const achados=[];let blocosOk=true;
  [["1º bloco",linha.slice(0,9),linha[9]],["2º bloco",linha.slice(10,20),linha[20]],["3º bloco",linha.slice(21,31),linha[31]]].forEach(function(b){
    if(mod10(b[1])!==Number(b[2])){blocosOk=false;achados.push(achado("dv_bloco","perigo","O dígito de conferência do "+b[0]+" não fecha","Alguém alterou ou digitou errado um número deste bloco. Boleto legítimo nunca tem esse erro — não pague e peça a guia de novo no canal oficial.",45));}});
  const geralOk=mod11Boleto(barras.slice(0,4)+barras.slice(5,44))===dvGeral;
  if(!geralOk)achados.push(achado("dv_geral","perigo","O dígito verificador geral não fecha","O código foi adulterado ou montado errado. Não pague.",50));
  if(blocosOk&&geralOk)achados.push(achado("dv_ok","ok","Todos os dígitos verificadores fecham","Isso prova que o código foi bem montado — mas NÃO prova que o dinheiro vai para o órgão certo. Golpista também monta código com dígito certo; o que denuncia o golpe é o nome de quem recebe.",0));
  if(moeda!=="9")achados.push(achado("moeda","perigo","Moeda diferente de real","O código de moeda é "+moeda+" (o real é 9). Boleto brasileiro legítimo usa 9.",40));
  const nomeBanco=BANCOS[banco];
  if(!nomeBanco)achados.push(achado("banco_desconhecido","atencao","Banco emissor "+banco+" fora da lista conhecida","Pode ser banco pequeno legítimo, mas para IPVA/IPTU o esperado é banco conhecido ou arrecadação do órgão. Confira o recebedor com atenção redobrada.",20));
  if(centavos===0)achados.push(achado("valor_aberto","atencao","Valor em aberto (R$ 0,00 no código)","Quem paga digita o valor. Em guia de IPVA/IPTU o valor vem fechado; valor aberto é sinal clássico de golpe.",30));
  let vencimento="sem vencimento";
  if(fator>0){const antigo=Date.UTC(1997,9,7)+fator*86400000;
    const novo=fator>=1000?Date.UTC(2025,1,22)+(fator-1000)*86400000:null;
    const hoje=Date.now();
    const base=(novo!==null&&Math.abs(novo-hoje)<=Math.abs(antigo-hoje))?novo:antigo;
    vencimento=new Date(base).toLocaleDateString("pt-BR",{timeZone:"UTC"});
    if(base<hoje-180*86400000)achados.push(achado("vencido_antigo","atencao","Vencimento muito antigo","O vencimento é "+vencimento+". Guia de tributo do ano não vence há tanto tempo — pode ser código reaproveitado.",15));}
  return fechar({tipo:"Boleto bancário",valido:blocosOk&&geralOk&&moeda==="9",achados:achados,
    valorCentavos:centavos,
    campos:[["Banco emissor",banco+" — "+(nomeBanco||"não identificado")],["Moeda",moeda==="9"?"Real (9)":moeda],
      ["Vencimento",vencimento+" (fator "+fator+")"],["Valor",reais(centavos)],
      ["Código de barras",barras],["Linha digitável",linha]]});
}

function analisarArrecadacao(digitos){
  let barras,blocos=[];
  if(digitos.length===48){for(let i=0;i<48;i+=12)blocos.push([digitos.slice(i,i+11),digitos[i+11]]);
    barras=blocos.map(function(b){return b[0];}).join("");}
  else barras=digitos;
  const segmento=barras[1],tipoValor=barras[2],dvGeral=Number(barras[3]);
  const centavos=Number(barras.slice(4,15)),empresa=barras.slice(15,19);
  const usaMod10=(tipoValor==="6"||tipoValor==="7");
  const achados=[];let blocosOk=true;
  blocos.forEach(function(b,i){const esp=usaMod10?mod10(b[0]):mod11Arrec(b[0]);
    if(esp!==Number(b[1])){blocosOk=false;achados.push(achado("dv_bloco","perigo","O dígito de conferência do bloco "+(i+1)+" não fecha","Número alterado ou digitado errado. Guia legítima nunca tem esse erro.",45));}});
  const semDv=barras.slice(0,3)+barras.slice(4,44);
  const geralOk=(usaMod10?mod10(semDv):mod11Arrec(semDv))===dvGeral;
  if(!geralOk)achados.push(achado("dv_geral","perigo","O dígito verificador geral não fecha","O código foi adulterado ou montado errado. Não pague.",50));
  if(blocosOk&&geralOk)achados.push(achado("dv_ok","ok","Todos os dígitos verificadores fecham","Estrutura correta de guia de arrecadação. Ainda assim, confira quem recebe na tela do banco — dígito certo não garante recebedor certo.",0));
  if(!["6","7","8","9"].includes(tipoValor))achados.push(achado("tipo_valor","perigo","Tipo de valor inválido","O identificador de valor é "+tipoValor+"; o válido é 6, 7, 8 ou 9.",40));
  if(tipoValor==="7"||tipoValor==="9")achados.push(achado("valor_referencia","atencao","Valor de referência (não é o valor final)","Neste tipo de guia o número no código não é o valor a pagar — confira o valor na tela do banco com o documento oficial.",15));
  if(centavos===0)achados.push(achado("valor_aberto","atencao","Valor zerado no código","Guia de IPVA/IPTU traz o valor fechado. Valor zerado é sinal de alerta.",30));
  if(!SEGMENTOS[segmento])achados.push(achado("segmento","perigo","Segmento de arrecadação desconhecido","O segmento "+segmento+" não existe na tabela oficial.",40));
  return fechar({tipo:"Guia de arrecadação",valido:blocosOk&&geralOk&&!!SEGMENTOS[segmento]&&["6","7","8","9"].includes(tipoValor),
    achados:achados,valorCentavos:centavos,segmento:segmento,
    campos:[["Tipo","Guia de arrecadação (órgão/concessionária)"],
      ["Segmento",segmento+" — "+(SEGMENTOS[segmento]||"desconhecido")],
      ["Valor",reais(centavos)],["Código do órgão/empresa",empresa],["Código de barras",barras]]});
}

function lerTlv(texto){const campos={};let i=0;
  while(i<texto.length){if(i+4>texto.length)return null;
    const tag=texto.slice(i,i+2),tamTxt=texto.slice(i+2,i+4);
    if(!/^[0-9][0-9]$/.test(tag)||!/^[0-9][0-9]$/.test(tamTxt))return null;
    const tam=Number(tamTxt);
    const valor=texto.slice(i+4,i+4+tam);if(valor.length!==tam)return null;
    if(Object.prototype.hasOwnProperty.call(campos,tag))return null;
    if(tag==="63"&&(tam!==4||i+4+tam!==texto.length))return null;
    campos[tag]=valor;i+=4+tam;}
  return i===texto.length?campos:null;}
function achadoObrigatorio(campo,detalhe){return achado("campo_obrigatorio","perigo","Campo obrigatório do Pix ausente ou inválido: "+campo,detalhe+" Pix legítimo de banco/órgão sempre traz esse campo. Não pague.",45);}

function classificarChave(chave){
  if(/^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(chave))return["aleatória (EVP)",true];
  if(/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(chave)&&chave.length<=77&&!chave.includes(".."))return["e-mail",true];
  if(/^\+55[1-9][0-9]9[0-9]{8}$/.test(chave))return["telefone",true];
  if(/^\d{14}$/.test(chave))return["CNPJ",cnpjValido(chave)];
  if(/^\d{11}$/.test(chave))return["CPF",cpfValido(chave)];
  return["desconhecida",false];
}

function urlDinamicaHostil(url){
  let resto=url;
  const sep=url.indexOf("://");
  if(sep>=0){const esquema=url.slice(0,sep).toLowerCase();resto=url.slice(sep+3);
    if(esquema!=="https")return "o endereço usa "+esquema+":// em vez de https";}
  const autoridade=resto.split(/[/?#]/)[0];
  if(autoridade.includes("@"))return "o endereço traz usuário/senha antes do @ (o site real é o que vem depois)";
  let host=autoridade;
  if(host.startsWith("["))return "o endereço é um IP literal, não um domínio";
  if(host.includes(":")){const i=host.lastIndexOf(":");const porta=host.slice(i+1);host=host.slice(0,i);
    if(!/^\d+$/.test(porta)||Number(porta)!==443)return "o endereço usa porta fora do padrão https (443)";}
  host=host.toLowerCase().replace(/\.+$/,"");
  if(!host||!host.includes("."))return "o endereço não traz um domínio completo";
  if(/^[0-9]{1,3}(\.[0-9]{1,3}){3}$/.test(host)||/^0[xX][0-9a-fA-F]+$/.test(host))return "o endereço é um IP literal, não um domínio";
  if(host==="localhost"||/\.(localhost|local|internal|lan|home)$/.test(host))return "o endereço aponta para rede interna/localhost";
  if(!/^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/.test(host))return "o domínio do endereço tem formato estranho";
  return null;
}
function analisarPix(texto,tributo){
  tributo=String(tributo||"").trim().toLowerCase();
  const campos=lerTlv(texto);
  if(!campos||!campos["00"])return fechar({tipo:"Pix copia e cola",valido:false,campos:[],
    achados:[achado("formato","perigo","Este texto não é um Pix copia e cola válido","A estrutura do código está quebrada (ou há campo repetido, truque para o banco ler um recebedor e você ver outro). Não pague; gere o código de novo no canal oficial do órgão.",60)]});
  const achados=[];
  const crcOk=texto.slice(-8,-4)==="6304"&&texto.slice(-4).toUpperCase()===crc16(texto.slice(0,-4));
  if(!crcOk)achados.push(achado("crc","perigo","O código de conferência (CRC) não fecha","Alguém alterou o código depois que ele foi gerado — é exatamente o que acontece quando trocam a chave Pix de uma guia verdadeira. Não pague.",55));
  let obrigatoriosOk=true;
  if(campos["00"]!=="01"){obrigatoriosOk=false;achados.push(achadoObrigatorio("formato (00)","O campo 00 deveria ser '01'."));}
  const conta=campos["26"]?lerTlv(campos["26"]):null;
  if(!conta){obrigatoriosOk=false;achados.push(achadoObrigatorio("conta do recebedor (26)","Falta a conta Pix do recebedor."));}
  const contaOk=conta||{};
  const gui=contaOk["00"]||"",chave=contaOk["01"]||"",urlDinamica=contaOk["25"]||"";
  if(gui.toLowerCase()!=="br.gov.bcb.pix"){obrigatoriosOk=false;achados.push(achado("gui","perigo","Identificador Pix incorreto","O código deveria trazer br.gov.bcb.pix e traz '"+(gui||"nada")+"'.",45));}
  if(!chave&&!urlDinamica){obrigatoriosOk=false;achados.push(achadoObrigatorio("chave Pix (26/01)","O código não diz para qual chave o dinheiro vai."));}
  if(chave&&urlDinamica){obrigatoriosOk=false;achados.push(achadoObrigatorio("chave e endereço dinâmico ao mesmo tempo (26/01 + 26/25)","Pix legítimo traz chave OU endereço de cobrança, nunca os dois."));}
  if(!/^[0-9]{4}$/.test(campos["52"]||"")){obrigatoriosOk=false;achados.push(achadoObrigatorio("categoria (52)","Falta a categoria do recebedor."));}
  if(campos["53"]!=="986"){obrigatoriosOk=false;achados.push(achadoObrigatorio("moeda (53)","A moeda do Pix brasileiro é 986 (real)."));}
  if(campos["58"]!=="BR"){obrigatoriosOk=false;achados.push(achadoObrigatorio("país (58)","O país do Pix brasileiro é BR."));}
  const nome=campos["59"]||"",cidade=campos["60"]||"",valorTxt=campos["54"]||"";
  if(!nome.trim()){obrigatoriosOk=false;achados.push(achadoObrigatorio("nome do recebedor (59)","O código não diz quem recebe."));}
  if(!cidade.trim()){obrigatoriosOk=false;achados.push(achadoObrigatorio("cidade do recebedor (60)","Falta a cidade do recebedor."));}
  if(nome.length>25||cidade.length>15)achados.push(achado("nome_longo","atencao","Nome/cidade do recebedor acima do tamanho do padrão Pix","O padrão limita nome a 25 e cidade a 15 caracteres; banco pode mostrar cortado e esconder parte do nome.",15));
  const adicional=campos["62"]?lerTlv(campos["62"]):{};
  if(campos["62"]&&!adicional){obrigatoriosOk=false;achados.push(achadoObrigatorio("dados adicionais (62)","O campo 62 está quebrado ou repetido."));}
  const txid=(adicional||{})["05"]||"";
  if(txid&&!/^(\*\*\*|[A-Za-z0-9]{1,25})$/.test(txid))achados.push(achado("txid_estranho","atencao","Identificador (txid) fora do padrão","Txid legítimo usa só letras e números (até 25) ou '***'.",15));
  const classe=chave?classificarChave(chave):["ausente",false];
  const tipoChave=classe[0],docOk=classe[1];
  if(urlDinamica&&!chave){const motivoHostil=urlDinamicaHostil(urlDinamica);
    if(motivoHostil)achados.push(achado("dinamico_hostil","perigo","Endereço do Pix dinâmico é hostil","Não pague: "+motivoHostil+". Cobrança dinâmica legítima mora num domínio https do recebedor ou do banco dele — endereço assim é montado para o recebedor real só aparecer depois.",45));}
  if(urlDinamica&&!chave)achados.push(achado("dinamico","atencao","Pix dinâmico (cobrança via endereço externo)","O recebedor só aparece depois que o banco consulta o endereço do código. Confira nome e CNPJ na tela de confirmação antes de concluir.",15));
  if(chave&&tipoChave==="desconhecida")achados.push(achado("chave_estranha","perigo","Chave Pix em formato estranho","A chave não é CPF, CNPJ, e-mail, telefone nem chave aleatória válida.",40));
  if(chave&&(tipoChave==="CPF"||tipoChave==="CNPJ")&&!docOk)achados.push(achado("documento_invalido","perigo","O "+tipoChave+" da chave não é válido","Os dígitos de conferência do documento não fecham — chave montada à mão.",45));
  if(tributo==="ipva"||tributo==="iptu"){
    if(tipoChave==="CPF")achados.push(achado("cpf_tributo","perigo","Tributo cobrado em chave CPF de pessoa física",tributo.toUpperCase()+" é pago ao Estado/prefeitura, nunca a uma pessoa. Chave CPF aqui é golpe quase certo.",55));
    else if(tipoChave==="e-mail"||tipoChave==="telefone")achados.push(achado("chave_pessoal_tributo","perigo","Tributo cobrado em chave "+tipoChave+" pessoal",tributo.toUpperCase()+" é pago ao Estado/prefeitura, nunca a uma pessoa. Chave "+tipoChave+" aqui é golpe quase certo, mesmo com nome de órgão escrito no código — o nome é texto livre de quem montou o Pix.",55));
    else if(tipoChave==="CNPJ"&&docOk)achados.push(achado("cnpj_tributo_conferir","atencao","Confira se o CNPJ da chave é mesmo o do órgão","O nome do recebedor é texto livre de quem gerou o código e não prova nada. Na tela de confirmação do banco, o CNPJ tem que ser o do órgão que cobra o "+tributo.toUpperCase()+" — qualquer outro CNPJ é golpe com nome forjado.",15));
    else if(tipoChave==="aleatória (EVP)")achados.push(achado("evp_tributo","atencao","Chave aleatória para tributo","Órgãos públicos costumam cobrar com chave CNPJ identificável. Confira o recebedor na tela do banco: tem que ser o órgão.",25));
    const nomeNorm=semAcento(nome).toUpperCase();
    if(nome&&!TERMOS_ORGAO.some(function(t){return nomeNorm.includes(t);}))
      achados.push(achado("recebedor_nao_orgao","perigo","O recebedor não parece ser um órgão público","Quem recebe é '"+nome+"'. Para "+tributo.toUpperCase()+", o esperado é prefeitura, secretaria da fazenda, Detran ou similar.",45));
  }
  let valorCentavos=null,valorOk=true;
  if(valorTxt){
    if(!/^[0-9]{1,12}\.[0-9]{2}$/.test(valorTxt)){valorOk=false;achados.push(achado("valor_invalido","perigo","Valor fora do formato do Pix","O campo de valor deveria ser como '987.65' (ponto, duas casas, sem sinal nem expoente). Valor estranho é código montado à mão.",45));}
    else{const partes=valorTxt.split(".");valorCentavos=Number(partes[0])*100+Number(partes[1]);
      if(valorCentavos<=0||valorCentavos>99999999999){valorOk=false;valorCentavos=null;achados.push(achado("valor_invalido","perigo","Valor zerado, negativo ou absurdo no código","Guia legítima cobra um valor positivo e plausível.",45));}}
  }
  else achados.push(achado("sem_valor","atencao","Código sem valor fechado","Você digita quanto paga. Guia de tributo traz o valor fechado.",20));
  const estrutural=crcOk&&obrigatoriosOk&&valorOk;
  if(estrutural)achados.push(achado("crc_ok","ok","CRC e estrutura do Pix fecham","O código não foi alterado depois de gerado. Isso não garante que a chave é do órgão — confira o recebedor abaixo.",0));
  const chaveExibicao=tipoChave==="CNPJ"?chave.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/,"$1.$2.$3/$4-$5"):(chave||urlDinamica);
  return fechar({tipo:"Pix copia e cola",valido:estrutural,
    achados:achados,valorCentavos:valorCentavos,
    campos:[["Recebedor",nome||"(não informado)"],["Cidade do recebedor",cidade||"(não informada)"],
      ["Chave Pix",(chaveExibicao||"(dinâmico)")+" (tipo: "+tipoChave+")"],
      ["Valor",valorCentavos===null?"em aberto":reais(valorCentavos)],
      ["Identificador (txid)",txid||"(sem txid)"],["CRC de conferência",crcOk?"fecha":"NÃO fecha"]]});
}

function parseValorEsperadoCentavos(bruto){
  let texto=String(bruto||"").trim().replace(/^R\$\s*/,"");
  if(!texto)return null;
  if(texto.includes(",")){
    if(!/^([0-9]{1,3}(\.[0-9]{3})*,[0-9]{2}|[0-9]+,[0-9]{2})$/.test(texto))return null;
    texto=texto.replace(/\./g,"").replace(",",".");
  }else if(/^[0-9]+\.[0-9]{2}$/.test(texto)){
    /* decimal com ponto: mantém */
  }else if(/^[0-9]{1,3}(\.[0-9]{3})+$/.test(texto)){
    texto=texto.replace(/\./g,"");
  }else if(!/^[0-9]+$/.test(texto))return null;
  const partes=texto.split(".");
  const centavos=Number(partes[0])*100+(partes[1]?Number(partes[1]):0);
  return centavos>0&&centavos<=99999999999?centavos:null;
}
function verificar(codigo,tributo,valorEsperadoTxt){
  tributo=String(tributo||"").trim().toLowerCase();
  let texto=(codigo||"").trim();
  const compacto=texto.replace(/\s+/g,"");
  if(/^[0-9.\-]+$/.test(compacto))texto=compacto;
  let resultado;
  if(!texto||texto.length>2000){
    resultado=fechar({tipo:"Código não reconhecido",valido:false,campos:[],
      achados:[achado("vazio","perigo","Nenhum código válido foi informado","Cole a linha digitável (47/48 números) ou o Pix copia e cola completo para conferir.",60)]});
  }else if(texto.startsWith("000201")||texto.toLowerCase().includes("br.gov.bcb.pix")){
    resultado=analisarPix(texto,tributo);
  }else{
    const digitos=texto.replace(/\D/g,"");
    const limpo=texto.replace(/[\s.-]/g,"");
    if(digitos===limpo&&(digitos.length===47||(digitos.length===44&&!digitos.startsWith("8"))))
      resultado=analisarBoleto(digitos);
    else if(digitos===limpo&&(digitos.length===48||(digitos.length===44&&digitos.startsWith("8"))))
      resultado=analisarArrecadacao(digitos);
    else if(digitos===limpo)
      resultado=fechar({tipo:"Código não reconhecido",valido:false,campos:[],
        achados:[achado("tamanho","perigo","Código com "+digitos.length+" números — tamanho não reconhecido","Linha digitável de boleto tem 47 números; guia de órgão (IPVA/IPTU) tem 48; código de barras tem 44. Confira se copiou o código inteiro.",60)]});
    else
      resultado=fechar({tipo:"Código não reconhecido",valido:false,campos:[],
        achados:[achado("formato","perigo","Formato não reconhecido","Isto não parece linha digitável nem Pix copia e cola. Não pague por este texto.",60)]});
  }
  // Cruzamento com o contexto (mesmas regras da API).
  if(!["","ipva","iptu","outro"].includes(tributo))
    resultado.achados.push(achado("contexto_invalido","perigo","Tributo informado não reconhecido","Sem o contexto certo a conferência perde a proteção principal.",40));
  if(resultado.tipo==="Guia de arrecadação"&&(tributo==="ipva"||tributo==="iptu")){
    const esperado=tributo==="iptu"?["1","5"]:["5","7"];
    if(!esperado.includes(resultado.segmento))
      resultado.achados.push(achado("segmento_tributo","perigo","Segmento não combina com "+tributo.toUpperCase(),
        "Esta guia é do segmento "+resultado.segmento+", mas "+tributo.toUpperCase()+" é cobrado pelos segmentos "+esperado.join(" ou ")+".",40));
  }
  if(resultado.tipo==="Boleto bancário"&&(tributo==="ipva"||tributo==="iptu"))
    resultado.achados.push(achado("boleto_bancario_tributo","atencao",tributo.toUpperCase()+" em boleto bancário comum",
      "A maioria dos Estados/prefeituras cobra por guia de arrecadação (começa com 8) ou Pix do órgão. Boleto bancário comum pode ser legítimo em alguns municípios, mas exige conferir o recebedor com atenção total.",20));
  if(String(valorEsperadoTxt||"").trim()&&resultado.valorCentavos!==null&&resultado.valorCentavos!==undefined){
    const esperadoCentavos=parseValorEsperadoCentavos(valorEsperadoTxt);
    if(esperadoCentavos===null)
      resultado.achados.push(achado("valor_esperado_invalido","perigo","Valor esperado ilegível","Informe o valor oficial como 1.234,56 ou 1234.56. Do jeito que veio, não deu para cruzar com o valor do código.",40));
    else if(Math.abs(resultado.valorCentavos-esperadoCentavos)>1)
      resultado.achados.push(achado("valor_divergente","perigo","O valor não bate com o esperado",
        "O código cobra "+reais(resultado.valorCentavos)+" e o valor oficial que você informou é "+reais(esperadoCentavos)+". Divergência de valor é sinal de golpe ou de guia errada.",45));
    else
      resultado.achados.push(achado("valor_confere","ok","O valor bate com o esperado","O valor do código é igual ao valor oficial informado.",0));
  }
  return fechar(resultado);
}

/* ---------- interface ---------- */
const contadores={total:Number(el("contador-total").textContent)||0,alertas:Number(el("contador-alertas").textContent)||0,bloqueados:Number(el("contador-bloqueados").textContent)||0};
function el(id){return document.getElementById(id);}
function mostrar(resultado){
  el("resultado").hidden=false;
  el("resultado-tipo").textContent=resultado.tipo;
  el("resultado-resumo").textContent=resultado.resumo;
  const carimbo=el("carimbo");
  carimbo.textContent=resultado.carimbo;
  carimbo.className="carimbo "+resultado.classe;
  const barra=el("medidor-preenchimento");
  barra.style.width=resultado.risco+"%";
  barra.style.background=resultado.classe==="perigo"?"var(--vermelho-carimbo)":(resultado.classe==="atencao"?"var(--mostarda)":"var(--verde-cedula)");
  el("risco-texto").textContent=resultado.risco+"/100";
  const tbody=el("tabela-campos").querySelector("tbody");
  tbody.textContent="";
  resultado.campos.forEach(function(c){
    const tr=document.createElement("tr");
    const td1=document.createElement("td");td1.textContent=c[0];
    const td2=document.createElement("td");td2.textContent=c[1];
    tr.appendChild(td1);tr.appendChild(td2);tbody.appendChild(tr);
  });
  const lista=el("lista-achados");lista.textContent="";
  resultado.achados.forEach(function(a){
    const li=document.createElement("li");li.className=a.nivel;
    const forte=document.createElement("strong");forte.textContent=a.titulo;
    li.appendChild(forte);li.appendChild(document.createTextNode(a.explicacao));
    lista.appendChild(li);
  });
  const passos=el("lista-passos");passos.textContent="";
  ["Abra o aplicativo do seu banco e leia o código por lá (não pague por link recebido).",
   "Na tela de confirmação, leia o nome e o CNPJ de quem vai receber o dinheiro.",
   "Compare o valor e o vencimento com o documento oficial (site do Detran/SEFAZ ou da prefeitura).",
   "Se qualquer dado divergir, cancele e gere a guia de novo no site oficial — nunca pelo link da mensagem."
  ].forEach(function(p){const li=document.createElement("li");li.textContent=p;passos.appendChild(li);});
  contadores.total+=1;
  if(resultado.veredito==="atencao")contadores.alertas+=1;
  if(resultado.veredito==="nao_pague")contadores.bloqueados+=1;
  el("contador-total").textContent=String(contadores.total);
  el("contador-alertas").textContent=String(contadores.alertas);
  el("contador-bloqueados").textContent=String(contadores.bloqueados);
}
function conferir(){
  mostrar(verificar(el("codigo").value,el("tributo").value,el("valor-esperado").value));
}
el("botao-conferir").addEventListener("click",conferir);
function removerCarregando(){const n=el("estado-carregando");if(n)n.remove();}
fetch("demo-data.json").then(function(r){return r.json();}).then(function(dados){
  const caixa=el("lista-exemplos");
  // Botões já pré-renderizados no HTML (CLS AUD-04): só liga os eventos,
  // sem duplicar nem expandir a lista após a pintura.
  dados.exemplos.forEach(function(ex,indice){
    let botao=caixa.querySelector('[data-exemplo="'+indice+'"]');
    if(!botao){
      botao=document.createElement("button");
      botao.type="button";botao.textContent=ex.rotulo;
      caixa.appendChild(botao);
    }
    botao.addEventListener("click",function(){
      el("codigo").value=ex.codigo;el("tributo").value=ex.tributo;conferir();
    });
  });
  // Abertura com o primeiro exemplo fictício já conferido: a página não
  // abre com a metade inferior vazia nem com resultado oculto (auditoria
  // de design 16/12/2026). É exemplo declarado; colar o próprio código
  // e conferir substitui o resultado na hora.
  if (dados.exemplos.length && el("resultado").hidden) {
    // Só confere na abertura se o resultado não veio pré-renderizado.
    el("codigo").value = dados.exemplos[0].codigo;
    el("tributo").value = dados.exemplos[0].tributo;
    conferir();
  }
  removerCarregando();
}).catch(function(){ removerCarregando(); /* exemplos são opcionais; a conferência manual segue funcionando */ });
