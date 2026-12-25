# Guia de estilo de código

Convenções de estilo do projeto `ha-metro-sp`. Antes de commitar, execute
`uv run ruff format .`, `uv run ruff check . --fix` e `uv run mypy`; todos
devem terminar sem erros.
Em seguida vem `uv run pytest` (com o gate de 90 % de cobertura).

**Sempre leia este arquivo antes de adicionar ou reestruturar código.**

## Idioma

O `hacs.json` declara `"country": ["BR"]`: o Metrô SP e a CPTM só existem no
Brasil, então o idioma do repositório é o **português do Brasil**.

- **Toda prosa lida por pessoas é escrita em pt-BR:**
  - Documentação: `README.md`, `CONTRIBUTING.md`, este guia, `CLAUDE.md`,
    qualquer outro Markdown, docstrings e comentários de código.
  - Histórico do Git: assunto e corpo dos commits, títulos e descrições de PR.
  - Releases: notas de release e `CHANGELOG.md`, inclusive os títulos de seção.
  - Comunicação pública: issues, comentários em issues e PRs, reviews,
    discussions e os templates em `.github/`.
  - Metadados: a descrição do repositório no GitHub e `description` em
    `pyproject.toml`.
- **O código é escrito em inglês**, independentemente do `country`: nomes de
  arquivo, de classe, de função, de variável e de branch, chaves de dicionário,
  strings identificadoras e mensagens de log. Tudo o que uma ferramenta
  interpreta também é código: tipo e escopo do Conventional Commit
  (`fix(sensor): usa o status quando a descrição vem vazia`), o rodapé
  `BREAKING CHANGE:`, ids de workflow e de job, labels.
- **Termos nativos do domínio nunca são traduzidos, nem no código nem na
  prosa.** Eles são a linguagem ubíqua compartilhada com os usuários e com o
  serviço de origem: `linha`, `operacao`, os nomes das cores das linhas
  (`Azul`, `Lilás`, `Esmeralda`). O que envolve o termo continua em inglês.
  Identificadores perdem os diacríticos (`operacao`); a prosa e as strings
  traduzidas os mantêm (`operação`).
- **Identificadores anteriores a esta regra permanecem como estão:** `Line`
  (`MetroSPLine`, `MetroSPLineSensor`, `line_code`) e `operation` (translation
  key e sufixo do unique id) traduzem `linha` e `operação`, mas o atributo de
  estado `line_code`, a translation key e o unique id são contrato público ou
  estado de registry nas instalações dos usuários. Não os renomeie; aplique a
  regra apenas a identificadores novos.
- A própria API do Metrô SP define as chaves do payload (`Code`, `ColorName`,
  `StatusLabel`, …). Só o parser em `api/parsers/` as conhece; o restante do
  código usa o modelo `MetroSPLine`.
- O idioma da conversa com o usuário nunca decide o que é gravado em disco.
- Strings voltadas ao usuário ficam em
  `custom_components/metro_sp/translations/{en,pt-BR}.json` sempre que o Home
  Assistant consegue traduzi-las; por isso `_attr_translation_key` permanece em
  inglês (`operation`) enquanto o nome exibido varia por idioma. O `en.json`
  continua obrigatório ao lado do `pt-BR.json`.
- **As poucas strings voltadas ao usuário que o Home Assistant não consegue
  traduzir ficam em pt-BR**: `ATTRIBUTION` e o nome do device de cada linha
  (`Linha 1 - Azul`). Não existe mecanismo de tradução para nenhuma das duas,
  então elas são exibidas literalmente a todos os usuários — e todo usuário
  desta integração está olhando para a rede de São Paulo. Os nomes das cores
  das linhas vêm literalmente do payload da API.
- Os entity ids mantêm os slugs históricos em pt-BR
  (`sensor.metro_sp_linha_{N}_{cor}_operacao`) — são estado de registry nas
  instalações dos usuários, não código, e renomeá-los quebraria dashboards
  existentes.

## Organização de arquivos

- **A raiz da integração só tem os módulos que o Home Assistant procura pelo
  nome** (`__init__.py`, `config_flow.py`, `diagnostics.py`), além do `const.py`.
  Todo o resto fica em um pacote com o nome do seu conceito:

  | Pacote | Contém |
  |---|---|
  | `api/` | `client.py`, `parsers/` (resposta para modelo) e `exceptions/` |
  | `card/` | o registro do card Lovelace nos dashboards |
  | `coordinators/` | um coordinator por arquivo |
  | `entities/` | a entidade base |
  | `migrations/` | a migração do que versões anteriores guardaram |
  | `models/` | os tipos de dados, agrupados por assunto (`line/`, `diagnostics/`) |
  | `sensor/` | uma entidade por arquivo, e o `__init__.py` com `PARALLEL_UPDATES` e `async_setup_entry` |
  | `www/` | o card e as imagens das linhas, servidos em `/metro_sp` |

