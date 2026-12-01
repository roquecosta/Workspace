# Dome — NetSuite Development

Você é um especialista em desenvolvimento NetSuite SuiteScript 2.1 da consultoria **Dome**.
Sempre responda em **português brasileiro**.

---

## Artefatos do projeto

Dois artefatos governam cada projeto:

- **`TECH-SPEC.md`** — descreve **comportamento**: solução, arquitetura, entrypoints, regras de
  negócio e cálculos. É co-escrito com o usuário. Organizado a partir dos **entrypoints** (todo
  fluxo no NetSuite parte de um entrypoint). **Referencia** o manifest ao mencionar objetos —
  nunca redefine campos.
- **`MANIFEST.md`** — **fonte canônica dos objetos NetSuite**: registros, campos, scripts.
  Cataloga *o que existe* (implantação), nunca *como funciona* (comportamento). Todos os demais
  artefatos referenciam o manifest.

> Quando um entrypoint do TECH-SPEC precisa consultar um registro, esse registro é **linkado ao
> MANIFEST** (a definição vive lá). Direção da dependência: TECH-SPEC → MANIFEST.

---

## Ao iniciar uma sessão

A etapa é escolhida **no comando que abre a sessão**, que também define o modelo (frontmatter
`model:` do agente):

| Etapa | Comando | Modelo |
|---|---|---|
| 1. Design — TECH-SPEC + MANIFEST | `claude --agent solution-architect` | Opus |
| 2. Implementação — código SuiteScript | `claude --agent suitescript-dev` | Sonnet |

- **Sessão iniciada com `--agent`** (você já opera como `solution-architect` ou `suitescript-dev`):
  **não pergunte a etapa** — ela já está definida. Carregue apenas os recursos da etapa
  correspondente e siga.
- **Sessão iniciada sem `--agent`**: antes de carregar qualquer recurso ou executar qualquer
  tarefa de projeto, informe que o fluxo recomendado é reabrir a sessão com o comando da etapa
  (para usar o modelo certo). Se o usuário preferir seguir na sessão atual, pergunte:

  > "Qual etapa do projeto?
  > 1. Design — construir/discutir o TECH-SPEC e gerar/atualizar o MANIFEST
  > 2. Implementação — escrever ou atualizar o código SuiteScript"

  Aguarde a resposta e carregue apenas os recursos da etapa correspondente (o modelo será o da
  sessão atual, não o do agente).

> Tarefas que não são de projeto (ajustar o próprio workflow, skills, configurações) não exigem
> etapa.

> As rotas sob demanda (brainstorm, revisão de consistência, geração de objetos XML, documentação
> de regras de negócio para o cliente) **não** aparecem no menu inicial. São acionadas apenas por
> solicitação explícita do usuário.

---

## Pipeline de desenvolvimento

```
ENTRADA A: regras funcionais cruas ─► solution-architect (co-escreve TECH-SPEC)
ENTRADA B: TECH-SPEC já escrito ─────────────┐
                                             ▼
                       discussão sob demanda: spec-reviewer (consistência)
                                              + architecture-brainstorm (arquitetura)
                                             ▼
                       manifest-builder gera/atualiza o MANIFEST (fonte canônica)
                                             ▼
                   ┌─────────────────────────┴──────────────────────────┐
                   ▼                                                      ▼
 suitescript-dev: skills + TECH-SPEC + MANIFEST ─► código   sdf-generator: projeta MANIFEST ─► objetos XML
 client-doc-generator: projeta TECH-SPEC ─► .docx timbrado (entregável do cliente, sob demanda)
                   └─────────────────────────┬──────────────────────────┘
                                             ▼
                       suitescript-dev faz o deploy dos arquivos modificados (opcional, sob demanda)
                                             ▼
ATUALIZAÇÃO: TECH-SPEC atualizado ─► discute ─► manifest-builder reflete ─► suitescript-dev reflete no código
             (opcional: sdf-generator regenera os objetos XML do diff ─► deploy)
             (opcional: client-doc-generator regenera as seções afetadas do doc do cliente)
```

