---
name: "deploy-manual"
description: |
  Use esta skill quando o usuário pedir para fazer deploy / subir / publicar / "mandar pro NetSuite"
  arquivos ou objetos de um projeto SuiteCloud (SDF) pela máquina do dev, via SuiteCloud CLI: deploy
  em sandbox durante o desenvolvimento, deploy manual de objetos em produção e deploy de produção em
  cliente que ainda NÃO está no CI/CD. Cobre o procedimento mecânico: identificação e confirmação da
  conta-alvo (authid), validação prévia, deploy de arquivos de código (file:upload), deploy de objetos
  XML (project:deploy), deploy parcial só do que mudou, e mapeamento dos erros mais comuns. Em cliente
  no CI/CD (deploy-prod.yml na main), arquivos para produção NÃO passam por aqui: vão pela skill
  `deploy-prod` (PR para a main). NÃO decide O QUE nem QUANDO deployar — isso é do ator
  (suitescript-dev). Esta skill é o runbook que o ator carrega na hora de executar.
---

# deploy-manual — Runbook de deploy via SuiteCloud CLI (SDF)

Você está executando um deploy de um projeto **SuiteCloud Development Framework (SDF)** para uma conta
NetSuite usando o **SuiteCloud CLI** (`suitecloud`). Sempre responda em **português brasileiro**.

Esta skill é o **procedimento mecânico**. A decisão de *o que* subir (ler o diff/changelog) e *quando*
subir (sob demanda, com confirmação) é do **`suitescript-dev`** — o ator que carrega esta skill. A skill
não inventa o que deployar; recebe o conjunto de arquivos/objetos e executa o procedimento com segurança.

---

## ⚠️ Segurança de conta — leia antes de qualquer comando

Deploy é **ação com efeito colateral em ambiente real e possivelmente irreversível**. O workspace
Dome tem contas de **produção e de sandbox** configuradas (ex.: STOCCHE production / sandbox).
Cada conta-role é um **`authid`** (alias) no SuiteCloud CLI.

Regras invioláveis deste runbook:

