# CI/CD: Deploy automático GitHub → NetSuite (Produção)

Oct 15, 2026 · @Roque

Todo PR **aprovado e mergeado** na branch `main` é publicado automaticamente na conta de produção do NetSuite. Push direto na `main` não dispara deploy. O pipeline usa GitHub Actions + SuiteCloud CLI (framework SDF), autenticando por certificado via OAuth 2.0 Machine-to-Machine (M2M) — sem login no navegador.

## 1. Pré-requisitos no NetSuite

Estes passos são feitos uma vez por conta, por um Administrador. Em *Setup → Company → Enable Features → aba SuiteCloud*, habilite:

- **SuiteCloud Development Framework (SDF)**
- **OAuth 2.0**
- **Client Credentials (Machine to Machine) Grant**

Você também precisa de um usuário com **acesso de login** à conta e um **role** com permissão de deploy via SDF (Administrator funciona; o ideal é um role dedicado). Esse par usuário+role será vinculado ao certificado no passo 3.

## 2. Gerar o certificado

Na sua máquina, gere um par de chaves **RSA** (chaves EC não funcionam):

```bash
openssl req -x509 -newkey rsa:4096 -sha256 -keyout private-key.pem -out certificate.pem -nodes -days 365
```

Responda as perguntas (ou aperte Enter em todas — não afeta nada). Isso gera dois arquivos:

- `certificate.pem` — chave **pública**. Vai para o **NetSuite** (passo 3).
- `private-key.pem` — chave **privada**. Vira **secret no GitHub** (passo 4). Trate como senha; nunca commite no repositório (adicione `*.pem` ao `.gitignore`).

O `-days 365` significa que o certificado expira em 1 ano. Use o comando exatamente como está (é a configuração testada em produção; não acrescente `-subj` nem aumente `-days`). Para conferir a data: `openssl x509 -enddate -noout -in certificate.pem`. O workflow `cert-expiry.yml` (passo 5) avisa 30 dias antes; a troca está no passo 6.

**Windows:** o `openssl` não vem no PowerShell. Use o **Git Bash** (botão direito na pasta → "Git Bash Here") e rode o mesmo comando. Ao colar no Git Bash, use **botão direito do mouse** (ou `Shift+Insert`) em vez de `Ctrl+V`, senão caracteres de "bracketed paste" quebram o comando.

## 3. Registrar o certificado no NetSuite

Vá em *Setup → Integration → OAuth 2.0 Client Credentials (M2M) Setup → New* e preencha:

- **Entity** — o usuário com acesso de login (passo 1).
- **Role** — o role com permissão de deploy via SDF.
- **Application** — selecione **SuiteCloud Development Integration**.
- **Certificate** — faça upload do arquivo `certificate.pem` (a chave pública).

Salve. O NetSuite gera uma linha com o **Certificate ID** — copie esse valor; você vai usá-lo no secret `NS_CERTIFICATE_ID`.

**Atenção:** o *Certificate ID* é um código curto de uma linha (ex.: `iozrrinfw18oa4quy23gmlzcgkfo25ixx`), **não** é o conteúdo do arquivo `.pem`. Confundir os dois é o erro mais comum.

Se "SuiteCloud Development Integration" não aparecer no campo Application, a integração ainda não existe na conta. Para criá-la, rode uma vez na sua máquina, dentro do projeto SDF: `suitecloud account:setup` (abre o navegador, você loga, e o NetSuite a instala sozinho).

## 4. Secrets no GitHub

Em *Settings → Secrets and variables → Actions → New repository secret*, crie os quatro:

| Secret | Valor | Onde obter |
| --- | --- | --- |
| `NS_ACCOUNT_ID` | Número da conta (ex.: `9710211`; sandbox leva sufixo, ex.: `9671630_SB1`) | Setup → Company → Company Information |
| `NS_CERTIFICATE_ID` | Código curto de uma linha | Gerado no passo 3 |
| `NS_PRIVATE_KEY` | Conteúdo da chave privada em **base64** (uma linha só) | `base64 -w0 private-key.pem` no Git Bash |
| `SUITECLOUD_CI_PASSKEY` | String aleatória **só alfanumérica**, 32–100 caracteres | `openssl rand -hex 32` no Git Bash |

