"""
list_objects.py — Gera listas customizadas (customlist_) a partir da seção
"## Listas Customizadas" do MANIFEST.

Formato do manifest (ver skill manifest-standards, "Seção: Listas Customizadas"):

    ### `customlist_x`* — Nome da Lista

    Texto livre (documentação; não vai para o XML).

    | Ordem | Valor | Abreviação | Descrição |
    | ----- | ----- | ---------- | --------- |
    | 1     | Nome completo | SIGLA | documentação |

- Colunas lidas pelo nome do cabeçalho. "Abreviação" é opcional.
- Ordem -> scriptid do valor (val_<Ordem>) e posição na lista; Valor -> <value>;
  Abreviação -> <abbreviation>. Descrição é só documentação (o SDF não tem descrição por valor).
- Lista que já tem XML na saída ou no src/Objects do projeto é pulada (o XML real pode ter
  valores acrescentados pelo cliente na conta). Só regrava com --overwrite.
"""
import os
import re
from xml.sax.saxutils import escape

import script_objects as so

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets",
                        "list-templates", "customlist.xml")


def parse_lists(text):
    body = so.section(text, r"Listas Customizadas")
    if not body:
        return []
    header_re = re.compile(r"^###\s+`(customlist_[^`]+)`\*?\s*[—-]+\s*(.+?)\s*$", re.MULTILINE)
    matches = list(header_re.finditer(body))
    lists = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        block = body[m.end():end]
        lists.append({
            "scriptid": so.clean(m.group(1)).lower(),
            "name": m.group(2).strip(),
            "rows": so.parse_table(block),
        })
    return lists


def load_template():
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    m = re.search(r"^([ \t]*<customvalue .*?</customvalue>)[ \t]*\n", tpl, re.MULTILINE | re.DOTALL)
    if not m:
        raise ValueError("template de lista sem bloco <customvalue>")
    return tpl[:m.start()] + "{{__values__}}\n" + tpl[m.end():], m.group(1)


def build_list_xml(lst, warnings):
    tpl, value_tpl = load_template()
    values, seen = [], set()
    for n, row in enumerate(lst["rows"], start=1):
        ordem = so.clean(row.get("ordem", "")) or str(n)
        valor = so.clean(row.get("valor", ""))
        if not valor:
            warnings.append(f"[{lst['scriptid']}] linha {n} sem Valor — ignorada")
            continue
        if not ordem.isdigit():
            warnings.append(f"[{lst['scriptid']}] Ordem '{ordem}' não numérica — usando {n}")
            ordem = str(n)
        if ordem in seen:
            warnings.append(f"[{lst['scriptid']}] Ordem {ordem} repetida — scriptid val_{ordem} duplicado")
        seen.add(ordem)
        abbr = so.clean(row.get("abreviacao", ""))
        values.append(so.fill(value_tpl, {
            "valueid": f"val_{ordem}",
            "value": escape(valor),
            "abbreviation": escape(abbr),
        }).rstrip("\n"))
    if not values:
        warnings.append(f"[{lst['scriptid']}] sem valores na tabela")
    if len(lst["scriptid"]) > 40:
        warnings.append(f"[{lst['scriptid']}] scriptid com mais de 40 caracteres")
    return so.fill(tpl, {
        "scriptid": lst["scriptid"],
        "name": escape(lst["name"]),
        "description": "",
        "__values__": "\n".join(values),
    }), len(values)


def generate_lists(text, manifest_path, out_dir, cfg, args):
    """Gera os XML de customlist. Devolve (gerados, pulados, avisos)."""
    warnings, generated, skipped = [], [], []
    fc_root = so.find_filecabinet_root(manifest_path, cfg.get("scripts", {}))
    objects_dir = os.path.join(os.path.dirname(fc_root), "Objects") if fc_root else None
    for lst in parse_lists(text):
        sid = lst["scriptid"]
        if cfg["only"] and sid not in cfg["only"]:
            continue
        if sid in cfg["skip"]:
            skipped.append((sid, "skip explícito"))
            continue
        found = so.existing_xml(sid, [out_dir, objects_dir])
        if found and not getattr(args, "overwrite", False):
            skipped.append((sid, f"XML já existe: {found} (use --overwrite para regravar)"))
            continue
        xml, n = build_list_xml(lst, warnings)
        path = found if found else os.path.join(out_dir, sid + ".xml")
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml)
        generated.append((sid, n, path))
    return generated, skipped, warnings
