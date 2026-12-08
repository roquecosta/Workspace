---
name: client-doc-generator
description: >
  Gera documentos voltados ao CLIENTE no papel timbrado da Dome
  (assets/DomeTimbrado.docx), em PDF (padrão) ou .docx: documentação de regras
  de negócio projetada do TECH-SPEC e MANUAIS DO USUÁRIO (passo a passo com
  prints de tela), sempre em linguagem legível por quem não é técnico.
  Use SEMPRE que o usuário pedir para "gerar o documento do cliente",
  "documentação de regras de negócio", "documento timbrado", "doc pro cliente",
  "materializar o tech-spec pro cliente", "gerar o entregável do cliente",
  "manual do usuário", "manual", "guia de uso", "passo a passo", "tutorial",
  "PDF pro cliente" ou similar — inclusive quando o pedido for "um PDF" de algo
  que o cliente vai ler, e mesmo que não diga "docx", "Word" nem "timbrado".
  Qualquer documento da Dome para o cliente usa o timbrado. Projeção
  READ-ONLY: nunca edita o TECH-SPEC nem o MANIFEST. NÃO use para gerar objetos
  SDF/XML (isso é o sdf-generator) nem para escrever/editar o próprio TECH-SPEC
  (isso é o solution-architect).
---

# Gerador de documentos para o cliente (regras de negócio e manuais)

Projeta um artefato canônico (o **TECH-SPEC**) num **entregável para o cliente**:
um `.docx` no papel timbrado da Dome, escrito em linguagem de negócio. O cliente
lê este documento para entender **o que** o projeto faz e **quais regras** o
governam — nunca **como** foi implementado.

## Posicionamento no pipeline

Esta é uma **rota sob demanda**, irmã do `sdf-generator`: só dispara por pedido
explícito, fica fora do menu inicial e é **read-only** sobre os artefatos
canônicos.

A diferença crucial em relação ao `sdf-generator`: aquele é uma projeção
**mecânica** (não interpreta comportamento). Este é uma projeção
**interpretativa** — o trabalho inteiro é *reescrever* regra técnica em linguagem
de negócio, traduzir jargão e dar tom de cliente. A única propriedade que os dois
compartilham é: **nunca editam TECH-SPEC nem MANIFEST**.

Direção da dependência: `client-doc-generator → TECH-SPEC`.

## Tipos de documento

| Tipo | Para quê | Fonte principal |
|---|---|---|
| **Regras de negócio** | O cliente entender **o que** o projeto faz e **quais regras** o governam | TECH-SPEC (Modo A) ou requisitos crus (Modo B) |
| **Manual do usuário** | O usuário final **operar as telas**, passo a passo | Prints de tela enviados pelo usuário + TECH-SPEC + textos da própria tela |

Os dois compartilham o filtro cliente (abaixo), o timbrado e a renderização.

## Formato de saída

- **PDF — padrão.** É o formato quase sempre pedido (manual e doc). Use o caminho
  "Renderização em PDF" abaixo. Não pergunte o formato se o usuário disse "PDF" ou
  não disse nada.
- **.docx** — só quando o usuário pedir Word/.docx ou um arquivo editável. Use o
  caminho "Renderização em .docx — preservando o timbrado".

## Fontes de entrada

### Modo A — a partir do TECH-SPEC (preferido)

Fonte canônica existe. Leia o `TECH-SPEC.md`, entenda os fluxos (organizados por
entrypoint) e as regras, e projete tudo em linguagem de negócio. **Não** leia o
MANIFEST: ele cataloga objetos de implantação (internal IDs, script IDs, campos),
e nada disso entra num documento de cliente.

### Modo B — a partir de requisitos crus (fallback)

O usuário traz requisitos ainda sem TECH-SPEC e quer o documento direto. É
possível gerar, mas avise, uma vez e sem bloquear:

> "Este documento não tem TECH-SPEC como fonte canônica por trás. Se o projeto
> evoluir, ele pode divergir. Recomendo capturar estes requisitos num TECH-SPEC
> (via `solution-architect`) para que futuras regenerações permaneçam
> consistentes."

Depois gere normalmente. Não force o desvio — o usuário decide.

## Pré-condição

