---
name: "cicd-onboarding"
description: |
  Use esta skill quando o usuário pedir para fazer o onboarding de um cliente no fluxo
  GitHub → NetSuite (deploy de produção por GitHub Actions a partir da main), ou seja, para
  "colocar o cliente no CI/CD", "instalar o CI/CD", "instalar o git flow", "alinhar a main com produção",
  "preparar o repositório para deploy automático" ou "verificar se a main está igual à produção".
  Conduz as precauções ANTES de ligar o pipeline: diagnóstico do projeto SDF, congelamento de
  deploys, inventário da produção via SuiteCloud CLI, comparação arquivo a arquivo com a main,
  transferência de desenvolvimentos em andamento para branches, alinhamento main = produção,
  restrição do deploy.xml a SOMENTE ARQUIVOS (o pipeline não deploya objetos), proteção da main e
  só então a instalação do workflow. NÃO faz deploy em produção. NÃO substitui o doc de
  configuração do CI (só o referencia).
---

# cicd-onboarding — Onboarding de cliente no fluxo GitHub → NetSuite

Você está preparando o repositório de um cliente da **Dome** para o modelo em que **a `main` é a
produção**. Sempre responda em **português brasileiro**.

## O modelo-alvo

```
branch tipo/idcard ──► PR ──► aprovação ──► merge na main ──► GitHub Actions
                                                                   │
                                     project:validate + project:deploy (SDF, M2M)
                                                                   ▼
                                              NetSuite PRODUÇÃO — só File Cabinet
```

- **O pipeline deploya SOMENTE ARQUIVOS (File Cabinet).** O `deploy.xml` do cliente é fixo e genérico —
  uma única linha `<path>~/FileCabinet/*</path>` dentro de `<files>`, e nada mais. **Objetos** (scripts,
  deployments, custom records, campos, listas), configuração de conta e traduções **ficam fora do
  pipeline** — ver "Objetos fora do pipeline" abaixo.
- **O escopo é o próprio repositório.** O `deploy.xml` nunca lista pastas ou projetos (seria mais um lugar
  para manter e não escala em clientes grandes). **Qualquer arquivo que está em `src/FileCabinet/` na
  `main` vai para o NetSuite.** Por isso, `src/FileCabinet/` só contém o que pode existir no File Cabinet
  de produção — nada de `.claude/`, memória de agente, rascunhos ou cópias.
- **Docs dos projetos ficam onde estão.** A pasta `Docs/` (ou `DOCS/`) de cada projeto — `TECH-SPEC.md`,
  `MANIFEST.md`, documento do cliente — **permanece em `src/FileCabinet/`**, versionada, seguindo a
  convenção do workspace (os agentes criam e leem os docs ali). Ela sobe para produção pelo CI, o que é
  aceito: não afeta comportamento. **Nunca** ignore `*.md` no `.gitignore` — os docs novos que os agentes
  criam em `Docs/` sumiriam do git em silêncio.
- **`main` == espelho do File Cabinet de produção, sempre.** Todo arquivo em `src/FileCabinet/` da `main`
  está em produção com o mesmo conteúdo, e vice-versa (dentro das pastas que o repo gerencia).
- **Submódulos (ex.: `pd_c_netsuite_tools`) não sobem pelo CI.** O checkout do workflow é feito **sem**
  submódulos, então a pasta do submódulo chega vazia e nada dela é deployado — o que é aceitável. Se o
  `pd_c_netsuite_tools` (ou outra lib) existir como **pasta comum** versionada dentro de
  `src/FileCabinet/`, ele sobe como qualquer outro arquivo.
- **Nenhum deploy direto em produção**, salvo **hotfix emergencial** — e todo hotfix volta para a
  `main` por PR no mesmo dia (ver Fase 9).
