# Erros que já aconteceram e o que não é erro

## Erros reais

| Erro | Por que passou | Quem pega agora |
|---|---|---|
| ~23 mil "não entregou" falsos: o robô só pedia o relatório completo, e cidade com menos de 50 mil habitantes pode entregar o **simplificado** | As contas fechavam. O próprio manual dizia "cobertura baixa não é bug" e ninguém voltou a testar | acusações: prova no extrato e cobertura por tamanho de cidade; fonte: sorteio de acusados no Tesouro; código: robô pede o simplificado |
| Falha de internet registrada como "não entregou" | O robô tratava resposta vazia e erro do mesmo jeito | código: erro de consulta não vira falta |
| CPF de MEI no fim do nome da empresa (São Paulo e incentivos fiscais) | A busca só via CPF com pontos e não olhava todos os sites | privacidade: 11 dígitos com dígito verificador, em todos os repositórios |
| São Paulo, Rio e Santa Catarina fora das conferências | A lista de estados estava escrita à mão | inventário: o que existe na pasta e no portal precisa estar na lista |
| Páginas do Rio e de Santa Catarina **em branco** no ar (GitHub Pages desligado) | Só se testava a cópia local | site: baixa cada arquivo publicado |
| Câmara inverteu o sinal dos reembolsos (22/12/2026); a primeira correção esqueceu Correios e o desconto do auxílio-moradia | A primeira prova olhou só o total ("99%, bate"), não deputado por deputado | fonte: cada deputado contra o arquivo oficial |
| Gasto total do Ceará na lista nunca era comparado com a ficha | Só a câmara era | contas: Ceará |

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
- 135 senadores em 2011 e 2019: ano de troca de mandato, com suplentes.
- Diferença entre painel e estados logo após os robôs rodarem: o painel é refeito 3 vezes por dia. Rode `robo/mensageiro.py` e compare de novo.
- "Lista das 25 maiores" que não soma o total: é uma lista cortada.
