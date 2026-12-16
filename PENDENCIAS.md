# Pendências de Portal FinQuant

Melhorias e correções previstas. Cada item tem uma linha no banco 💡 Sugestões do Centro de Comando. Executado → Implementada no banco e o item sai daqui.

## Revisar tudo o que foi alterado em 15/12/2026 antes de publicar
**Sugestão:** https://www.notion.so/438d653a12cb811fb19ffe32b03f1bae · **Registrado em:** 15/12/2026 · **Origem:** Manual

Pedido do autor: antes do merge da `dev` na `main`, revisar todas as mudanças feitas em 15/12/2026 (commits da `dev` desde `3c50794`: docs, lint, aviso do sanitizador, migração 0016, indicadores do Banco Central e glossário), ver a caixa de indicadores, o glossário e o rodapé no navegador (claro, escuro e celular), conferir o passo `atualizar_indicadores` do build, rodar testes e `ruff` e trocar a senha do Admin local. Só depois publicar em produção e, por fim, arquivar o projeto (item seguinte).

## Fechar o Admin ao arquivar o projeto
**Sugestão:** https://www.notion.so/437d653a12cb8196854fe5bd6d4acf51 · **Registrado em:** 15/12/2026 · **Origem:** Manual

Decisão de 15/12/2026: quando o projeto for arquivado, depois das outras mudanças, fechar o `/admin/`. Se o site continuar no ar, tirar a rota de `config/urls.py` em produção (os visitantes não notam diferença) e conferir que ela responde 404; se o site sair do ar, o Admin sai junto.