No Modo A, a mesma trava da implementação: o **TECH-SPEC precisa estar
atualizado**. Se houver mudanças de comportamento ainda não refletidas no
TECH-SPEC, sinalize antes de projetar um entregável que sairá defasado.

## O filtro cliente: o que traduzir, o que OMITIR

O leitor é o cliente, não um desenvolvedor. O documento descreve **comportamento
de negócio**, não implementação.

**Traduza para linguagem funcional:**
- Fluxos → jornadas de negócio. Em vez de "no `afterSubmit` do Sales Order",
  escreva "Quando um pedido de venda é salvo, o sistema...".
- Regras de negócio → frases claras e numeradas, sem pressupor conhecimento
  técnico.
- Cálculos → descritos em palavras e, quando ajudar, com um exemplo numérico
  concreto.

**OMITA sempre (não pertencem ao documento do cliente):**
- Internal IDs, script IDs, IDs de campo, nomes de registro internos.
- Tipos de entrypoint (`beforeLoad`, `afterSubmit`, `scheduled`, etc.) e nomes de
  arquivo/script.
- Referências ao MANIFEST, caminhos de arquivo, detalhes de deploy/SDF.
- Arquitetura interna (EntryPoint/UseCase/Model, Suitelets como artefato técnico).

Regra prática: se o dado só faz sentido para quem vai *implantar* ou *manter* o
código, ele fica fora. Se descreve *o que o negócio observa*, ele entra.

## Manual do usuário