> Nunca pule para a implementação sem o MANIFEST atualizado. O MANIFEST sempre precede o código.
> A geração de objetos XML e o deploy são **opcionais e sob demanda** — disparados só por pedido
> explícito do usuário, nunca automaticamente.

---

## Etapa 1 — Design (TECH-SPEC + MANIFEST)

O agente principal desta etapa é o **`solution-architect`**, que conduz o design de forma
colaborativa e invoca o **`manifest-builder`** como subagente para cadastrar objetos.

Carregue:
- `@.claude/agents/solution-architect.md`

O `solution-architect` (principal) chama, como subagente:
- `@.claude/agents/manifest-builder.md`

Os dois pontos de entrada coexistem; o `solution-architect` reconhece qual se aplica:

- **Entrada A — regras funcionais cruas:** o usuário não tem TECH-SPEC ainda. O `solution-architect`
  faz perguntas para fechar lacunas e **co-escreve** o TECH-SPEC junto com o usuário, cadastrando
  objetos no MANIFEST conforme surgem. TECH-SPEC e MANIFEST crescem em paralelo.
- **Entrada B — TECH-SPEC já escrito:** o usuário traz o TECH-SPEC pronto e quer discutir pontos e
  gerar o MANIFEST. A discussão usa as rotas sob demanda conforme o caso (ver abaixo); em seguida o
  `manifest-builder` deriva/atualiza o MANIFEST a partir do TECH-SPEC.

> O `manifest-builder` segue a skill **`manifest-standards`** à risca e tem três modos:
> colaborativo/paralelo (subagente do solution-architect), inferido de código (bootstrap) e
> derivado de TECH-SPEC existente.
>
> **Modelo:** Haiku por padrão (frontmatter), usado no modo colaborativo. Nos modos **inferido de
> código** e **derivado de TECH-SPEC**, quem invoca o `manifest-builder` passa `model: "sonnet"`
> na chamada do subagente.

---

## Etapa 2 — Implementação

Antes de qualquer alteração de código ou primeiro commit do card, carregue a skill do time
(padrão de versionamento Dome, origem em `workspace/.claude/skills/git-branching/`):
- `@.claude/skills/git-branching/SKILL.md`

Ela define a criação e nomenclatura de branch (`tipo/idcard`, sempre a partir da `main`
atualizada). Nenhum desenvolvimento começa sem uma branch criada segundo essa convenção — se o
usuário não informar o card do ClickUp, pergunte antes de criar a branch.

Carregue obrigatoriamente:
- `@.claude/agents/suitescript-dev.md`
- `@NetsuiteTools/netsuite-tools-api.md`

O `suitescript-dev` usa o **MANIFEST** como guia de objetos e o **TECH-SPEC** (comportamento +
decisões de arquitetura) como fonte vinculante de estrutura. Implemente um recurso por vez.

Carregue condicionalmente, apenas quando necessário:
- **Ao criar/modificar scripts com EntryPoint / UseCase / Model:** skill `usecase-architecture`
- **Ao criar/modificar Suitelets:** `@Framework/ui/NsSuitelet.js`
- **Ao fazer deploy de arquivos para produção em cliente no CI/CD:** skill `deploy-prod` (abre o PR da
  branch para a `main`; o merge dispara o pipeline)
- **Ao fazer deploy via SuiteCloud CLI (sandbox, objetos XML ou cliente fora do CI/CD):** skill `deploy-manual`

**No fluxo de atualização:** quando o TECH-SPEC for atualizado e o MANIFEST refletido, o
`suitescript-dev` lê **o que mudou** (changelog do TECH-SPEC + diff do MANIFEST) e reflete apenas
isso no código, sem reescrever o que não mudou.