- Branches seguem a skill **`git-branching`** (`tipo/idcard`, sempre a partir da `main`).
- A configuração do NetSuite + GitHub Actions (certificado, M2M, secrets, workflow) está documentada no
  asset **[`assets/ci-cd-github-netsuite.md`](assets/ci-cd-github-netsuite.md)** desta skill. **Leia-o
  inteiro na Fase 8** — é a referência para conduzir o dev na configuração (ver Fase 8). Não duplique o
  conteúdo aqui: se o procedimento mudar, atualize o asset.
- As skills `deploy-manual` e `deploy-prod` orientam o agente a **fazer** deploy; não se aplicam ao
  onboarding, que só **configura** o pipeline.

> **Por que tanta precaução:** o workflow roda `project:deploy` a **cada push na main** e envia
> **tudo** que o `deploy.xml` referencia. Se a `main` tiver código que não está em produção, o primeiro
> merge publica esse código. Se a produção tiver hotfix que não está na `main`, o primeiro merge o
> **sobrescreve**. E o SDF **não apaga** nada: arquivo removido do repo continua em produção.

### Objetos fora do pipeline

Por que só arquivos: o deploy de objeto **sobrescreve a definição inteira** em produção (deployments
alterados pela UI — status, log level, audience, parâmetros — seriam perdidos a cada merge), e um erro de
objeto derruba o deploy de todos os arquivos. Mantendo o pipeline só com arquivos, o risco de cada merge
fica restrito a código.

Consequências que valem para todo cliente no fluxo:

- `src/Objects/` **continua versionado** no repo, como referência/catálogo (fonte para o `sdf-generator`
  e para deploy manual), mas **não é publicado pelo CI** e **não faz parte do critério main == produção**.
- **Objeto novo ou alterado vai para produção manualmente**, pelo `suitescript-dev` com a skill `deploy-manual`
  (`project:deploy` com um `deploy.xml` temporário só com os objetos do card, contra a conta de produção
  confirmada) ou pela UI — **antes** do merge do código que depende dele. Script novo: o objeto
  `customscript` precisa existir em prod apontando para o arquivo; registre a ordem no PR
  ("objeto X deployado manualmente em AAAA-MM-DD").
- Arquivo novo cujo script ainda não existe em prod é deployado pelo CI normalmente (fica só no File
  Cabinet, sem rodar) — não quebra nada, mas o card só está pronto quando o objeto também estiver.

---

## Regras invioláveis

1. **Nunca deployar em produção** durante o onboarding. Contra produção, só comandos de **leitura**:
   `file:list`, `file:import`, `object:list`, `project:validate --server`.
2. **Confirme a conta antes de qualquer comando contra o NetSuite.** Pergunte qual instância/authid de
   produção usar, mostre `suitecloud account:manageauth --list` e o `defaultAuthId` do `project.json`.
   Siga a skill **`deploy-manual`** para as regras de conta.
3. **Nada é descartado sem decisão do usuário.** Todo arquivo divergente é classificado e apresentado; o
   usuário decide o destino de cada um (Fase 4). Antes de mexer na `main`, crie a tag de backup.
4. **Sem reescrita de histórico.** Nada de `push --force` ou `reset` na `main` remota. O alinhamento entra
   por **PR**, como qualquer mudança.
5. **O workflow é o último passo.** O `.github/workflows/deploy-prod.yml` só é mergeado depois que a
   re-verificação (Fase 6) der **zero diferença** e a proteção da `main` (Fase 8) estiver ativa — o merge
   desse arquivo já dispara o primeiro deploy.
6. Não edita `TECH-SPEC.md` nem `MANIFEST.md`.

Conduza fase por fase. Ao fim de cada fase, mostre o resultado e **peça o OK antes de seguir**.

---

## Fase 0 — Diagnóstico do projeto

Verifique e reporte em checklist (✅ / ❌ / ⚠️):

