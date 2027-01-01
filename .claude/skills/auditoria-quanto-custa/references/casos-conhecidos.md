# Erros que já aconteceram e o que não é erro

## Erros reais

| Erro | Por que passou | Quem pega agora |
|---|---|---|
| ~23 mil "não entregou" falsos: o robô só pedia o relatório completo, e cidade com menos de 50 mil habitantes pode entregar o **simplificado** | As contas fechavam. O próprio manual dizia "cobertura baixa não é bug" e ninguém voltou a testar | acusações: prova no extrato e cobertura por tamanho de cidade; fonte: sorteio de acusados no Tesouro; código: robô pede o simplificado |
| Falha de internet registrada como "não entregou" | O robô tratava resposta vazia e erro do mesmo jeito | código: erro de consulta não vira falta |
| CPF de MEI no fim do nome da empresa (São Paulo e incentivos fiscais) | A busca só via CPF com pontos e não olhava todos os sites | privacidade: 11 dígitos com dígito verificador, em todos os repositórios |
| São Paulo, Rio e Santa Catarina fora das conferências | A lista de estados estava escrita à mão | inventário: o que existe na pasta e no portal precisa estar na lista |
| Detalhe nota a nota do Ceará (dois repositórios no ar) nunca era auditado | Não aparece no portal nem estava na lista | inventário e contas: pagamentos do Ceará |
| Páginas do Rio e de Santa Catarina **em branco** no ar (GitHub Pages desligado) | Só se testava a cópia local | site: baixa cada arquivo publicado |
| Câmara inverteu o sinal dos reembolsos (22/12/2026); a primeira correção esqueceu Correios e o desconto do auxílio-moradia | A primeira prova olhou só o total ("99%, bate"), não deputado por deputado | fonte: cada deputado contra o arquivo oficial |
| Recoleta de um ano fechado atualizou a cota de cada deputado, mas não as notas (22/12/2026) | O robô só regravava notas uma vez por semana | contas: auditoria nota a nota do site. Rode a auditoria também DEPOIS de recoletar |
| Gasto total do Ceará na lista nunca era comparado com a ficha | Só a câmara era | contas: Ceará |
| Devedores e Dívida ainda assinavam com o nome antigo do projeto | Ninguém comparava os textos entre os sites; apareceu olhando as imagens das telas | código: assinatura antiga |
| Aba Fornecedores de São Paulo nunca apareceu no ar (até 25/12/2026) | O arquivo existe, mas o GitHub Pages ignora nome com `_` sem `.nojekyll`; na cópia local funcionava | código: arquivo com `_` sem `.nojekyll` |
| R$ 40 mi de passagens dos deputados como "sem nota": a Câmara publica o arquivo de 2026 ora com, ora sem as passagens SIGEPA | Era só AVISO e o total batia (vem da página oficial) | plausibilidade: notas explicam 95% da cota; o robô guarda as passagens e completa |
| Cidade que já entregou continuava em "Quem não prestou contas" no painel | O estado corrige a cada 2 h; o painel rodava 3 vezes por dia | acusações: lista só com falta confirmada; painel roda também de madrugada |
| Senado 2025 R$ 84 mil acima do arquivo oficial (5 senadores) | O Senado corrige o ano passado o ano todo; o robô só o relia até março. 2023 e 2024 também tinham mudado | fonte: cada senador contra o arquivo oficial, sempre os 3 últimos anos; o robô os relê aos domingos |
| Deputados de 2009 a 2024 corrigidos só até a inflação do mês anterior (0,36% a menos) | O histórico era atualizado todo mês, a página de cada ano não; ninguém comparava os dois | contas: O que dava pra fazer? = soma de cada político |
| Dívida "zero" em 101 cidades em 2026 (e 24 em anos antigos), como Cordeiro-RJ, que deve R$ 62 mi | O relatório já traz a coluna do próximo quadrimestre só com os limites da lei; o robô lia essa coluna vazia, dava o ano como encerrado e não voltava. As contas internas fechavam | contas: ano em andamento encerrado e dívida zero sem valores; fonte: dívida de cidades sorteadas |
| Ceará: 20 cidades sem a dívida de 2025 (e mais em outros anos), com o relatório entregue | O robô do Ceará tem código próprio e não tinha recebido a correção dos outros estados: só procurava o relatório completo, e as menores entregam o simplificado | contas: cidades do Ceará sem dívida em ano encerrado |
| 169 dos 562 deputados de 2025 com cota desatualizada (até R$ 16,8 mil; 28/12/2026), e a diferença aparecia como "sem nota" | A Câmara corrige o ano passado o ano todo e o robô só o relia até março. A checagem contra o arquivo descontava o "sem nota", que escondia a diferença | fonte: cota mês a mês de deputados sorteados contra a página oficial; o robô relê os 2 anos anteriores aos domingos |
| Virada do ano (visto antes, 28/12/2026): em 1º de janeiro o contador iria a zero e o Congresso sumiria do painel | Nada simulava uma data futura | testes do painel e dos deputados com data de janeiro; em dezembro, simule 2 de janeiro |
| 1.431 cidades fora do mapa do Google por alguns minutos (28/12/2026) | O robô das páginas desistia na primeira falha de internet e tirava do mapa o estado que não respondeu | testes: baixar insiste; página que continua publicada fica no mapa |
| 251 relatórios (103 cidades, 2017 a 2026) lidos de um consórcio de municípios com sede na cidade, no lugar da prefeitura ou somado a ela (Afogados da Ingazeira a R$ 21 por habitante). Passou como "a prefeitura digitou errado" | O código da cidade no Tesouro traz mais de uma instituição; a auditoria fazia a mesma pergunta que o robô, então os dois erravam juntos | `contas.so_prefeitura`; robô, vigia e auditoria só aceitam o que a prefeitura assinou |
| 83 anos de 73 cidades com gasto que a própria prefeitura informou errado (relatório repetido de outra cidade, soma de valores já acumulados, relatório incompleto) | O painel mostrava o número sem aviso | robô marca `gasto_estranho`, a ficha avisa; a auditoria acusa o que estiver sem aviso |
| 13 cidades do Ceará marcadas como "refizeram as contas" sem ter refeito (29/12/2026; não chegou a aparecer no site) | Efeito da correção dos consórcios: a nossa leitura mudou e o vigia achou que a cidade tinha mudado | contas: "refez as contas" só com entrega nova. Ao corrigir uma leitura, veja quem guarda a leitura antiga |