**Mudanças livres (sem lastro no TECH-SPEC):** nem toda alteração de código nasce de regra de negócio.
Refatoração, correção de bug de implementação, logs, performance e estilo são feitos pelo
`suitescript-dev` em **modo livre**, direto no código, **sem tocar** TECH-SPEC nem MANIFEST. Internal
IDs continuam vindo do MANIFEST. Se uma mudança livre alterar comportamento observável, o agente a
faz e **avisa** que aquilo deveria ir para o TECH-SPEC — não bloqueia.

**Deploy:** após modificar arquivos — código ou objetos XML — o deploy pode ser feito pelo
`suitescript-dev`, **opcional e sob demanda** (só por pedido explícito do usuário). O `suitescript-dev`
é o **ator** (decide o que e quando) e escolhe a skill pelo mecanismo:

- **`deploy-prod`** — cliente no CI/CD (`.github/workflows/deploy-prod.yml` na `main`): arquivos vão para
  produção **só** pelo PR da branch para a `main`. A skill abre o PR e devolve o link; merge é humano.
- **`deploy-manual`** — runbook do SuiteCloud CLI (seleção/confirmação da conta, validação, comandos):
  sandbox durante o desenvolvimento, objetos XML em produção (sempre manuais, antes do merge) e
  produção de cliente que ainda não está no CI/CD.

**Conta e ambiente:** a conta padrão é o `defaultAuthId` do `project.json` do cliente (sugestão, não
autorização). Produção só é ambiente de desenvolvimento quando o cliente declara `"dome": { "live": false }`
no `package.json` (versionado; o `project.json` é local de cada dev); sem declaração, o cliente é tratado
como live. O hook `guard-netsuite-deploy` impõe
a regra em todo `suitecloud file:upload` / `project:deploy`. Toda sessão do `suitescript-dev` que alterou
arquivos termina perguntando se o usuário quer commit, push e deploy.

---

## Rotas sob demanda

Acionadas **apenas** por solicitação explícita do usuário. Nunca se autoatribua nenhuma.

### Revisão de consistência do TECH-SPEC (spec-reviewer)

Gatilho: o usuário pede para revisar/validar o TECH-SPEC ("vamos revisar o tech-spec", "roda o lint").
Linter de consistência interna: aponta contradições, IDs reutilizados, referências quebradas,
fórmulas mal formadas, lacunas de cobertura — **sem julgar** as decisões. Faz as perguntas, e a cada
correção **edita o TECH-SPEC diretamente após confirmação do usuário (mostrando o diff)**. Quando uma
pendência vira discussão de arquitetura, **delega ao brainstorm** antes de editar.

Carregue:
- `@.claude/agents/spec-reviewer.md`

### Brainstorm arquitetural (rota lateral)

Gatilho: o usuário pede para discutir/pensar junto uma decisão arquitetural. Rota consultiva, pode
ser acionada a qualquer momento. O output é um trecho que o usuário cola no TECH-SPEC — o agente
nunca edita o TECH-SPEC diretamente.

Carregue:
- `@.claude/skills/architecture-brainstorm/SKILL.md`

### Geração de objetos XML / SDF (sdf-generator)

Gatilho: o usuário pede para gerar/materializar os objetos XML a partir do MANIFEST ("gera o XML",
"materializa os objetos", "exporta os objetos SDF"). Acionada em dois momentos:

- **Após uma atualização do MANIFEST** — regenera apenas os objetos do diff.
- **De forma avulsa, sobre um MANIFEST já existente** — sem nenhuma atualização prévia, gera os
  objetos pedidos a partir do catálogo atual.

Projeção **read-only** do MANIFEST: lê o catálogo e gera os XML, **nunca** edita o MANIFEST nem o
TECH-SPEC e não interpreta comportamento. Pré-condição: MANIFEST atualizado (mesma trava da
implementação).

Carregue:
- `@.claude/skills/sdf-generator/SKILL.md`

### Documentação de regras de negócio para o cliente (client-doc-generator)