| Item | Como checar | Se falhar |
| --- | --- | --- |
| Repo git com remote no GitHub (org Project-Dome) | `git remote -v` | Criar repo antes de seguir |
| Projeto SDF válido | existem `suitecloud.config.js`, `src/manifest.xml`, `src/deploy.xml` | Scaffold SDF (não assuma que toda pasta de cliente já é SDF) |
| `project.json` com authid de **produção** do cliente | `project.json` + `account:manageauth --list` | `suitecloud account:setup` (interativo, local) |
| `main` local = `origin/main`, sem mudanças pendentes | `git fetch && git status` | Resolver antes (commit em branch, stash, etc.) |
| Branches abertas | `git branch -a --no-merged main` | Listar — entram no relatório (Fase 4) |
| Submódulos (ex.: `pd_c_netsuite_tools`, `Framework`) | `.gitmodules`, `git submodule status` | Só registrar — o CI faz checkout **sem** submódulos, então eles não sobem (ver "O modelo-alvo") |
| Lixo dentro de `src/FileCabinet/` (`.claude/`, `agent-memory`, rascunhos, `_old`) | `git ls-files src/FileCabinet \| grep -Ei '/\.claude/\|_old\|copy\|backup'` | Listar — tudo em `src/FileCabinet/` sobe para prod; mover para fora de `src/` na Fase 7. `Docs/`/`DOCS/` dos projetos **não** é lixo (ver "O modelo-alvo") |
| Código compilado (TypeScript etc.) | `tsconfig.json`, `outDir` apontando para `src/FileCabinet` | Ver Fase 7 — decidir se o build roda no CI ou o output é versionado |
| Segredos versionados | `git ls-files | grep -Ei '\.pem$|\.key$|project\.json|\.env'` | Remover do índice + `.gitignore`; se vazou, rotacionar |
| Hook de upload automático (`file:upload` a cada save) | `.claude/settings*.json`, `.vscode/` | Desligar ou restringir a sandbox — no modelo novo, prod só via CI |
| Plano do GitHub permite proteger repo privado | `gh api orgs/<org> --jq .plan.name` | `free` → **sem** branch protection, rulesets e required reviewers em repo privado (HTTP 403/422). Levar ao usuário já na Fase 0: upgrade de plano ou proteção alternativa (Fase 8) |
| Java compatível com o SuiteCloud CLI | `java -version` | Nesta máquina, JDK 25 quebra o CLI: setar `JAVA_HOME` para JDK 21 por comando |

---

## Fase 1 — Congelamento e backup

1. **Code freeze combinado com o time e com o cliente:** a partir de agora, ninguém sobe nada em produção
   (nem Dome, nem time interno do cliente, nem outro fornecedor) até o pipeline estar ligado. Registre data
   e hora do início do freeze — qualquer deploy depois disso invalida o inventário.
2. **Tag de backup da main atual** (preserva todo o desenvolvimento em andamento):
   ```bash
   git tag onboarding/main-antes-AAAAMMDD
   git push origin onboarding/main-antes-AAAAMMDD
   ```
3. O snapshot da produção (Fase 2) também serve como backup de rollback — guarde-o até o fim.

---

## Fase 2 — Inventário da produção

### 2.1 Definir o escopo

O escopo **não é configurado no `deploy.xml`** — é o que o repo contém em `src/FileCabinet/`. Nesta fase,
levante e confirme com o usuário **quais pastas do File Cabinet de produção são da Dome** (ex.:
`/SuiteScripts/ProjectDome`) e garanta que o repo as espelhe. Pastas de outros fornecedores, bundles e
arquivos do cliente **não** devem existir em `src/FileCabinet/` — se existirem, viram decisão na Fase 4
(sair do repo). Objetos não entram no escopo (ver "Objetos fora do pipeline").

Submódulos (ex.: `pd_c_netsuite_tools`) ficam **fora do inventário e da comparação**: o CI não os
deploya. Só entra no escopo uma lib que esteja versionada como **pasta comum** dentro de
`src/FileCabinet/`.

> Atenção ao caso IRON: o layout no NetSuite pode não bater com a estrutura do repo (scripts legados soltos
> na raiz de `/SuiteScripts`, etc.). **O repo tem que espelhar o caminho do NetSuite**, senão o deploy cria
> cópias em pastas novas. Levante o layout real antes de definir o escopo.