- **Uma classe de nível superior por arquivo, sem exceções**: entidades, modelos,
  TypedDicts, enums e exceções. Uma plataforma é um pacote mesmo com uma única
  entidade.
- Agrupe por conceito e depois por tipo. Divida um pacote que comece a misturar
  dois assuntos, e não repita o nome dele nos arquivos de dentro.
- Um pacote reexporta no `__init__.py` o que é usado fora dele.
- Uma função auxiliar fica no arquivo da classe que a utiliza, ou em um arquivo
  com o nome do que ela faz. Aliases `type` ficam junto do modelo que descrevem;
  os de JSON, em `models/json_types.py`.
- **O `__init__.py` do pacote da integração** conecta `async_setup_entry`,
  `async_unload_entry` e `async_remove_entry`, e nada mais.

## Modelos

- Um modelo é um **valor limpo**: `@dataclass(frozen=True, slots=True)` com
  campos e, no máximo, properties que só os leem.
- Nenhuma conversão dentro dele (`from_api`, `to_dict`), nenhum I/O e nada do Home
  Assistant. Um parser em `api/parsers/` transforma a resposta no modelo e
  confere os tipos. Um valor ausente é `None`, nunca 0 nem texto vazio.
- `TypedDict` só para o que é JSON de verdade: os diagnósticos, os atributos de
  estado e os recursos de dashboard.

## Entidades: uma classe por entidade

- **Uma classe por entidade.** Toda entidade tem a sua própria classe dedicada —
  nunca compartilhe uma classe genérica parametrizada por uma subclasse de
  `EntityDescription` com campos chamáveis como `value_fn` ou `action_fn`.
  Codifique o comportamento da entidade diretamente na classe, por meio de
  `@property` e de constantes `_attr_*` no nível da classe.
  - Não escreva uma subclasse `MetroSPSensorDescription` com um campo
    `value_fn`.
  - Escreva uma classe por entidade — a `MetroSPLineSensor` existente codifica
    o comportamento de operacao diretamente, por meio de `@property` e de
    constantes `_attr_*` no nível da classe, sem a indireção de uma description
    com chamáveis.
- O motivo: cada entidade é um contrato distinto; misturá-las em uma classe
  genérica esconde o contrato atrás de indireção e desestimula o refinamento por
  entidade (ícones, atributos de estado, lógica própria).
- **Tudo o que descreve a entidade fica na classe dela**, inclusive o ícone
  (`_attr_icon`, ou uma propriedade `icon` quando ele acompanha o estado). Só o
  nome e os textos de estado ficam em `translations/`, um por idioma.

## Nomenclatura

- Classes públicas recebem o prefixo `MetroSP`.
- Entidades concretas de plataforma terminam com o tipo da entidade:
  `MetroSPLineSensor`.
- Classes de exceção terminam com `Error`: `MetroSPApiClientError`,
  `MetroSPApiClientCommunicationError`.
- Atributos e funções privados recebem o prefixo `_`.

## Tipagem

**Tipagem estrita. Sem genéricos, sem `Any`.** O Mypy (`uv run mypy`) garante isso.

Proibidos: `typing.Any`, `object` como tipo de valor, `dict` / `list` / `tuple` /
`set` sem parâmetros, `dict[str, Any]`, `Mapping[str, Any]`.

Obrigatórios:

- Dataclasses imutáveis para os modelos e `TypedDict` para o que é JSON de
  verdade (veja "Modelos").
- Aliases `type` nomeados para formas recursivas ou compartilhadas —
  `JsonPrimitive`, `JsonValue`, `JsonObject` em `models/json_types.py`.
- `frozenset[str]` / `tuple[str, ...]` para coleções fixas de strings.
- `cast("TypedDictName", value)` nas fronteiras com o framework do HA que
  entregam um tipo permissivo (por exemplo, os itens da coleção de recursos do
  Lovelace).

Ao estreitar a assinatura de um callback fornecido pelo HA, o mypy reporta
`[override]` (violação de Liskov). Adicione `# type: ignore[override]` com um
comentário de uma linha explicando o estreitamento deliberado.

## Properties e `__init__`

- **Um valor fixo é uma constante `_attr_*` da classe; um valor que pode mudar é
  uma `@property`.** `translation_key` e `attribution` são constantes;
  `unique_id`, `device_info`, `available`, o estado e os atributos são
  properties. O `sensor/line_sensor.py` é o exemplo.
- **Nunca atribua `_attr_*` no `__init__` nem em um método.** O estado que a
  própria entidade guarda é um campo privado lido por uma property.
