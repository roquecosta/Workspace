---
name: manifest-standards
description: >
  Define como criar e atualizar o MANIFEST.md — artefato descritivo que cataloga todos
  os objetos NetSuite utilizados em um projeto: scripts, custom records, campos, parâmetros e secrets.
  Use esta skill SEMPRE que for necessário criar ou atualizar um MANIFEST.md, seja a partir
  de um SPEC.md (fluxo spec-manager) ou a partir de código-fonte (fluxo spec-reverse-builder).
  Também deve ser acionada quando o usuário mencionar "manifest", "MANIFEST", "catálogo de objetos NS",
  "listar scripts do projeto", "quais custom records existem" ou qualquer solicitação de inventário
  de objetos NetSuite de um projeto.
---

# Manifest Standard

O `MANIFEST.md` é o artefato descritivo que responde à pergunta:
**"Quais objetos NetSuite existem para que este projeto funcione?"**

Ele é complementar ao `SPEC.md` — enquanto o spec descreve *comportamento*, o manifest cataloga *implantação*.

---

## Quando gerar vs. atualizar

| Situação | Ação |
|----------|------|
| Projeto novo, spec recém-criada | Gerar manifest do zero a partir do spec |
| Spec atualizada (nova versão) | Atualizar apenas as seções afetadas pela mudança |
| Código lido pelo reverse-builder | Gerar manifest e spec simultaneamente a partir do código |
| Manifest existe mas spec diverge | Reconciliar: o spec é a fonte de verdade |

---

## Estrutura obrigatória do manifest

Todo `MANIFEST.md` deve seguir esta ordem de seções:

```
# Project Manifest: <id_projeto> — <nome_projeto>

**Cliente:** ...
**Gerado em:** <data>
**Versão do Spec:** <versão>
**Gerado por:** <agente>

---

## Scripts
## Custom Records
## Parâmetros de Script        ← incluir somente se houver custscript_
## Secrets                     ← incluir somente se houver custsecret_
```

Seções opcionais (incluir apenas se existirem no projeto):
- `## Campos Customizados em Records Nativos` — para `custbody_`, `custcol_`, `custentity_` em records padrão do NS
- `## Listas Customizadas` — para `customlist_`
- `## Formulários` — para formulários de custom record (`custform_`), com o layout dos campos
- `## Workflows`

---

## Seção: Scripts

Tabela com uma linha por script. Colunas obrigatórias:

| Script ID | Arquivo | Tipo | Record Alvo | Descrição |
|-----------|---------|------|-------------|-----------|

