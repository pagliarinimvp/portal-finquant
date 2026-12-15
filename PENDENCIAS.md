# Pendências de Portal FinQuant

Melhorias e correções previstas. Cada item tem uma linha no banco 💡 Sugestões do Centro de Comando. Executado → Implementada no banco e o item sai daqui.

## Conferir a 1ª rodada completa do pré-cálculo das análises (14/11/2026)
**Sugestão:** https://www.notion.so/413d653a12cb814894aad42acd4e59bd · **Registrado em:** 09/11/2026 · **Origem:** Manual

O pré-cálculo de madrugada (02:00–05:00, `estudo_caso/execucao.py`) foi ligado em 09/11/2026, depois de um teste aprovado no Render. No sábado, 14/11/2026, o deploy da 01:00 traz preços novos e a rodada das 02:00 refaz as 136 análises (60 seleções automáticas + 76 ações sozinhas). Conferir: (1) abrir uma amostra de análises (devem abrir prontas, com a data nova); (2) o histórico do UptimeRobot entre 02:00 e 05:00, para garantir que o site não travou. Os logs do Render gratuito só guardam 1 hora; se houver travamento, o `estudo_caso/vigia.py` grava a pilha das threads no log.

## Revisar os números dos artigos depois de cada reunião do Copom
**Sugestão:** https://www.notion.so/414d653a12cb811b81dbd14d434c368f · **Registrado em:** 10/11/2026 · **Origem:** Manual

As versões novas dos artigos (rascunhos de 10/11/2026) citam a Selic de 04/11/2026 (13,75%) e o Focus de 06/11/2026. Depois de cada reunião do Copom (a próxima é em dezembro/2026), ou ao menos antes da entrega do TCC, conferir esses números nas fontes oficiais e preencher "conteúdo revisado em" (`revisado_em`) no Admin, que aparece no artigo como "Atualizado em".

## Recuperar o acesso ao Admin local
**Sugestão:** https://www.notion.so/414d653a12cb81b1879af70e4f7dbd5f · **Registrado em:** 10/11/2026 · **Origem:** Manual

A senha do administrador local (`pagliarinimvp`) foi esquecida e o `python manage.py changepassword pagliarinimvp` não deu certo em 10/11/2026. Sem o Admin local não dá para publicar nem editar rascunhos pelo caminho normal (em 10/11/2026 as prévias foram geradas com `Client.force_login`, como contorno). Refazer o `changepassword` com o Claude guiando e ver em que passo trava.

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