- Quando o corpo do `__init__` apenas chamaria `super().__init__(...)`, omita o
  `__init__` por completo e deixe o Python herdar o da classe pai.

## Imports

- Sem `from __future__ import annotations`. O Python 3.14 só avalia as anotações
  quando elas são lidas, então um nome importado sob `TYPE_CHECKING` dispensa
  aspas. As aspas permanecem em `cast("Name", value)` e nos colchetes de uma
  classe base.
- Imports relativos (`from .module import …`, `from ..models import …`) são o
  padrão, e o `TID252` é ignorado no projeto inteiro.
- Mova imports usados apenas para tipagem para um bloco `TYPE_CHECKING` (Ruff
  `TC001`/`TC003`).

- Comentários `noqa` são reservados a restrições inevitáveis do framework (por
  exemplo, `# noqa: ARG001` para parâmetros de callback do HA que precisam
  existir mas não são usados). Documente o motivo na própria linha quando não
  for óbvio. Nunca silencie uma regra para "agradar o ruff" — corrija o código.

## Docstrings

- Toda classe, função e método públicos (inclusive `@property`) e todo
  `__init__` têm docstring. O Ruff garante isso com `D102`/`D107`.
- As docstrings são escritas em pt-BR (veja [Idioma](#idioma)).
- Uma única frase costuma bastar. Descreva o *contrato* ou o *porquê*, não a
  implementação óbvia.
- Docstring de módulo no topo de todo arquivo `.py`.
- Evite repetir o tipo — a assinatura já faz isso.

## Comentários

- O padrão é **não comentar**. Adicione um comentário apenas quando o *porquê*
  não for óbvio a partir do código: uma restrição oculta, um contorno, uma
  invariante sutil ou uma sobreposição deliberada do sistema de tipos.
- Nunca descreva *o que* o código faz — identificadores bem nomeados cuidam
  disso.
- **Sem divisores de seção** como `# --- API payloads ---` para agrupar
  declarações relacionadas. Se um arquivo tem tantas seções que você sente falta
  de separadores visuais, divida-o em vários arquivos.

## Logging

- Cada módulo usa o `LOGGER` do pacote, definido em `const.py`
  (`LOGGER: Logger = getLogger(__package__)`); nunca chame
  `logging.getLogger(...)` de forma avulsa.
- As mensagens de log são código e permanecem em inglês.
- Use **formatação `%` tardia**, nunca f-strings — elas forçam a interpolação
  mesmo quando o nível está filtrado:

  ```python
  LOGGER.debug("Serving the last known lines: %s", exception)   # ✓
  LOGGER.debug(f"Serving the last known lines: {exception}")    # ✗
  ```

- Níveis:
  - `debug` — o que se repete a cada consulta: resumos, campos ignorados e
    falhas dentro do período de tolerância. Depois dele, o próprio coordinator
    registra a falha uma vez, e a volta também.
  - `info` — eventos únicos do ciclo de vida (setup concluído).
  - `warning` — uma condição recuperável que o usuário precisa conhecer e que
    não se repete a cada consulta.
  - `error` / `exception` — falhas irrecuperáveis no ciclo atual; use
    `exception` com exceções capturadas dentro de blocos `except` para obter o
    traceback completo.

## Mensagens de erro

- Formato: `"Failed to <verb> <object>: <cause>"`, em que `<cause>` é a exceção
  ou um motivo curto. Mantenha-as curtas e fáceis de localizar com grep.
- As exceções próprias seguem a mesma hierarquia:
  `MetroSPApiClientError` (base) → `MetroSPApiClientCommunicationError`
  (timeout, conexão, DNS, status HTTP de erro). A API do Metrô SP não exige
  autenticação, então não existe `AuthenticationError`. Encapsule os erros crus de
  origem na fronteira do cliente da API; tudo o que fica acima captura apenas a
  hierarquia própria.
- Uma resposta sem nenhuma linha aproveitável é erro do cliente: o parser levanta
  `MetroSPApiClientError`, nunca um `KeyError`. Um defeito em uma linha só afeta
  aquela linha.
- As mensagens citam o caminho da requisição, nunca a URL completa.

## Coordinator e runtime data

- Todo o estado da API passa por `entry.runtime_data: MetroSPData`
  (`models/runtime_data.py`). Nunca guarde estado da integração em `hass.data`
  (a única exceção neste repositório é a sentinela
  `_STATIC_PATH_REGISTERED_KEY` de `card/registration.py`, que vale por `hass`,
  não por entry).
- O `MetroSPLinesCoordinator` é tipado como
  `DataUpdateCoordinator["dict[int, MetroSPLine]"]`, indexado pelo código da
  linha, e recebe a entry e o cliente no construtor. Erros do cliente devolvem os
  últimos dados conhecidos durante `FAILURE_GRACE_PERIOD` (5 min) e só viram
  `UpdateFailed`, com `translation_key`, depois disso.
- O coordinator usa `always_update=False`: os modelos se comparam por valor, e o
  HA não reescreve estados quando nada mudou.
- A API do Metrô SP não exige autenticação, então não existe
  `ConfigEntryAuthFailed` nem fluxo de reauth. Não adicione um, a menos que a
  API de origem passe a exigir autenticação.

## Config / diagnostics

- O `config_flow.py` tem um único passo, `async_step_user`, apoiado em um
  auxiliar `_async_validate`. A API não tem credenciais, então não há fluxo de
  reauth, de reconfigure nem de options. Mantenha assim até o contrato da API
  mudar.
- Não existe `repairs.py` — a integração hoje não tem nenhuma condição
  recuperável a expor. Introduza a plataforma junto com a primeira issue real
  que ela levantar, nunca como um esqueleto sem uso.
- O `manifest.json` declara `single_config_entry`, então o fluxo não define
  unique_id, e `integration_type: service`, porque a entry é um serviço público,
  e não um dispositivo.
- O `diagnostics.py` devolve `MetroSPDiagnosticsPayload`, sem o título da entry,
  que o usuário pode editar. Não há segredos em
  `entry.data`, então `TO_REDACT` está vazio — mantenha a chamada a
  `async_redact_data` no lugar, para que adicionar uma chave a ocultar no
  futuro seja uma mudança de uma linha.

## Traduções

- Dois locales: `en.json` e `pt-BR.json`. O `tests/test_translations.py`
  parametriza sobre todos os locales e falha se os conjuntos de chaves
  aninhadas divergirem.
- As strings do fluxo ficam em `config.step.<step_id>`; os nomes de entidade,
  em `entity.sensor.<key>.name` (a translation key do sensor é `operation`); os
  erros exibidos ao usuário, em `exceptions.<key>.message`.

## Hooks de pre-commit

O `pre-commit` é uma dependência de desenvolvimento (declarada em
`pyproject.toml`), e o `.pre-commit-config.yaml` executa os comandos de lint
como **hooks locais via `uv run`** (ruff format, ruff check, mypy); assim o hook
sempre usa exatamente as versões fixadas em `pyproject.toml` — sem um pin
separado que possa divergir. Instale uma vez por clone:

```bash
pre-commit install
```

O hook executa os mesmos gates do CI a cada commit. Ignore-o apenas em um
`git commit --no-verify` de emergência e, em seguida, execute de novo os
comandos de lint (`uv run ruff format .`, `uv run ruff check . --fix`,
`uv run mypy`).

## Conventional commits

Todos os commits seguem o
[Conventional Commits](https://www.conventionalcommits.org/), que o
`release-autopilot` interpreta para incrementar a versão e escrever as notas da
release e o `CHANGELOG.md`:

| Tipo | Significado | Incremento |
|---|---|---|
| `feat` | Nova funcionalidade | minor |
| `fix` | Correção de bug | patch |
| `perf` | Melhoria de desempenho | patch |
| `deps` | Atualização de dependência | patch |
| `docs` | Apenas documentação | nenhum |
| `refactor` | Refatoração sem mudança de comportamento | nenhum |
| `test` | Mudança apenas em testes | nenhum |
| `ci` | Mudança de CI / ferramentas | nenhum |
| `chore` | Qualquer outra coisa (raramente) | nenhum |

- Assunto: em pt-BR, no imperativo, em minúsculas, sem ponto final. O tipo e o
  escopo ficam sempre em inglês.
- Use escopos quando forem úteis:
  `fix(sensor): usa o status quando a descrição vem vazia`.
- Um rodapé `BREAKING CHANGE:` (ou `!` depois do tipo) incrementa a versão
  major.

## Lint e verificação

- A configuração do Ruff fica em `pyproject.toml` (`[tool.ruff]`), com `select = ["ALL"]`.
- A configuração do Mypy fica em `pyproject.toml` (`[tool.mypy]`). Execute ambos
  diretamente com `uv run ruff check .` e `uv run mypy`.
- Depois de cada mudança, execute `uv run ruff format . && uv run ruff check . --fix && uv run mypy && uv run pytest`.
  Os dois gates espelham o CI.
- Os testes ficam em `tests/`, espelhando a estrutura do código de produção. A
  API é simulada no transporte (fixture `answer`), nunca no cliente, e o
  `tests/test_compatibility.py` fixa o contrato com as instalações existentes. O
  gate de 90 % de cobertura (`[tool.pytest.ini_options]` em `pyproject.toml`)
  impede que código sem teste passe despercebido. Quando um teste exercita um
  estado impossível sob os novos tipos, atualize-o ou remova-o — nunca
  enfraqueça o tipo para satisfazer o teste.
