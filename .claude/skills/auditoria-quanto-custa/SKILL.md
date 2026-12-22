---
name: auditoria-quanto-custa
description: Auditoria completa do projeto Quanto Custa (quantocustaum.com) — confere todos os sites e repositórios (deputados, senadores, estaduais, prefeituras dos 26 estados, devedores, dívida pública, incentivos fiscais, índice, painel principal) número a número, contra a fonte oficial, e procura CPF exposto, acusação sem prova, robô parado, página quebrada e código com defeito. Use SEMPRE que o dono pedir "auditoria", "auditoria de sempre", "rode a auditoria", "confira os números", "confere o site", "está tudo certo?", "tem algum erro?", e também antes de publicar um estado ou site novo e depois de mudar robô, coletor ou cálculo, mesmo que a palavra auditoria não apareça.
---

# Auditoria Quanto Custa

O site cita políticos, prefeituras e empresas pelo nome. Um erro aqui vira acusação injusta. Por isso a auditoria responde
quatro perguntas, e não só a primeira:

1. **As contas fecham?** (total = soma das partes, um site = outro)
2. **O dado é o que o órgão publica?** (compara com a fonte)
3. **O que falta, falta mesmo?** (cobertura, acusações, prova)
4. **O visitante vê isso?** (site no ar, telas, celular)

A lição que originou esta skill: por meses as contas fechavam perfeitamente enquanto milhares de prefeituras eram acusadas de
não entregar um relatório que tinham entregado. Conta que fecha não prova que o dado está completo.

## Passo a passo

1. **Leia** `CONTEXTO.md` (raiz deste repositório) e `references/casos-conhecidos.md`: o que já deu errado e o que NÃO é erro.
2. **Rode** (uns 3 minutos; em segundo plano, saída fora dos repositórios):
   ```bash
   python3 .claude/skills/auditoria-quanto-custa/scripts/auditar.py --raiz /home/user --atualizar --saida <pasta temporária>
   ```
   `--atualizar` clona o que falta e avança o que está atrasado; nunca descarta mudança local. `--so contas,privacidade` roda
   só algumas áreas. `--amostra 40` compara mais cidades com o Tesouro (antes de publicar estado novo). `--semente N` repete o sorteio.
3. **Investigue cada ERRO e cada AVISO** até a causa, olhando o dado e a fonte. Não descarte com "deve ser arredondamento" nem
   "deve ser horário": prove. A lista inteira de cada item está em `relatorio.json`.
4. **Leia com olhos humanos** seguindo `references/leitura-critica.md`: textos, gráficos e afirmações que a máquina não julga.
   Inclui abrir algumas das imagens salvas em `telas/`.
5. **Corrija** o que for erro nosso, com teste que impeça a volta, e rode de novo a área. O que mudar o que o site afirma, ou
   publicar algo novo, pergunte antes ao dono.
6. **Ensine a auditoria.** Todo erro que ela não pegou ganha uma checagem, um erro plantado em `scripts/testar_auditoria.py` e
   uma linha em `references/casos-conhecidos.md`. É assim que ela melhora.
7. **Relate** (modelo abaixo).

## Como ler o resultado

| Nível | O que fazer |
|---|---|
| ERRO | Algo está errado ou sem prova. Corrigir ou explicar com evidência. |
| AVISO | Pode ser legítimo (cidade atípica, robô que acabou de rodar). Olhar um por um. |
| NAO_VERIFICADO | Não foi possível conferir (site fora do ar, fonte sem comparação automática). **Nunca** conte como certo. |
| INFO | Contexto. |
| OK | Conferido, com a quantidade de itens olhados. |

Checagem que quebra, ou que não acha nada para conferir, aparece como NAO_VERIFICADO. Isso é proposital: silêncio não é acerto.

## Mudou uma checagem?

```bash
TMPDIR=<pasta temporária> python3 .claude/skills/auditoria-quanto-custa/scripts/testar_auditoria.py /home/user ["trecho do nome"]
```
Planta erros conhecidos numa cópia de mentira e confere se todos são pegos. Tem de dar "N de N".

## Novo site ou estado

Inclua em `REPOS`/`UFS` (`scripts/base.py`) e escreva a checagem das contas dele. O inventário acusa repositório fora da lista,
porque foi assim que São Paulo ficou meses sem ser conferido. Ele só enxerga o que está na pasta ou citado no portal: compare também
com a lista de repositórios da conta no GitHub (`list_repos`), pois um site sem link escapa.

## Regras

- No máximo 1 consulta por segundo ao Tesouro. Site do governo fora do ar: tente de dia, e relate como não verificado.
- Nunca escreva um CPF inteiro ou uma chave no relatório, no commit ou na conversa; os scripts só mostram arquivo e quantidade.
- A auditoria só lê. Correção é um passo separado.

## Relatório ao dono

O dono não é da área técnica. Português simples, sem nome de arquivo nem jargão, nesta ordem:

1. **Resultado em uma frase**: quantos erros, e se algum afeta o que o público vê.
2. **O que estava errado**: o que o visitante via, quem era afetado, se já foi corrigido.
3. **O que precisa de você**: decisões e cliques, passo a passo.
4. **O que foi conferido**, com números.
5. **O que NÃO foi conferido**, sempre, mesmo que curto.

Não diga "está tudo certo" se há item não verificado. Diga "não achei erro no que conferi" e liste o resto. Nenhuma auditoria
garante erro zero, e prometer isso custa a confiança do projeto quando o próximo erro aparecer.