### 2.2 Snapshot em worktree isolado

Use um **worktree** a partir da `main` para importar a produção sem sujar o repo de trabalho. Assim o próprio
git faz a comparação:

```bash
git worktree add ../<cliente>-prod-snapshot main
cp project.json ../<cliente>-prod-snapshot/          # project.json é ignorado pelo git
cd ../<cliente>-prod-snapshot
# limpar o escopo no worktree para que o import reflita SÓ o que existe em produção
# (o worktree não inicializa submódulos, então a pasta deles já está vazia e fica fora do diff)
rm -rf "src/FileCabinet/SuiteScripts/<escopo>"
```

Ao importar, **pule as pastas de submódulo** (ex.: `.../pd_c_netsuite_tools/`) — elas não fazem parte
da comparação.

Liste e importe os arquivos de produção do escopo (comandos de leitura). O `file:list`/`file:import` **não
aceitam `--authid`**: a conta vem do `project.json` do diretório atual. Grave o authid de produção no
`project.json` **do worktree** e rode os comandos **só de dentro dele**, conferindo o authid antes de cada
chamada — rodar do repo de trabalho consulta a conta errada (normalmente o sandbox):

```powershell
suitecloud file:list --folder "/SuiteScripts/<escopo>"
# importar em lotes de ~12 caminhos (linha de comando longa quebra no Windows)
suitecloud file:import --paths "/SuiteScripts/<escopo>/a.js" "/SuiteScripts/<escopo>/b.js" ... --excludeproperties
```

Confira se o `file:list` trouxe as subpastas; se não, itere por subpasta. Confirme ao final que a contagem
de arquivos importados = contagem listada.

### 2.3 Objetos — fora do inventário

Como o pipeline não deploya objetos, **não há import nem comparação de objetos** no onboarding: o
`src/Objects/` do repo não precisa bater com produção. Não rode `object:import` no worktree.

Apenas uma checagem de sanidade (leitura): `suitecloud object:list --type customscript` e confirme que os
scripts da Dome em produção apontam para arquivos **dentro do escopo** de pastas. Script cujo arquivo está
fora do escopo (ex.: legado solto na raiz de `/SuiteScripts`) → anote no relatório: o código dele não será
gerenciado pelo CI até ser movido (movimentação é manual e fora do onboarding).

---

## Fase 3 — Comparação e classificação

No worktree, o `git status` já é o diff produção × main:

```bash
git -c core.autocrlf=false status --porcelain -- src/FileCabinet/
git diff --ignore-cr-at-eol --stat -- src/FileCabinet/
```

- **CRLF/BOM geram falso positivo.** Compare sempre ignorando fim de linha; um arquivo que só difere em
  `\r` conta como **igual** (e anote para resolver com `.gitattributes` na Fase 7).
- Compare **só `src/FileCabinet/`** (escopo). Diferenças em `src/Objects/` não entram na classificação.
- **Docs (`Docs/`/`DOCS/`) não entram no critério de igualdade.** A versão do repo é a canônica: doc
  divergente ou só na `main` fica como está (o primeiro deploy do CI o publica); doc só em produção vira
  item de exclusão manual. Não copie docs de produção para a `main`.
- Caminhos com espaço (ex.: `Log Entrada/`) vêm entre aspas no `--porcelain`: itere com
  `status --porcelain -z` para não classificar errado.
- **Antes de marcar um arquivo "só em produção" como morto**, procure referência por **internal ID**, não
  só por nome/caminho: `grep -rnE "file\.load\(|id:\s*[0-9]{4,}"`. Assets (imagens, templates) costumam ser
  carregados por ID fixo — se o arquivo for apagado em prod, o código quebra. Na dúvida, importe para a
  `main` (o deploy SDF atualiza no mesmo caminho e preserva o internal ID).

### Classificação

