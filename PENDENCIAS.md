# Pendências de Portal FinQuant

Melhorias e correções previstas. Cada item tem uma linha no banco 💡 Sugestões do Centro de Comando. Executado → Implementada no banco e o item sai daqui.

## Indicadores automáticos nos artigos (Selic, IPCA)
**Sugestão:** https://www.notion.so/414d653a12cb814ea3c7c0d56699afa7 · **Registrado em:** 10/11/2026 · **Origem:** Manual

Um quadro nos artigos com a Selic e o IPCA atuais, lidos das APIs oficiais (BCB e IBGE SIDRA, tabela 1737) e mostrados com a data do dado, para os números não envelhecerem entre uma revisão e outra. Os dados entrariam pelo mesmo caminho dos CSVs do `estudo_caso` (coleta semanal no build), nunca baixados na requisição.

## Glossário único do portal
**Sugestão:** https://www.notion.so/414d653a12cb81c99e6ffb36f679dc63 · **Registrado em:** 10/11/2026 · **Origem:** Manual

Uma página `/glossario/` que junte os termos dos quadros `fq-glossario` de todos os artigos, com os artigos apontando para ela. Evita definições repetidas ou divergentes entre artigos.

## Fechar o Admin ao arquivar o projeto
**Sugestão:** https://www.notion.so/437d653a12cb8196854fe5bd6d4acf51 · **Registrado em:** 15/12/2026 · **Origem:** Manual

Decisão de 15/12/2026: quando o projeto for arquivado, depois das outras mudanças, fechar o `/admin/`. Se o site continuar no ar, tirar a rota de `config/urls.py` em produção (os visitantes não notam diferença) e conferir que ela responde 404; se o site sair do ar, o Admin sai junto.