Documento operacional: como o usuário final acessa e usa as telas. Diferente do
documento de regras, é organizado por **tarefa** ("Criar a proposta", "Importar o
orçamento"), não por fluxo/regra.

**Fontes, nesta ordem de prioridade:**
1. **Prints de tela enviados pelo usuário** — o que aparece no manual. As marcações
   (retângulos vermelhos) indicam o que o passo deve destacar.
2. **Textos da própria tela** (rótulos, ajudas, mensagens), lidos do código da tela
   (ex.: o `*.config.js` de uma Tela NsSuitelet). Use os rótulos **exatamente** como
   aparecem na tela: botões, campos, menus, opções de lista.
3. **TECH-SPEC** — para as regras que o usuário vai encontrar na tela (obrigatoriedade,
   status, bloqueios, quem vê o quê). Traga só o que afeta a operação.

**Confira antes de escrever:**
- **Caminho de menu real:** se o acesso for por menu (center tab/category), confira os
  rótulos no objeto implantado (`object:import` no ambiente), não no que foi dito na
  conversa. Se divergirem, use o do sistema e avise o usuário.
- **Visibilidade por papel:** opções que só aparecem para alguns papéis (ex.: só
  Administrador) precisam ser ditas no manual.
- **Funcionalidade em construção:** marque com o componente `.preview` ("Versão
  inicial...") e peça retorno do usuário.

**Estrutura sugerida:** capa (tipo, título, escopo, versão) → "Como acessar" → uma
seção numerada por tarefa, cada uma com: frase do que fazer, tabela de campos/opções
quando houver, print com legenda e avisos (`.note`) / dicas (`.tip`).

## Estrutura recomendada do documento de regras de negócio

Use esta estrutura como base e adapte ao projeto. Escreva em **português
brasileiro**, tom profissional e claro.

```
# [Nome do projeto] — Documento de Regras de Negócio

## Controle de versão
(versão, data, autor — uma linha por revisão)

## 1. Contexto e objetivo
Por que o projeto existe e qual problema de negócio resolve.

## 2. Visão geral da solução
O que foi construído, em linguagem funcional. Panorama antes do detalhe.

## 3. Fluxos
Cada fluxo como uma jornada de negócio ("Quando X acontece, o sistema...").
Derive-os dos entrypoints do TECH-SPEC, mas descreva o gatilho em termos de
negócio — nunca nomeie o entrypoint.

## 4. Regras de negócio
Lista numerada, cada regra em uma frase clara.

## 5. Cálculos
Descrição funcional de cada cálculo, com exemplo numérico quando ajudar.

## 6. Premissas e limitações
O que o projeto assume como verdadeiro e o que está fora de escopo.

## 7. Glossário (opcional)
Termos do domínio que o cliente possa não conhecer.
```

## Renderização em PDF (padrão)

O timbrado é **uma imagem de página inteira** (logo no topo, grafismo cinza ao centro,
rodapé laranja com contatos) ancorada atrás do texto no header do `.docx`. Tamanho
Carta. O PDF é montado em duas camadas:

1. **Conteúdo em HTML** a partir de `assets/pdf-template.html` (copie para a área de
   trabalho, junto com os prints). O modelo já traz página Carta, as margens do
   timbrado (topo 34 mm, base 31 mm, laterais 25,4 mm), fundo transparente e as cores
   da Dome (laranja `#F2643C` e preto). Não altere margens nem tamanho de página.
2. **HTML → PDF** com o navegador em modo headless (no Windows, Edge):
   ```bash
   "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless --disable-gpu \
     --no-pdf-header-footer --print-to-pdf="<dir>\\conteudo.pdf" "file:///<dir>/documento.html"
   ```
3. **Aplicar o timbrado** atrás de cada página:
   ```bash
   python .claude/skills/client-doc-generator/scripts/timbrado_pdf.py conteudo.pdf Documento.pdf
   ```
   O script extrai a arte direto do `DomeTimbrado.docx`: se o timbrado mudar, basta
   trocar o `.docx`. Dependências: `pypdf`, `Pillow`.

Paginação: o conteúdo flui livremente; use `<div class="keep">` para manter juntos um
título/parágrafo e o print ou quadro logo abaixo. Evite quebras de página forçadas.

## Renderização em .docx — preservando o timbrado

O papel timbrado (`assets/DomeTimbrado.docx`) traz o cabeçalho e o rodapé da Dome
nos headers/footers do arquivo Word, com imagens e relacionamentos próprios.

**Não gere um `.docx` do zero.** A skill `docx` avisa que docx-js **não abre
arquivos existentes**; criar um documento novo perderia o timbrado. Em vez disso,
**edite o `DomeTimbrado.docx`**, injetando apenas o corpo e mantendo
header/footer/mídia intactos.

Carregue a skill **`docx`** e siga o caminho de **edição de documento existente**:

1. Copie o timbrado para a área de trabalho (o diretório da skill é read-only):
   `cp assets/DomeTimbrado.docx /home/claude/doc-cliente.docx`
2. `unzip` do `.docx`; remova entradas de symlink por segurança.
3. Edite **apenas o corpo** de `word/document.xml`: substitua os parágrafos do
   corpo, mas **preserve o `<w:sectPr>` final** — é ele que vincula o documento
   aos headers/footers do timbrado. Nunca remova o `sectPr`, nem os
   `word/header*.xml`, `word/footer*.xml`, seus rels e a mídia associada.
4. Rezip e valide (`scripts/office/validate.py`).

Consulte o `SKILL.md` da skill `docx` para os comandos exatos, os footguns de
tabela/lista e o `merge_runs.py`.

## Verifique a saída

Antes de entregar, **renderize e olhe** — confirme que o timbrado apareceu em
todas as páginas e que nenhum conteúdo interno vazou. Sem `pdftoppm` (Windows),
use `pypdfium2`:

```bash
python -c "import pypdfium2 as p; d=p.PdfDocument('Documento.pdf'); [d[i].render(scale=0.9).to_pil().save(f'page-{i+1}.png') for i in range(len(d))]"
```

Para `.docx`, converta antes com o LibreOffice
(`soffice --headless --convert-to pdf doc-cliente.docx`).

Leia as páginas e confira também a paginação: título separado do conteúdo, print
separado do texto que o apresenta, página quase vazia no fim.

Checklist de leitura: (a) logo e rodapé Dome presentes em todas as páginas e sem texto por cima; (b) nenhum internal
ID, nome de script ou tipo de entrypoint no texto; (c) fluxos legíveis por quem
não é técnico.

## Regeneração no fluxo de atualização

Quando o TECH-SPEC for atualizado, o documento do cliente pode ser regenerado sob
demanda. Espelhe o comportamento do `sdf-generator`: leia **o que mudou**
(changelog do TECH-SPEC) e regenere **apenas as seções afetadas**, sem reescrever
o que não mudou. Atualize a linha de versão no "Controle de versão".