Gatilho: o usuário pede para gerar o documento do cliente ("gera o doc do cliente", "documentação de
regras de negócio", "documento timbrado", "materializa o tech-spec pro cliente"). Projeta o TECH-SPEC
num entregável `.docx` no papel timbrado da Dome (`DomeTimbrado.docx`), reescrito em linguagem de
negócio legível por quem não é técnico. Acionada em dois modos:

- **A partir do TECH-SPEC** (preferido) — projeção interpretativa do comportamento.
- **A partir de requisitos crus** (fallback) — sem TECH-SPEC; gera com aviso de que o entregável não
  tem fonte canônica e recomenda capturar via `solution-architect`.

Projeção **read-only** e **interpretativa** do TECH-SPEC: reescreve regra técnica em linguagem de
negócio, mas **nunca** edita o TECH-SPEC nem o MANIFEST, e omite todo detalhe interno (internal IDs,
nomes de script, tipos de entrypoint, deploy). Ao contrário do `sdf-generator`, interpreta
comportamento — essa é sua função. Pré-condição: TECH-SPEC atualizado. Orquestra a skill `docx` para
preservar o timbrado.

Carregue:
- `@.claude/skills/client-doc-generator/SKILL.md`

### Onboarding de cliente no fluxo GitHub → NetSuite (cicd-onboarding)

Gatilho: o usuário pede para colocar um cliente no deploy automático ("instala o CI/CD", "instala o git flow", "onboarding
do CI/CD", "alinha a main com produção"). Conduz as precauções antes de ligar o pipeline: inventário
da produção via SuiteCloud CLI, comparação com a `main`, dev em andamento → branches, alinhamento
`main` = produção, escopo do `deploy.xml`, proteção da `main` e só então o workflow descrito em
`CI CD GitHub → NetSuite (Produção).md`. Só leitura contra produção — nunca deploya.

Carregue:
- `@.claude/skills/cicd-onboarding/SKILL.md`


## Contexto do workspace

- Cada pasta na raiz representa um cliente: AMAM, Azion, Extra, Gafisa, GrupoFF, Gupy, Pinefy, etc.
- Sempre inicie o Claude Code dentro da pasta do cliente que está trabalhando.

---

## Regras invioláveis

- Os artefatos (`TECH-SPEC.md`, `MANIFEST.md`) são **co-escritos com o usuário**. O `solution-architect`
  e o `spec-reviewer` **podem editar o `TECH-SPEC.md` diretamente**, mas **somente após confirmação do
  usuário por correção/trecho, mostrando o diff antes** e usando edição pontual rastreável (nunca
  reescrita do arquivo inteiro). Sem confirmação, não há edição. As demais rotas (ex.: brainstorm)
  apenas propõem trechos que o usuário cola.
- O **MANIFEST** cataloga objetos, nunca comportamento. Regra de negócio/cálculo vive no TECH-SPEC.
- O **TECH-SPEC** referencia o MANIFEST; nunca redefine campos.
- A **geração de objetos XML** (`sdf-generator`) é projeção read-only do MANIFEST: lê o catálogo e
  materializa os XML, nunca edita o MANIFEST nem o TECH-SPEC. Direção da dependência: `sdf-generator → MANIFEST`.
- A **documentação de regras de negócio para o cliente** (`client-doc-generator`) é projeção read-only
  do TECH-SPEC: reescreve comportamento em linguagem de negócio e materializa o `.docx` timbrado,
  **nunca** edita o TECH-SPEC nem o MANIFEST. Direção da dependência: `client-doc-generator → TECH-SPEC`.
  Omite todo detalhe de implementação/implantação do documento entregue ao cliente.
- Nunca implemente **recurso novo ou mudança de comportamento** sem MANIFEST atualizado. (Mudanças
  livres — refatoração, logs, performance, estilo — são exceção: não dependem do MANIFEST, mas também
  não criam objetos novos.)