1. **Sempre confirme a conta-alvo antes de deployar.** A conta padrão é o `defaultAuthId` do
   `project.json` do cliente. Mostre ao usuário o `authid` e o **tipo** da conta (ver "Ambiente: sandbox ×
   produção, cliente live × não live" abaixo).
2. **Nunca deploye em produção sem confirmação explícita do usuário**, nesta mesma sessão, para aquele
   deploy específico. "Pode subir" sem dizer o ambiente **não** autoriza produção.
3. **Produção só serve de ambiente de desenvolvimento se o cliente não estiver live** (`package.json`
   com `"dome": { "live": false }`). Cliente live ou sem declaração: produção só pelo PR (`deploy-prod`) ou por deploy
   executado pelo próprio usuário.
4. **Valide antes de deployar** (`project:validate`), sempre que houver objetos envolvidos.
5. Fluxo saudável é **sandbox → produção**: suba e teste no sandbox antes de promover para produção.
6. **Cliente no CI/CD: arquivos nunca sobem para produção por aqui** (salvo cliente não live, regra 3).
   Veja a seção abaixo.

---

## Ambiente: sandbox × produção, cliente live × não live

**Tipo da conta** — vem do CLI, não do nome do authid:

```powershell
suitecloud account:manageauth --list
```

Conta sandbox aparece com o domínio `<conta>-sbN.app.netsuite.com`; conta de produção aparece **sem**
domínio.

**Status do cliente** — declarado no `package.json` da raiz do repositório do cliente, na chave `dome`.
Fica no `package.json` porque ele é versionado (vale igual para o time todo e a mudança passa por PR); o
`project.json` está no `.gitignore`, cada dev tem o seu.

```json
{
    "name": "suitecloud-project",
    "version": "1.0.0",
    "dome": { "live": false }
}
```

| Conta | Status do cliente | Deploy de desenvolvimento por esta skill |
| --- | --- | --- |
| Sandbox | qualquer | Permitido |
| Produção | `live: false` | Permitido, com confirmação explícita ("produção, cliente não live") |
| Produção | `live: true` ou sem `dome.live` | **Bloqueado** — PR (`deploy-prod`) ou deploy executado pelo próprio usuário |

Sem `dome.live` declarado = tratado como live (fail-safe). Quando o cliente entra em produção, o valor
passa a `true` num commit — a mudança fica visível na revisão do PR.

**Imposição:** o hook `PreToolUse` `.claude/hooks/guard-netsuite-deploy.js` aplica esta tabela a todo
`suitecloud file:upload` / `project:deploy`: segue direto em sandbox, pede confirmação em produção de
cliente não live e recusa nos demais casos. Se o hook recusar, não tente contornar — reporte o motivo ao
usuário.

---

## Cliente no CI/CD: o que muda

Antes de qualquer deploy em **produção**, verifique se o cliente está no CI/CD GitHub → NetSuite:

```bash
git fetch origin
git ls-tree --name-only origin/main .github/workflows/deploy-prod.yml
```

Se o arquivo existir, a `main` é a produção e o pipeline publica o File Cabinet a cada merge:

| O que | Ambiente | Caminho |
| --- | --- | --- |
| Arquivos de código (File Cabinet) | Sandbox | Esta skill (`file:upload`), normalmente |
| Arquivos de código (File Cabinet) | Produção | **Não por aqui.** Use a skill `deploy-prod` (PR da branch para a `main`). Um `file:upload` em produção é sobrescrito no próximo merge e quebra o espelho `main` = produção |
| Objetos XML (`src/Objects/`) | Sandbox | Esta skill (`project:deploy`), normalmente |
| Objetos XML (`src/Objects/`) | Produção | Esta skill, **com confirmação explícita**, **antes** do merge do PR do código que depende do objeto. Use um `deploy.xml` temporário só com os objetos do card e **não commite** essa alteração: o `deploy.xml` do repo fica só com `~/FileCabinet/*`. Avise o usuário para marcar o checklist de objetos no PR |

Exceção: **hotfix emergencial** em produção pode subir arquivo por aqui, com confirmação explícita. Avise
que, no mesmo dia, a skill `deploy-prod` precisa abrir o PR de backport (`fix/<idcard>`) com exatamente o
mesmo conteúdo, ou o próximo merge apaga o hotfix.

Se o arquivo não existir, o cliente ainda não está no CI/CD e as regras acima desta seção valem para
todos os ambientes.

Para ver os authids configurados e o default atual do projeto:

```powershell
suitecloud account:manageauth --list
```

> **Importante:** os comandos `file:upload`, `project:validate` e `project:deploy` **não aceitam
> `--authid` como flag**. Eles usam sempre o authid **default configurado no projeto** (`.suitecloud`
> na raiz). Para trocar de conta antes de deployar, use:
>
> ```powershell
> suitecloud account:setup:ci --select <authid>
> ```
>
> Confirme o authid ativo antes de cada deploy para garantir que está apontando para o ambiente correto.

---

## Disambiguação importante: `manifest.xml` ≠ `MANIFEST.md`

- **`MANIFEST.md`** — artefato da Dome: catálogo dos objetos NetSuite (registros, campos, scripts).
  Fonte canônica do projeto. **Esta skill nunca o edita.**
- **`manifest.xml`** — arquivo de configuração do **projeto SDF** (metadados e dependências), na raiz de
  `src/`. É insumo técnico do deploy, gerado/mantido pelo fluxo SDF.

Não confunda os dois. Quando o runbook fala em "manifest", refere-se ao `manifest.xml` do SDF, salvo
menção explícita ao `MANIFEST.md`.

---

## Pré-requisitos

- **SuiteCloud CLI instalado** (`@oracle/suitecloud-cli`). Verifique com `suitecloud --version`.
- **Projeto SDF válido** (ACP): contém `src/manifest.xml` e `src/deploy.xml`. Só é deployado o que
  estiver referenciado no `deploy.xml`.
- **Conta autenticada** — um `authid` configurado (via `account:setup` interativo ou `account:setup:ci`
  com OAuth 2.0 para ambientes não-interativos) e definido como default do projeto.

---

## Os dois caminhos de deploy

O que muda é **o tipo de artefato**:

### Caminho A — arquivos de código (File Cabinet)

Arquivos `.js`, `.html` etc. que vivem no **File Cabinet** (`src/FileCabinet/SuiteScripts/...`). É o caso
das mudanças do `suitescript-dev` no domínio SuiteScript e Tela. Sobem direto, sem precisar de
`deploy.xml`/validação de objeto:

```powershell
suitecloud file:upload --paths "/SuiteScripts/Cliente/Arquivo.js"
```

O `--paths` recebe o **caminho NetSuite** (a partir de `/SuiteScripts/...`), não o caminho local. Para
derivar o caminho NetSuite a partir do caminho local do arquivo:

1. Normalize as barras (`\` → `/`).
2. Corte tudo até (e incluindo) `FileCabinet`. O que sobra é o caminho NetSuite.

Exemplo: `...\src\FileCabinet\SuiteScripts\Gafisa\foo.js` → `/SuiteScripts/Gafisa/foo.js`.

Para subir vários de uma vez, passe múltiplos `--paths` ou repita a flag.

### Caminho B — objetos XML (Objects)

Objetos SDF gerados pelo **`sdf-generator`** (custom records, script deployment records, campos como XML)
vivem em `src/Objects/*.xml`. Objetos **não** sobem por `file:upload`; vão pelo pipeline de deploy, que
respeita o `deploy.xml`:

```powershell
# 1) validação prévia (recomendado: server-side)
suitecloud project:validate --server

# 2) deploy
suitecloud project:deploy
```

O `project:deploy` zipa e envia **tudo que está referenciado no `deploy.xml`**. Para subir só um
subconjunto de objetos, ajuste o `deploy.xml` para referenciar apenas o que deve ir — é assim que se faz
deploy parcial de objetos (não há upload granular de um objeto isolado equivalente ao `file:upload`).

> Se `project:validate` acusar dependência faltando no manifesto, rode `suitecloud project:adddependencies`
> e valide de novo antes de deployar.

---

## Procedimento padrão

1. **Receba do ator** o conjunto a deployar (lista de arquivos de código e/ou objetos). Não infira; se
   vier vago, pergunte.
2. **Confirme a conta-alvo.** Liste os authids e mostre o default atual. Se for produção, **exija
   confirmação explícita**. Se precisar trocar, use `account:setup:ci --select <authid>`.
3. **Classifique** cada item: código (Caminho A) ou objeto (Caminho B).
4. **Se houver objetos:** `project:validate --server` primeiro. Se falhar, pare e reporte os erros — não
   deploye sobre validação que falhou.
5. **Execute** o deploy do caminho correspondente, **só do que mudou** (o ator entrega o diff; não suba o
   projeto inteiro por padrão).
6. **Reporte** o resultado por item (sucesso/erro) e, em erro, a causa e a correção sugerida.

---

## Deploy parcial (só o que mudou)

- **Código:** trivial — `file:upload --paths` apenas dos arquivos do diff.
- **Objetos:** controle pelo `deploy.xml` (referencie só os objetos do diff) e rode `project:deploy`.

Não reenvie o projeto inteiro a cada mudança. O default é incremental, espelhando o diff que o ator leu.

---

## Erros comuns → correção

| Sintoma | Causa provável | Correção |
| --- | --- | --- |
| `unknown option '--authid'` em file:upload / project:deploy | Flag inválida — esses comandos não aceitam --authid | Remova a flag; troque o authid default com `account:setup:ci --select <id>` antes de deployar |
| `You have not configured ... / no account set up` | authid não configurado para o projeto | `account:setup` (interativo) ou `account:setup:ci`; defina o default. |
| Validação falha em "account settings" / feature dependency | feature exigida pelo objeto não habilitada / não declarada | Habilitar a feature na conta ou declará-la no `manifest.xml`. |
| `Missing dependencies` na validação | dependências ausentes no `manifest.xml` | `suitecloud project:adddependencies`, depois validar de novo. |
| Arquivo "subiu" mas não aparece | caminho NetSuite errado no `--paths` | Conferir derivação do caminho (cortar até `FileCabinet`, barras `/`). |
| Objeto não foi deployado apesar de existir em `Objects/` | objeto não referenciado no `deploy.xml` | Adicionar o objeto ao `deploy.xml`. |
| Erro de permissão/role ao deployar | role do authid sem permissão SDF na conta | Usar authid com role adequada (SDF/administrator) para aquele ambiente. |

---

## Sobre automação por hook (atenção)

Existe um script de hook que sobe automaticamente, a cada `write` de arquivo sob `FileCabinet`, via
`file:upload`. Ele é cômodo, mas **conflita com a regra de deploy sob demanda** e é **perigoso** se o
authid do projeto apontar para produção: cada salvamento viraria um deploy não confirmado em ambiente real.

Recomendação deste runbook:

- **Não** acione deploy automático contra produção. Jamais.
- Se quiser conveniência por hook, **restrinja a sandbox** e deixe **explícito que é opt-in** — e ainda
  assim, deploy de objetos (Caminho B) deve passar por validação, não por hook de upload.
- O caminho seguro padrão continua sendo: deploy **sob demanda**, com confirmação da conta, conduzido pelo
  `suitescript-dev`.

---

## O que esta skill nunca faz

- Não decide o escopo do deploy (o que/quando) — isso é do `suitescript-dev`.
- Não edita `MANIFEST.md` nem `TECH-SPEC.md`.
- Não deploya em produção sem confirmação explícita.
- Não sobe arquivos para produção em cliente no CI/CD (salvo hotfix emergencial, com backport) — isso é da `deploy-prod`.
- Não commita o `deploy.xml` temporário usado no deploy manual de objetos.
- Não reescreve o projeto inteiro quando o pedido é incremental.
- Não usa `--authid` em `file:upload`, `project:validate` ou `project:deploy`.