# Template de lista customizada (SDF)

Template **whitelabel** usado pelo `scripts/list_objects.py`. Derivado de um export real
(`object:import` de `customlist_*`). Nenhum dado de cliente vive aqui.

| Arquivo | Objeto | Origem |
|---|---|---|
| `customlist.xml` | Lista customizada (`customlist_`) | export real |

## Placeholders

**Lista:** `{{scriptid}}`, `{{name}}`, `{{description}}`.

**Valor** (o bloco `<customvalue>` é repetido, um por linha da tabela do manifest):
`{{valueid}}` (`val_<Ordem>`), `{{value}}`, `{{abbreviation}}`.

## Regras para editar

- Mude a estrutura (tag nova exigida pelo SDF, `isordered`, `ismatrixoption`) **aqui**, não no código.
- Mantenha um único bloco `<customvalue>`: o gerador o recorta e repete.
- Valores entram com escape XML (`&`, `<`, `>`) feito pelo gerador.
