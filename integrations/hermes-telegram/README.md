# Reinstalar a integração Telegram → Orca AWS

O gateway Hermes no Windows recebe o pedido. A ferramenta inicia um comando fixo no workspace do Orca na AWS, recolhe o CSV e prepara o anexo para o gateway entregar no Telegram.

1. **AWS.** Como usuário do Hermes, clone este fork na branch `hermes-clinicas-fase-1` ou atualize o checkout limpo com `git pull --ff-only`. Se houver um runner local não rastreado com o mesmo nome, guarde-o fora do checkout antes do pull. Suba o backend conforme [SETUP.md](../../SETUP.md) e valide `curl -fsS http://127.0.0.1:8080/api/v1/jobs`. Anote o caminho absoluto de `scripts/orca_maps_runner.py` no servidor. O Orca precisa abrir o workspace como um usuário com acesso ao checkout e ao backend.
2. **Windows.** Pare o gateway. Salve uma cópia do plugin e do `config.yaml` fora de pastas sincronizadas. Copie `__init__.py` e `plugin.yaml` para `%LOCALAPPDATA%\hermes\plugins\maps-scrap-kit-local`, ou para a pasta de plugins do perfil usado pelo gateway se ele usa outro `HERMES_HOME`. Mantenha apenas um plugin registrando `pesquisar_negocios_maps`.
3. Copie `bridge.example.json` como `bridge.local.json` ao lado do plugin. Informe o caminho absoluto de `orca.exe`, o nome do ambiente pareado, o seletor exato do workspace e o caminho Linux do runner. Use `orca worktree ps --environment NOME --json` para achar o ID e `orca status --environment NOME --json` para testar a conexão na conta que roda o gateway.
4. Em `config.yaml`, acrescente `maps-scrap-kit-local` a `plugins.enabled` e `maps_research` à lista existente de `platform_toolsets.telegram`. Se o supervisor validar combinações exatas, acrescente à validação somente a combinação existente com essa ferramenta adicional. Preserve a lista dos perfis privados, o bloqueio de grupos e as restrições administrativas. Inicie o gateway.
5. Em um chat privado autorizado, peça “Pesquise até 3 clínicas em Aldeota e me envie o CSV e o resumo”. Confirme a execução no Orca AWS e a chegada dos dois itens. Se a pesquisa terminar mas faltar o documento, confira se o agente devolveu o campo `anexo` como uma diretiva `MEDIA:` em texto simples, fora de um bloco de código.

Para reverter, pare o gateway, retire `maps_research` da lista do Telegram e da combinação adicional do supervisor, restaure a configuração anterior do plugin e reinicie o gateway.

O exemplo contém apenas valores de referência. Mantenha `bridge.local.json`, arquivos de pareamento, tokens, chaves e credenciais fora do Git. A ponte usa o pareamento existente do Orca e a autenticação existente do gateway.
