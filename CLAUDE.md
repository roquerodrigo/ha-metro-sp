# CLAUDE.md

Orientações para agentes do Claude Code (claude.ai/code) que trabalham neste repositório.

## Sempre leia o `CODE_STYLE.md` primeiro

Antes de criar, renomear ou reestruturar qualquer arquivo, classe ou função, **leia o [`CODE_STYLE.md`](./CODE_STYLE.md)** — a única fonte da verdade para as convenções (idioma, organização de arquivos, nomenclatura, tipagem, padrão do coordinator, traduções, fluxo de lint, conventional commits). Para os temas voltados ao usuário (linhas suportadas, instalação, atributos do sensor), veja o [`README.md`](./README.md).

Este arquivo só acrescenta o que nenhum dos dois cobre: o fluxo de verificação, as particularidades do desenvolvimento local e o *porquê* das decisões de arquitetura.

## Idioma do repositório

O `hacs.json` declara `"country": ["BR"]`, então o idioma do repositório é o pt-BR: documentação, docstrings, comentários, commits, PRs, changelog, templates em `.github/` e toda resposta pública. O código permanece em inglês, e os termos nativos do domínio (`linha`, `operacao`, os nomes das cores) nunca são traduzidos. A regra completa está na seção "Idioma" do `CODE_STYLE.md`.

## Fluxo de verificação

**Depois de cada mudança de código, execute o lint e, em seguida, os testes, nessa ordem, antes de dar a tarefa como concluída:**

```bash
uv run ruff format . && uv run ruff check . --fix && uv run mypy && uv run pytest
```

Quando a mudança tocar no card, execute também `node --check custom_components/metro_sp/www/metro-card.js`.

O `pytest` impõe um **gate de 90 % de cobertura** (configurado em `pyproject.toml`). Os dois gates espelham o CI. Pule esta etapa apenas quando a mudança literalmente não puder afetar lint nem testes (por exemplo, edições só no README).

## Versão do Home Assistant

O repositório usa sempre a versão **estável mais recente** do Home Assistant. Confira o PyPI e suba a versão antes de qualquer outra mudança. Ela aparece em três lugares que precisam ser iguais, e o `tests/test_versions.py` falha quando não são:

1. `homeassistant==<X.Y.Z>` no grupo `dev` do `pyproject.toml`.
2. `pytest-homeassistant[bluetooth]==<X.Y.Z>` no mesmo grupo. O Home Assistant publica o harness com o próprio número de versão. O extra `bluetooth` fixa o `habluetooth`, que o harness altera: sem ele, um lock novo resolve uma versão incompatível e todos os testes falham.
3. `"homeassistant": "<X.Y.Z>"` no `hacs.json`, o mínimo que o usuário precisa ter.

O `pytest` e o `pytest-asyncio` não são fixados diretamente, porque o harness já os fixa; o `pytest-cov` é, porque o harness não o traz.

## Contrato com as instalações existentes

O `tests/test_compatibility.py` fixa o que não pode mudar sem uma migração: a entry com o unique_id `metro_sp`, os unique ids e os entity ids, os identificadores dos devices, o estado e os atributos, e as URLs do card e das imagens. Se um desses testes falhar, o errado é a mudança, não o teste.

## Desenvolvimento local

- O `scripts/develop` inicia o Home Assistant em modo debug com a integração carregada (configuração em `config/`, `PYTHONPATH` em `custom_components/`; sem symlinks).
- Ao reiniciar o HA durante o desenvolvimento, limpe o registry para que os IDs de entidade e de device sejam recriados com os valores atuais:

  ```bash
  rm config/.storage/core.entity_registry config/.storage/core.device_registry
  ```

- O Bluetooth do macOS causa crashes intermitentes (condição de corrida entre PyObjC e CoreBluetooth, exit 134), sem relação com esta integração. Contorne com `bluetooth: passive_scanning: false` em `config/configuration.yaml`.

## Justificativa da arquitetura

Estrutura padrão do HA com `DataUpdateCoordinator`; as decisões não óbvias:

- **Período de tolerância do coordinator.** Quando a origem falha, o coordinator devolve os últimos dados conhecidos durante `FAILURE_GRACE_PERIOD` (5 min) em vez de marcar as entidades como indisponíveis, e só levanta `UpdateFailed` depois que esse período termina.
- **API pública, sem autenticação** (`.../api/v1/lines`). Deliberadamente não existe `AuthenticationError`, reauth nem options flow — não adicione nenhum deles, a menos que a API de origem passe a exigir autenticação.
- **`description` é um atributo de estado, não um sensor separado:** o HA trunca para `unknown` valores de estado com mais de 255 caracteres, e o texto de ocorrência da origem ultrapassa esse limite com frequência.
- **Um device por linha.** Cada linha é o seu próprio device, então `device_info` é uma `@property` de `MetroSPLineSensor`, e não da base `MetroSPEntity`. O slug pt-BR do `entity_id` (`sensor.metro_sp_linha_{N}_{cor}_operacao`, sem a cor quando a API não a informa) é definido via `self.entity_id` no construtor e é estado de registry nas instalações dos usuários — nunca o renomeie.
- **Card Lovelace embutido** (`www/metro-card.js`, um `custom:metro-card` em vanilla JS, sem build): a `MetroSPCardRegistration` o registra como recurso de dashboard do Lovelace, e não apenas via `add_extra_js_url`. Recursos de dashboard persistem em storage e são buscados a cada carregamento do dashboard, o que fecha a janela de inicialização em que um módulo extra adicionado no meio do boot faltava nas páginas já servidas; o `add_extra_js_url` permanece apenas como fallback para recursos em modo YAML (`resource_mode: yaml`). A query `?v={versão}-{resumo do conteúdo}` muda a cada edição do card, porque os arquivos são servidos com cabeçalhos de cache; o caminho nunca muda, e o recurso já guardado é atualizado no lugar. As strings de i18n ficam embutidas no arquivo — um plugin puramente de frontend não tem acesso às traduções de `custom_components`.
- **Entry única por `single_config_entry`.** O Home Assistant recusa a segunda entry antes de abrir o formulário, então o config flow não define unique_id. Entries antigas têm o unique_id `metro_sp` e continuam válidas.
- **Sem update listener:** não há opções nem credenciais que mudem numa entry carregada.
- **`models/` nunca importa `api/` nem `coordinators/` em tempo de execução**, só sob `TYPE_CHECKING`; é o que mantém os pacotes sem ciclos de import.
- **Sem `repairs.py`:** não há nenhuma condição recuperável a expor. Adicione a plataforma junto com a primeira issue real que ela levantar, nunca como um esqueleto sem uso.