Em *Settings → Secrets and variables → Actions → aba Variables → New repository variable*, crie também:

| Variável | Valor | Onde obter |
| --- | --- | --- |
| `NS_CERTIFICATE_PEM` | Certificado **público** em **base64** (uma linha só) | `base64 -w0 certificate.pem` no Git Bash |

É variável (não secret) porque o certificado público não é segredo. Ela só serve ao lembrete de expiração (`cert-expiry.yml`); o deploy não a usa. **Atenção:** é o `certificate.pem`, nunca o `private-key.pem`.

**Recomendado: gravar pela CLI, direto dos arquivos.** Copiar e colar o base64 na tela do GitHub é a principal fonte de erro (colar o PEM em vez do base64, ou o base64 com quebra de linha). Com o [GitHub CLI](https://cli.github.com/) autenticado (`gh auth login`), rode no Git Bash, **dentro da pasta dos `.pem`** (troque `<org>/<repo>`, ex.: `Project-Dome/GrupoFF`, e cole com botão direito ou `Shift+Insert`):

```bash
gh secret set NS_PRIVATE_KEY -R <org>/<repo> --body "$(base64 -w0 private-key.pem)"
gh variable set NS_CERTIFICATE_PEM -R <org>/<repo> --body "$(base64 -w0 certificate.pem)"
gh secret set NS_CERTIFICATE_ID -R <org>/<repo> --body "<certificate-id-do-passo-3>"
gh secret set NS_ACCOUNT_ID -R <org>/<repo> --body "<numero-da-conta>"
gh secret set SUITECLOUD_CI_PASSKEY -R <org>/<repo> --body "$(openssl rand -hex 32)"
```

Para conferir: `gh secret list -R <org>/<repo>` (só nomes e datas) e `gh variable get NS_CERTIFICATE_PEM -R <org>/<repo> | base64 -d | openssl x509 -enddate -noout` (deve mostrar a data de expiração do certificado).

Dois detalhes que evitam dor de cabeça: a chave privada vai em **base64** (uma linha) para não quebrar o shell com as múltiplas linhas do PEM; e o passkey precisa ser **apenas letras e números** — `base64` gera símbolos (`+`, `/`, `=`) que a CLI rejeita, por isso use `-hex`.

## 5. O workflow

Crie o arquivo `.github/workflows/deploy-prod.yml` na raiz do repositório. Ao chegar na `main`, o GitHub Actions o detecta e roda a cada PR mergeado na `main`.

```yaml
name: Deploy to NetSuite Production

# Deploy SOMENTE no merge de PR aprovado na main.
# Push direto na main não dispara este workflow (não há gatilho de push nem workflow_dispatch).
on:
  pull_request:
    types: [closed]
    branches: [main]

# Um deploy por vez; merges seguidos entram na fila em vez de rodar em paralelo.
concurrency:
  group: deploy-prod
  cancel-in-progress: false

jobs:
  deploy:
    # PR fechado sem merge não deploya.
    if: github.event.pull_request.merged == true
    runs-on: ubuntu-latest
    environment: production
    permissions:
      contents: read
      pull-requests: read
    env:
      SUITECLOUD_CI: "1"
      SUITECLOUD_CI_PASSKEY: ${{ secrets.SUITECLOUD_CI_PASSKEY }}
    steps:
      # Antes de qualquer secret: só segue se o último review de pelo menos uma pessoa
      # for APPROVED no commit final do PR (aprovação dada antes de um push novo não vale).
      - name: Guard - PR precisa estar aprovado
        shell: bash
        env:
          GH_TOKEN: ${{ github.token }}
          REPO: ${{ github.repository }}
          PR: ${{ github.event.pull_request.number }}
          HEAD_SHA: ${{ github.event.pull_request.head.sha }}
        run: |
          approvers=$(gh api "repos/$REPO/pulls/$PR/reviews?per_page=100" --jq "
            [ .[] | select(.state != \"COMMENTED\" and .state != \"PENDING\") ]
            | group_by(.user.login) | map(last)
            | map(select(.state == \"APPROVED\" and .commit_id == \"$HEAD_SHA\") | .user.login)
            | join(\", \")")
          if [ -z "$approvers" ]; then
            echo "::error::PR #$PR mergeado sem aprovação no commit final ($HEAD_SHA). Deploy bloqueado."
            exit 1
          fi
          echo "PR #$PR aprovado por: $approvers"

      - name: Checkout (commit do merge)
        uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.merge_commit_sha }}

      - name: Setup Java (JDK 17)        # a SuiteCloud CLI exige JDK 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install SuiteCloud CLI
        run: npm install -g @oracle/suitecloud-cli
        env:
          SUITECLOUD_CLI_ACCEPT_LICENSE: "true"

      - name: Write private key
        shell: bash
        run: echo "${{ secrets.NS_PRIVATE_KEY }}" | base64 -d > private-key.pem

      - name: Authenticate (M2M)
        shell: bash
        run: |
          suitecloud account:setup:ci \
            --account "${{ secrets.NS_ACCOUNT_ID }}" \
            --authid prod \
            --certificateid "${{ secrets.NS_CERTIFICATE_ID }}" \
            --privatekeypath private-key.pem

      - name: Validate project
        run: suitecloud project:validate --server

      - name: Deploy project
        run: suitecloud project:deploy

      - name: Cleanup
        if: always()
        run: rm -f private-key.pem
```

Se o projeto SDF estiver numa subpasta (ex.: `netsuite/`), adicione `working-directory: netsuite` aos steps de autenticação, validação e deploy. O repositório precisa ser um projeto SDF válido (`src/` com `manifest.xml` e `deploy.xml`).

**Só PR aprovado vai para produção.** O workflow roda apenas no fechamento de PR com merge na `main` (`pull_request: closed`); push direto na `main` não dispara nada. O primeiro step confere que o último review de pelo menos uma pessoa é **Approve** no **commit final** do PR — aprovação dada antes de um push novo não vale. Sem isso, o job falha antes de tocar nos secrets e nada é deployado. O GitHub não deixa o autor aprovar o próprio PR: todo PR precisa de outra pessoa.

Limitações (plano Free, sem branch protection): o GitHub **não impede** o merge sem aprovação nem o push direto — só o deploy é barrado. Nos dois casos a `main` fica diferente da produção e o próximo PR aprovado leva junto o que entrou por fora; reverta o commit na hora. E quem tem escrita pode alterar o próprio workflow num PR. A proteção definitiva é a branch protection (plano Team).

### Lembrete de expiração do certificado

Crie também `.github/workflows/cert-expiry.yml` com o conteúdo do asset `cert-expiry.yml` (sem alterações). Toda segunda-feira ele lê a validade do certificado da variável `NS_CERTIFICATE_PEM` e, faltando menos de 30 dias, abre uma issue com o label `cert-m2m` (uma só, sem duplicar) e falha o run. Depois do merge, rode uma vez em *Actions → Check M2M certificate expiry → Run workflow* e confira no log a data de expiração.

Limitação: ele confere o certificado guardado na variável, não o registrado no NetSuite. Se a variável não for atualizada na renovação, o aviso dispara à toa (erra para o lado seguro).

## 6. Renovar o certificado

O NetSuite aceita mais de um mapeamento M2M ativo ao mesmo tempo, então a troca é feita sem o deploy parar. Faça quando a issue `cert-m2m` abrir (ou antes):

1. **Gerar o par novo** — mesmo comando do passo 2, em uma pasta nova (não sobrescreva o par em uso). Gere **uma vez só**: se o `openssl req` rodar de novo depois do registro no NetSuite, os arquivos são sobrescritos e a chave deixa de bater com o certificado registrado (erro `The private key does not match the certificate ID`).
2. **Registrar o mapeamento novo** — passo 3, com o mesmo Entity/Role/Application e o `certificate.pem` novo. Copie o novo **Certificate ID**. Não mexa no mapeamento antigo ainda.
3. **Atualizar o GitHub** — **só depois** do item 2: se os secrets mudarem antes, o deploy perde a autenticação (o mapeamento antigo não reconhece a chave nova). No Git Bash, dentro da pasta do par novo:

   ```bash
   gh secret set NS_PRIVATE_KEY -R <org>/<repo> --body "$(base64 -w0 private-key.pem)"
   gh secret set NS_CERTIFICATE_ID -R <org>/<repo> --body "<novo-certificate-id>"
   gh variable set NS_CERTIFICATE_PEM -R <org>/<repo> --body "$(base64 -w0 certificate.pem)"
   ```

   `NS_ACCOUNT_ID` e `SUITECLOUD_CI_PASSKEY` não mudam. Não cole o PEM na tela do GitHub: o secret precisa do arquivo em base64 numa linha, que é o que o comando grava.
4. **Testar** — *Actions → Deploy to NetSuite Production → Re-run* do último run (ou `gh run rerun <id> -R <org>/<repo>`) e *Actions → Check M2M certificate expiry → Run workflow*, que deve mostrar a nova data. Antes do re-run, confira que o último run é do último PR mergeado na `main` (`gh run list --workflow deploy-prod.yml -L 1` × `gh pr list --state merged --base main -L 1`): o re-run republica o commit do merge daquele PR, e se ele for mais antigo que a `main` volta a produção para trás. Se o deploy falhar, o mapeamento antigo continua ativo: corrija o secret e repita, sem revogar nada.
5. **Revogar o antigo** — em *Setup → Integration → OAuth 2.0 Client Credentials (M2M) Setup*, revogue o mapeamento do certificado antigo.
6. **Fechar a issue** `cert-m2m` e apagar da máquina os arquivos `.pem` (os valores já estão no GitHub e no NetSuite).

## 7. Erros comuns e soluções

| Erro na execução | Causa | Solução |
| --- | --- | --- |
| `Set SUITECLOUD_CLI_ACCEPT_LICENSE=true to accept the FUTC license` | Licença da Oracle não aceita no modo não-interativo | `env: SUITECLOUD_CLI_ACCEPT_LICENSE: "true"` no step de instalação |
| `Machine-to-machine authentication is not allowed for the current execution context` | Faltam as variáveis de modo CI | Definir `SUITECLOUD_CI: "1"` e `SUITECLOUD_CI_PASSKEY` no `env` do job |
| `Value is expected here instead of "-----BEGIN"` | Conteúdo do `.pem` colado no secret errado (geralmente `NS_CERTIFICATE_ID`) | Usar o **Certificate ID** curto, não o arquivo; chave privada vai em base64 |
| `The credentials passkey ... must be between 32 and 100 alphanumeric characters` | Passkey com símbolos ou fora da faixa | Gerar com `openssl rand -hex 32` (só letras e números) |
| `base64: error: invalid input` no step *Write private key* | `NS_PRIVATE_KEY` não está em base64: PEM colado direto (com `-----BEGIN PRIVATE KEY-----`) ou base64 colado com quebra de linha | Regravar a partir do arquivo: `gh secret set NS_PRIVATE_KEY -R <org>/<repo> --body "$(base64 -w0 private-key.pem)"` (passo 4) |
| `There was an error with the private key` | Chave EC em vez de RSA, ou base64 corrompido | Regerar com `rsa:4096`; conferir o `base64 -w0` |
| Erro no `project:validate`/`project:deploy` | Projeto não é SDF válido, ou role sem permissão | Conferir `src/`, `manifest.xml`, `deploy.xml` e as permissões do role |
