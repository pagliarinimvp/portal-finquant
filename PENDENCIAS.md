# Pendências de Portal FinQuant

Melhorias e correções previstas. Cada item tem uma linha no banco 💡 Sugestões do Centro de Comando. Executado → Implementada no banco e o item sai daqui.

## Revisar os números dos artigos depois de cada reunião do Copom
**Sugestão:** https://www.notion.so/414d653a12cb811b81dbd14d434c368f · **Registrado em:** 10/11/2026 · **Origem:** Manual

As versões novas dos artigos (rascunhos de 10/11/2026) citam a Selic de 04/11/2026 (13,75%) e o Focus de 06/11/2026. Depois de cada reunião do Copom (a próxima é em dezembro/2026), ou ao menos antes da entrega do TCC, conferir esses números nas fontes oficiais e preencher "conteúdo revisado em" (`revisado_em`) no Admin, que aparece no artigo como "Atualizado em".

## Indicadores automáticos nos artigos (Selic, IPCA)
**Sugestão:** https://www.notion.so/414d653a12cb814ea3c7c0d56699afa7 · **Registrado em:** 10/11/2026 · **Origem:** Manual

Um quadro nos artigos com a Selic e o IPCA atuais, lidos das APIs oficiais (BCB e IBGE SIDRA, tabela 1737) e mostrados com a data do dado, para os números não envelhecerem entre uma revisão e outra. Os dados entrariam pelo mesmo caminho dos CSVs do `estudo_caso` (coleta semanal no build), nunca baixados na requisição.

## Glossário único do portal
**Sugestão:** https://www.notion.so/414d653a12cb81c99e6ffb36f679dc63 · **Registrado em:** 10/11/2026 · **Origem:** Manual

Uma página `/glossario/` que junte os termos dos quadros `fq-glossario` de todos os artigos, com os artigos apontando para ela. Evita definições repetidas ou divergentes entre artigos.

## Aviso no importar_artigo quando o sanitizador cortar algo
**Sugestão:** https://www.notion.so/414d653a12cb81ac9886e6e66ad9507c · **Registrado em:** 10/11/2026 · **Origem:** Manual

O `corpo_seguro` remove sem avisar tags, classes e atributos fora da lista. O `manage.py importar_artigo` passaria a comparar o corpo antes e depois do sanitizador e listar o que seria cortado, para a skill `formatar-artigo` corrigir antes de criar o rascunho.

## Fechar o Admin ao arquivar o projeto
**Sugestão:** https://www.notion.so/437d653a12cb8196854fe5bd6d4acf51 · **Registrado em:** 15/12/2026 · **Origem:** Manual

Decisão de 15/12/2026: quando o projeto for arquivado, depois das outras mudanças, fechar o `/admin/`. Se o site continuar no ar, tirar a rota de `config/urls.py` em produção (os visitantes não notam diferença) e conferir que ela responde 404; se o site sair do ar, o Admin sai junto.