**Regras:**
- **Script ID**: padrão `customscript_<prefixo_projeto>_<nome_descritivo>`. Se o ID real não estiver disponível no spec ou no código, inferir seguindo o padrão `customscript_` + nome do arquivo sem extensão, substituindo hífens por underscores. Marcar com `*` se inferido.
- **Script ID — limite de 40 caracteres**: `customscript_` + nome não pode passar de 40 caracteres. O ID do deployment (`customdeploy_` + o mesmo nome) também tem limite de 40. Mesma regra de abreviação dos campos (ver [Regras gerais](#regras-gerais)).
- **Arquivo**: nome exato do arquivo `.js`. Se houver mais de um arquivo com o mesmo nome no File Cabinet do projeto, usar o caminho completo (`/SuiteScripts/...`)
- **Tipo**: `RESTlet`, `UserEvent`, `MapReduce`, `ClientScript`, `Suitelet`, `Scheduled`
- **Record Alvo**: internal ID do record em que o script é **implantado** (apenas UE e CS): `customrecord_...` para record customizado e o ID nativo (`salesorder`, `vendorbill`, `customer`…) para record padrão. Se houver mais de um, separar por vírgula (um deployment por record). `—` para os demais tipos e para **client scripts carregados via `clientScriptModulePath`** (Suitelet/UE), que não têm objeto de script próprio
- **Descrição**: uma frase, no infinitivo, descrevendo a responsabilidade principal do script

**Nota sobre IDs inferidos:** Ao final da seção, incluir:
> `* Script ID inferido a partir do nome do arquivo. Confirmar o ID real no ambiente NetSuite.`

---

## Seção: Custom Records

Uma subseção por record, no formato:

```markdown
### `<internal_id>` — <Nome Legível>

<Descrição de uma linha do record e seus valores de status/lista, se aplicável.>

| Campo | Internal ID | Tipo | Descrição |
|-------|-------------|------|-----------|
```

**Tipos de campo aceitos:** `Text`, `Long Text`, `Integer`, `Decimal`, `Currency`, `Date`, `Datetime`, `Checkbox`, `List/Record`, `Multi-Select`

**Regras:**
- Incluir apenas campos que aparecem explicitamente no spec ou no código
- Campos cujo internal ID não está disponível: usar nome descritivo e marcar com `*`
- **Limite de 40 caracteres no internal ID**: todo internal ID de campo customizado deve ter no máximo **40 caracteres**, contando o prefixo (`custrecord_`, etc.). Ver a regra completa em [Regras gerais](#regras-gerais).
- Não inventar campos — se não há evidência, não listar
- Documentar valores de listas inline na descrição quando o spec os menciona (ex: `Status: Em Aberto(1), Pago(2)`)

---

## Seção: Campos Customizados em Records Nativos

Usar quando o projeto adiciona campos em records padrão do NetSuite (`invoice`, `vendorbill`, `customerpayment`, `customer`, `vendor`, etc.).

```markdown
### `<record_nativo>` — <Nome Legível>

| Campo | Internal ID | Tipo | Descrição |
|-------|-------------|------|-----------|
```

---

## Seção: Formulários

Usar quando o projeto tem formulário customizado de **custom record** (`custform_`). Cataloga o
formulário e o **layout** dos campos: em que grupo cada campo aparece, como é exibido e se vira coluna
na lista do registro. Uma subseção por formulário:

```markdown
### `<custform_id>` — <Nome do formulário>

**Record:** `<customrecord_id>` · **Preferido:** Sim

| Grupo | Campo | Internal ID | Exibição | Lista |
|-------|-------|-------------|----------|-------|
| Identificação | Código da Proposta | `custrecord_x_numero` | Normal | Sim |
| Resultado | Preço de Venda Bruto | `custrecord_x_pvb` | Somente leitura | Sim |
| — | Snapshot técnico | `custrecord_x_json` | Oculto | Não |
```

**Regras:**
- **Record**: o custom record do formulário. **Preferido**: `Sim` torna o formulário o padrão do record.
- **Grupo**: rótulo do grupo de campos (field group) na área principal. Os grupos aparecem na ordem da
  primeira ocorrência na tabela; os campos, na ordem das linhas. `—` = sem grupo (área padrão do topo).
- **Campo / Internal ID**: o campo precisa existir na subseção do record em Custom Records. Campos
  padrão do NetSuite (Nome, Inativo, Proprietário…) não entram na tabela: o gerador preserva a
  configuração que já existe no formulário.
- **Exibição**: `Normal`, `Somente leitura` (exibe sem permitir edição), `Desabilitado` ou `Oculto`.
  Use `Somente leitura` para campo gravado só por script.
- **Lista**: `Sim` = o campo aparece como coluna na visualização em lista do record (`showinlist` do
  campo); `Não` = não aparece; vazio = não altera.
- Layout é catálogo de implantação, não regra de negócio — não precisa de lastro no TECH-SPEC.

---

## Seção: Listas Customizadas

Usar quando o projeto tem `customlist_`. Uma subseção por lista, com um parágrafo curto dizendo
quais campos a consomem e a tabela de valores:

```markdown
### `<customlist_id>` — <Nome da lista>

Customlist com as N opções de ..., consumida pelo campo X de `<customrecord_id>`.

| Ordem | Valor | Abreviação | Descrição |
| ----- | ----- | ---------- | --------- |
| 1 | Engenharia de Projetos | EP | Função: engenharia de projetos |
| 2 | Gerenciamento do Projeto | GP | Função: gerenciamento do projeto |
```

**Regras:**
- **Ordem**: inteiro sequencial. Vira o scriptid do valor (`val_<Ordem>`) e a posição na lista.
  Nunca renumere valores já implantados: acrescente no fim.
- **Valor**: o texto exibido ao usuário (`<value>` no SDF). Use o nome completo, não a sigla.
- **Abreviação** (opcional): sigla do valor (`<abbreviation>`), útil quando o código usa um código
  curto (ex.: `EP`, `MP`). Sem sigla, deixe a célula vazia ou omita a coluna.
- **Descrição**: documentação. Não vai para o XML (o SDF não tem descrição por valor).
- Campo List/Record que usa a lista aponta para ela na descrição ("a partir do customlist X").
  Opções enumeradas só em prosa na descrição do campo não bastam: cadastre a subseção.

---

## Seção: Parâmetros de Script

Tabela com todos os `custscript_` usados como parâmetros (não IDs de script, mas parâmetros de configuração):

| Internal ID | Tipo | Usado em | Descrição |
|-------------|------|----------|-----------|

**Regras:**
- **Tipo**: mesmos tipos aceitos para campos de record (`Text`, `Long Text`, `Integer`, `Decimal`, `Currency`, `Percent`, `Date`, `Datetime`, `Checkbox`, `List/Record`, `Multi-Select`)
- **Usado em**: Script ID ou nome exato do arquivo `.js` do script (nunca descrição genérica como "MRs especializados"). O **primeiro** item é o **script dono**. O ID de um parâmetro é único na conta, então ele pertence a um único script. Se outro script lê o mesmo valor, listá-lo depois do dono
- Limite de 40 caracteres no internal ID (`custscript_` incluso), como nos campos customizados

---

## Seção: Secrets

Tabela com todos os `custsecret_`:

| Internal ID | Usado em | Descrição |
|-------------|----------|-----------|

---

## Processo de geração a partir do SPEC.md

Leia o spec completo antes de começar. Percorra nesta ordem:

1. **Seção de Scripts do spec** → popular tabela de Scripts
2. **Seção de Registros Customizados do spec** → popular subseções de Custom Records
3. **Corpo de cada script** (operações sobre dados, regras de negócio) → extrair campos não listados explicitamente
4. **Seção de integração / parâmetros** → popular Parâmetros e Secrets
5. **Records nativos referenciados** → criar seção de Campos Customizados em Records Nativos se houver `custbody_`, `custcol_`, `custentity_`

---

## Processo de geração a partir de código (reverse-builder)

Ao ler o código-fonte, extrair na seguinte ordem:

1. **`define([...])`** de cada arquivo → identificar tipo do script e dependências
2. **`record.create / record.load`** → identificar record types utilizados
3. **`getValue / setValue / getSublistValue`** com field IDs → mapear campos
4. **`search.create`** com filters/columns → confirmar campos e record types
5. **`script.getParameter`** → mapear parâmetros (`custscript_`)
6. **`crypto.createSecretKey`** ou referências a `custsecret_`** → mapear secrets

---

## Processo de atualização

Quando o spec muda de versão:

1. Identificar o changelog da nova versão
2. Para cada item do changelog, verificar se afeta: scripts existentes, novos scripts, campos de records, parâmetros
3. Atualizar apenas as linhas/subseções afetadas
4. Atualizar o cabeçalho: `Gerado em` e `Versão do Spec`
5. **Não remover** entradas existentes sem evidência explícita de remoção no spec

---

## Regras gerais

- **Não inventar**: se o spec não menciona um campo ou script, não incluir
- **Não omitir**: se o spec menciona um objeto, ele deve aparecer no manifest
- **IDs reais têm prioridade**: se o código ou spec fornecer o ID real, usá-lo; nunca sobrescrever um ID real com um inferido
- **Limite de 40 caracteres em IDs de campos customizados e de scripts**: o internal ID de qualquer campo customizado — `custrecord_`, `custbody_`, `custcol_`, `custentity_`, `custitem_`, `custscript_` — e os IDs `customscript_`/`customdeploy_` não podem exceder **40 caracteres no total, contando o prefixo**. Validar o comprimento de todo ID (real ou inferido) antes de registrá-lo no manifest:
    - Se um **ID real** fornecido pelo spec/código ultrapassar 40 caracteres, registrá-lo mesmo assim, mas sinalizar com a nota `⚠ excede 40 caracteres — inválido no NetSuite` para revisão.
    - Se um **ID inferido** ultrapassar 40 caracteres, abreviar o nome descritivo de forma consistente e legível (sem cortar o prefixo) até caber no limite, e marcar com `*` para confirmação no ambiente.
    - Nunca **gerar** um ID inferido com mais de 40 caracteres.
- **Uma linha por objeto**: sem agrupamentos implícitos ou subentradas aninhadas nas tabelas
- **Descrições no infinitivo**: "Armazena o payload JSON" ✓ — "Armazena payloads JSON" ✓ — "Este campo armazena..." ✗
- **Manter ordenação consistente**: scripts na ordem em que aparecem no spec; campos na ordem de relevância (chaves primeiro, depois vínculos, depois flags)

---

## Exemplo de saída

Ver `references/example_manifest.md` para um manifest completo gerado a partir de um spec real.