**Padrões por trás deles**
- Ausência de dado tratada como fato. Pergunte sempre: o robô não achou ou não existe?
- Total que "quase bate" aceito. Desça um nível (pessoa, cidade, nota) antes de aceitar.
- Suposição escrita no manual como confirmada. Se a auditoria contradiz o manual, teste na fonte e corrija o manual.
- Lista escrita à mão que não acompanha o projeto.

## NÃO é erro (o dono mandou manter)

- Câmara "zerada" ou negativa: a prefeitura preencheu assim; já sai da soma e tem aviso. Mas muitas no mesmo estado merecem olhar.
- Liquidado ou pago maior que empenhado: restos a pagar de anos anteriores.
- Custo por vereador alto nas capitais. Empenhado do ano em andamento parecido com o do ano cheio.
- Dívida líquida negativa (mais caixa que dívida) e dívida acima de 200% da receita em algumas cidades: confirmados na fonte.
- Soma das áreas maior que o gasto total nas prefeituras do Tesouro: as áreas incluem operações entre órgãos da própria prefeitura.
- Gasto por habitante absurdo num único ano: em geral a prefeitura digitou errado no Tesouro. Confira na fonte; se lá está igual,
  não é erro nosso, mas não use a cidade em destaque.
- Cidade do Ceará sem gasto total no ano em andamento: a câmara já mandou o balancete do mês e a prefeitura ainda não
  (`sem_executivo`). O site mostra "sem dado" em vez de um total falso.
- 135 senadores em 2011 e 2019: ano de troca de mandato, com suplentes.
- Diferença entre painel e estados logo após os robôs rodarem: o painel é refeito 3 vezes por dia. Rode `robo/mensageiro.py` e compare de novo.
- Senado 2015, Eduardo Amorim: o arquivo oficial tem duas linhas com uma coluna a menos; lida sem cuidado, a cota vira R$ 4 milhões. O site está certo.
- "Lista das 25 maiores" que não soma o total: é uma lista cortada.
- Chico das Verduras (RR), 2011 a 2015, com cota de quase o dobro do limite: o arquivo da Câmara traz cada nota dele duas vezes (mesmo
  número de documento) e a página oficial da Câmara mostra o mesmo total dobrado (R$ 923.619,66 em 2013). Erro da fonte, não nosso.
- Câmara 2023 (e outros anos de posse): a página do deputado reeleito mostra só de fevereiro em diante, a legislatura nova. O site inclui
  janeiro, como o arquivo oficial. Compare mês a mês, nunca o total.
- Emendas: diferença entre o arquivo da CGU e a cidade ou o CNPJ costuma ser pagamento "Sem informação" no código da emenda, que não dá
  para ligar a ano nem a autor. O site deixa de fora e avisa.
- Search Console, dez/2026: "campo description não encontrado" em nove páginas. O conjunto geral, citado em `isPartOf`, também precisa de
  descrição, licença e autor. Ganhou checagem em `codigo.py`.
- Virada de 2026 para 2027: a Câmara só tinha publicado a verba de gabinete de 2026 até julho, e o painel passou a mostrar o ano como completo
  em 1º de janeiro. Ganhou aviso na página inicial, regra no robô (ano só fecha em abril e sem mês faltando) e checagem em `contas.py`.