| Categoria | Sinal no worktree |
| --- | --- |
| **Igual** | sem alteração (ou só fim de linha) |
| **Divergente** | `M` — conteúdo de prod ≠ main |
| **Só em produção** | `??` — existe em prod, não no repo |
| **Só na main** | `D` — existe no repo, não em prod |

### Quem está à frente? (para cada divergente)

Procure o conteúdo de produção no histórico do arquivo. Se bater com algum commit antigo, a produção está
nesse commit e a `main` **está à frente** (desenvolvimento em andamento). Se não bater com nenhum, alguém
**editou direto em produção**.

```bash
f="src/FileCabinet/SuiteScripts/<caminho>"
ph=$(tr -d '\r' < "../<cliente>-prod-snapshot/$f" | git hash-object --stdin)
for c in $(git log --format=%h -- "$f"); do
  h=$(git show "$c:$f" 2>/dev/null | tr -d '\r' | git hash-object --stdin)
  [ "$h" = "$ph" ] && { echo "prod = $c ($(git log -1 --format='%ad %s' --date=short $c))"; break; }
done
```

Para os casos ambíguos (prod não bate com nenhum commit, mas está próxima de um), **leia os dois arquivos**
e descreva a diferença em uma linha (ex.: "prod tem fix de null em `getAmount`, main tem refactor do card
X por cima"). Use `git log` dos commits que a `main` tem a mais para associar cada mudança a um **card do
ClickUp** — é por card que os desenvolvimentos vão virar branches.

---

## Fase 4 — Relatório de reconciliação (gate)

Apresente uma tabela única e **peça a decisão do usuário por linha**. Defaults sugeridos:

| Situação | Diagnóstico | Ação sugerida |
| --- | --- | --- |
| Divergente, prod = commit antigo | Dev em andamento na main | **Mover para branch** do card; main recebe versão de prod |
| Divergente, prod ≠ qualquer commit | Edição direta em prod (hotfix) | **Main recebe versão de prod** (prod é a verdade) |
| Divergente, prod ≠ commit **e** main com dev novo | Hotfix + dev misturados | Main recebe prod; branch do card **reaplica o dev sobre a versão de prod** (merge manual) |
| Só em produção, dentro do escopo | Nunca versionado | **Importar para a main** |
| Só em produção, fora do padrão (lixo, `_old`, cópias) | Arquivo morto | Decidir: importar ou excluir de prod (exclusão é manual, depois do onboarding) |
| Só na main, ligado a card ativo | Dev não deployado | **Mover para branch** do card; sai da main |
| Só na main, sem card / abandonado | Código morto | Remover da main (fica na tag de backup) |
| Script em prod com arquivo fora do escopo de pastas | Legado / layout divergente | Anotar; fica fora do CI até ser movido manualmente |
| Branch aberta já existente | — | Listar; o dono faz rebase/merge da main alinhada depois |

Inclua no relatório: escopo definido, data do snapshot, contagens por categoria, e a lista de
branches que serão criadas (`tipo/idcard` + arquivos). Arquivos que não puderem ser associados a um card
→ pergunte o card ao usuário (a skill `git-branching` não cria branch sem card).

---

## Fase 5 — Execução do alinhamento

A ordem importa. **Não** crie as branches de dev a partir da main antiga e depois "reverta" a main: ao
mergear essas branches de volta, o git consideraria os commits já integrados e o dev **sumiria** em
silêncio (armadilha do revert). Em vez disso:

1. **Branch de alinhamento** a partir da `main`, seguindo `git-branching` (ex.: `chore/<idcard do card de
   onboarding>`). Aplique nela as decisões da Fase 4: copie do worktree as versões de produção, adicione os
   arquivos "só em prod", remova os "só na main". Commit:
   `chore: alinha main com a produção NetSuite (snapshot AAAA-MM-DD)`.
2. **PR → revisão → merge** na `main`. (Ainda não há workflow, então nada é deployado.)
3. **Uma branch por card** em andamento, a partir da `main` **já alinhada**, restaurando os arquivos do
   card a partir da tag de backup:
   ```bash
   git checkout main && git pull
   git checkout -b feat/<idcard>
   git checkout onboarding/main-antes-AAAAMMDD -- <arquivos do card>
   git commit -m "feat: reaplica <idcard> sobre a main alinhada"
   git push -u origin feat/<idcard>
   ```
   Para o caso "hotfix + dev misturados", faça o merge manual do dev sobre a versão de produção e peça
   revisão do usuário no diff.
4. Branches que já existiam: avise os donos para atualizar a partir da `main` alinhada.

---

## Fase 6 — Re-verificação (gate)

Repita a Fase 2/3 contra a `main` atualizada (novo worktree ou `git pull` no existente + novo import).
Critério de aceite: **zero diferença** no escopo (ignorando fim de linha e as pastas `Docs/`/`DOCS/`). Também rode, contra produção:

```powershell
suitecloud project:validate --server
```

Se alguém deployou em produção durante o freeze, o inventário está inválido — volte à Fase 2.

Depois do aceite: tag de baseline e remoção do worktree.

```bash
git tag prod-baseline-AAAAMMDD && git push origin prod-baseline-AAAAMMDD
git worktree remove ../<cliente>-prod-snapshot
```

---

## Fase 7 — Higiene do repositório para o CI

- **`deploy.xml` padrão — idêntico em todo cliente.** Mostre ao usuário o `deploy.xml` atual e
  **proponha** esta versão como diff (aplicar só após OK, na branch de alinhamento ou numa
  `chore/<idcard>` própria):

  ```xml
  <deploy>
      <files>
          <path>~/FileCabinet/*</path>
      </files>
  </deploy>
  ```

  Regras:
  - **Só `<files>` com `~/FileCabinet/*`.** Não liste pastas, projetos nem objetos — o `deploy.xml` não
    muda quando projetos novos são criados. O que controla o que sobe é o conteúdo de `src/FileCabinet/`.
  - **Remover `<objects>` inteiro** (objetos vão para prod manualmente — ver "Objetos fora do pipeline"),
    **`<configuration>`** (o CI não altera features da conta) e **`<translationimports>`**.
  - O `manifest.xml` pode manter as dependências de features/objetos: elas só são **verificadas** na conta,
    não deployadas.
- **Limpar `src/FileCabinet/`.** Como tudo ali sobe, **mova para fora de `src/`** tudo que não deve
  existir no File Cabinet de produção: `.claude/` e `agent-memory` (→ `.claude/agent-memory/` na raiz do
  repo, mesclando o `MEMORY.md`), rascunhos e cópias. **`Docs/`/`DOCS/` dos projetos ficam onde estão.**
  Faça isso na branch de alinhamento e confira no `project:validate --server` (lista de arquivos) que nada
  disso aparece. Para evitar reincidência, adicione ao `.gitignore` **da raiz** a linha
  `src/FileCabinet/**/.claude/`. **Não** crie `.gitignore` dentro de `src/FileCabinet/` (ele mesmo seria
  deployado) e **não** ignore `*.md`.
- **Exclusões não propagam.** O SDF não apaga em produção o que sai do repo. Combine que remoção de
  arquivo é feita manualmente em prod, registrada no PR que remove do repo.
- **Submódulos:** o `actions/checkout` do workflow fica **sem** `submodules` (padrão) — a pasta do
  submódulo chega vazia e nada dela é deployado, sem precisar de token extra. Não adicione
  `submodules: recursive`. Atualização de lib compartilhada em produção continua manual.
- **Build:** se há TypeScript compilado para `src/FileCabinet`, decida: build no CI (adicionar step) ou
  output versionado (e conferido no PR). Não deixe ambíguo.
- **`.gitattributes`** fixando fim de linha (ex.: `* text=auto eol=lf`) para acabar com falso diff.
- **`.gitignore`** com `*.pem`, `project.json`, `node_modules`, `build`.

---

## Fase 8 — Proteção da main e instalação do workflow

Leia o asset **[`assets/ci-cd-github-netsuite.md`](assets/ci-cd-github-netsuite.md)** antes de começar.
Divisão de trabalho:

| Quem | O quê | Passos do asset |
| --- | --- | --- |
| **Dev** (com orientação do agente, passo a passo) | Features no NetSuite, usuário/role, gerar certificado RSA, registrar M2M e copiar o Certificate ID, cadastrar os 4 secrets e a variável `NS_CERTIFICATE_PEM` no GitHub | 1 a 4 |
| **Agente** (com OK do usuário) | Branch protection, environment `production`, arquivos dos workflows (`deploy-prod.yml` + `cert-expiry.yml`) em branch + PR | 5 + itens abaixo |

Ao instruir o dev: mostre um passo por vez, cite os alertas do asset (certificado **RSA**, Certificate ID ≠
conteúdo do `.pem`, chave privada em **base64 numa linha**, passkey **só hex**) e peça confirmação antes
do próximo. **O agente nunca recebe, gera nem manipula a chave privada nem os valores dos secrets** — o dev
os cadastra direto no GitHub, de preferência com os comandos `gh secret set`/`gh variable set` do passo 4
do asset, que leem os arquivos (`base64 -w0 private-key.pem`) em vez de copiar e colar — colar o PEM sem
base64 quebra o deploy com `base64: error: invalid input`. Para conferir, use `gh secret list` (mostra só os nomes).

Antes de mergear o workflow:

1. **Branch protection na `main`**: exigir PR, ≥ 1 aprovação, bloquear push direto e force push, exigir
   branch atualizada. Incluir admins. Via `gh api -X PUT repos/<org>/<repo>/branches/main/protection`,
   com OK do usuário (exige admin no repo).
2. **Environment `production`** com **Required reviewers** (o workflow do asset já usa
   `environment: production`). Via `gh api -X PUT repos/<org>/<repo>/environments/production`.
3. **Recomendado:** workflow de PR (`validate-pr.yml`, `on: pull_request`) que só roda
   `project:validate --server` — falha de validação aparece no PR, não no deploy.
   **Plano Free (sem 1 e 2) — trava opcional, só se o usuário pedir.** O padrão atual (fase de testes) é
   deployar no merge do PR **sem** exigir aprovação: avise o usuário que, sem proteção nativa, qualquer
   push na `main` vai para produção. Se ele quiser a trava, adicione ao workflow um step, **antes** de
   escrever a chave e autenticar, que só deixa o deploy seguir se o commit da `main` veio de PR mergeado
   **e aprovado** (push direto ou PR sem aprovação → job falha sem deployar). Precisa de
   `permissions: { contents: read, pull-requests: read }` no job:

   ```yaml
   - name: Guard - commit precisa vir de PR aprovado
     shell: bash
     env:
       GH_TOKEN: ${{ github.token }}
     run: |
       pr=$(gh api "repos/${{ github.repository }}/commits/${{ github.sha }}/pulls" \
         --jq '[.[] | select(.merged_at != null and .base.ref == "main")][0].number // empty')
       [ -n "$pr" ] || { echo "::error::Commit não veio de PR mergeado na main. Deploy bloqueado."; exit 1; }
       ok=$(gh api "repos/${{ github.repository }}/pulls/$pr/reviews" --jq '[.[] | select(.state=="APPROVED")] | length')
       [ "$ok" -ge 1 ] || { echo "::error::PR #$pr mergeado sem aprovação. Deploy bloqueado."; exit 1; }
       echo "PR #$pr com $ok aprovação(ões)."
   ```

   Com a trava, avise: o GitHub não deixa o autor aprovar o próprio PR — todo PR (inclusive o do
   workflow) precisa da aprovação de outra pessoa. Recomende também enxugar quem tem escrita no repo.
4. **`deploy-prod.yml`: o workflow instalado é SEMPRE o do asset
   [`assets/deploy-prod.yml`](assets/deploy-prod.yml)** (o mesmo em produção na Drivetech e no GrupoFF).
   Copie-o **sem alterações** para `.github/workflows/deploy-prod.yml` do cliente, numa branch
   `chore/<idcard>` + PR — não reescreva a partir do passo 5 do doc. Únicos ajustes permitidos, e só se o
   cliente exigir: `working-directory` (projeto SDF em subpasta) e step de build (Fase 7). Checkout **sem**
   submódulos (já é o padrão do asset). Os secrets (`gh secret list`) precisam existir antes do merge.
   Se o workflow padrão precisar mudar, atualize o asset (e avise que os clientes já instalados não
   recebem a mudança sozinhos).
5. **Lembrete da expiração do certificado** (o doc gera com `-days 365`, renovação anual; vencido, o deploy para de
   autenticar): copie **sem alterações** o asset [`assets/cert-expiry.yml`](assets/cert-expiry.yml) para
   `.github/workflows/cert-expiry.yml`, no mesmo PR do `deploy-prod.yml`. Ele exige a **variável**
   `NS_CERTIFICATE_PEM` (base64 do `certificate.pem`, público), conferível com `gh variable list`. Após o
   merge, dispare-o uma vez (`gh workflow run cert-expiry.yml`) e confirme no log a data de expiração. A
   renovação segue a seção "6. Renovar o certificado" do asset de configuração.
6. O PR que adiciona o workflow é o **primeiro deploy**. Como a `main` == produção, ele deve ser
   funcionalmente neutro — é o smoke test do pipeline. Acompanhe o run e confirme sucesso.
   **Entre a Fase 6 e o primeiro deploy, nada além do workflow entra na `main`.** Se algum PR de dev for
   mergeado nesse intervalo, o primeiro deploy deixa de ser neutro: liste o diff
   (`git diff prod-baseline-AAAAMMDD main -- src/FileCabinet`), avalie o risco com o usuário e registre no
   PR do workflow o que vai junto.

---

## Fase 9 — Acordos e handoff

Registre e comunique ao time e ao cliente:

- **Fluxo normal:** card → `tipo/idcard` → PR → aprovação → merge → deploy automático.
- **Sandbox:** desenvolvimento e teste continuam via `file:upload` em sandbox (skill `deploy-manual`). Produção,
  só pelo pipeline.
- **Hotfix emergencial:** permitido direto em produção, mas no **mesmo dia** abre-se `fix/<idcard>` com
  exatamente o mesmo conteúdo e PR para a `main`. Hotfix sem backport é **apagado pelo próximo deploy**.
- **Ninguém mais edita o escopo em produção** — inclusive time interno do cliente e outros fornecedores.
  Se possível, restringir permissão de File Cabinet nas pastas do escopo.
- **Objetos (scripts, deployments, records, campos, listas) não passam pelo pipeline.** Vão para produção
  manualmente (skill `deploy-manual` ou UI), **antes** do merge do código que depende deles, e o PR registra o
  que foi feito. Mudanças de objeto pela UI não são sobrescritas pelo CI; manter `src/Objects/` atualizado
  é recomendado (catálogo), mas não é o que define produção.

Entregue ao final um resumo com: escopo (pastas da Dome espelhadas em `src/FileCabinet/`), baseline (tag), branches criadas, decisões
tomadas por arquivo, pendências (exclusões manuais em prod, scripts com arquivo fora do escopo, donos de
branches antigas a avisar, data de expiração do certificado) e o lembrete de que objetos seguem fora do
pipeline.

---

## O que esta skill nunca faz

- Não deploya em produção (nem `file:upload`, nem `project:deploy`) — leitura apenas.
- Não descarta código sem decisão do usuário; tudo fica na tag de backup.
- Não reescreve histórico da `main` nem faz force push.
- Não mergeia o workflow antes da re-verificação com zero diferença e da proteção da `main`.
- Não coloca objetos, configuração de conta, traduções nem listas de pastas no `deploy.xml` do pipeline — só `<files>` com `~/FileCabinet/*`.
- Não cria branch sem card do ClickUp.
- Não edita `TECH-SPEC.md` nem `MANIFEST.md`.
