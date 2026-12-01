"""Convert the mockup's template (app.html / index.html) into JSX so texts stay word for word.

Usage: python scripts/mockup_to_jsx.py
Writes src/generated/<Screen>View.tsx. Each view takes `v` (the values computed by the
screen's hook, the port of the mockup's renderVals()) and renders the mockup markup.
Directives: <sc-if value="{{ cond }}"> and <sc-for list="{{ items }}" as="x">.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOCKUP = ROOT.parent / "docs" / "mockup" / "eu-funding-agents-site"
OUT = ROOT / "src" / "views"

SCREENS = {  # name: (file, first line, last line) 1-based inclusive, from app.html
    "Header": ("app.html", 38, 60),
    "Search": ("app.html", 61, 228),
    "Elig": ("app.html", 229, 386),
    "Plan": ("app.html", 387, 984),
    "Pager": ("app.html", 985, 1044),
    "Four": ("app.html", 1045, 1104),
    "Overview": ("index.html", 66, 121),
}

VOID = {"input", "br", "img", "hr", "meta", "link", "source", "col"}
KEEP = {"viewBox", "preserveAspectRatio", "gradientUnits", "gradientTransform"}
EVENT = {"onclick": "onClick", "oninput": "onChange", "onchange": "onChange",
         "onsubmit": "onSubmit", "onkeydown": "onKeyDown"}
HOLE = re.compile(r"\{\{\s*(.*?)\s*\}\}")
TOKEN = re.compile(r"<!--.*?-->|<[^>]+>|[^<]+", re.S)
ATTR = re.compile(r'([^\s=/]+)(?:\s*=\s*"([^"]*)")?')


def camel(name: str) -> str:
    if name.startswith(("aria-", "data-")) or name in KEEP:
        return name
    if name == "class":
        return "className"
    if name == "for":
        return "htmlFor"
    if name.lower() in EVENT:
        return EVENT[name.lower()]
    if name == "xlink:href":
        return "xlinkHref"
    if name == "tabindex":
        return "tabIndex"
    if name == "readonly":
        return "readOnly"
    if name == "maxlength":
        return "maxLength"
    return re.sub(r"[-:](\w)", lambda m: m.group(1).upper(), name)


class Converter:
    def __init__(self) -> None:
        self.loop_vars: list[str] = []
        self.stack: list[str] = []

    def ref(self, expr: str) -> str:
        head = re.split(r"[.\[ ]", expr, maxsplit=1)[0]
        return expr if head in self.loop_vars else f"v.{expr}"

    def text_with_holes(self, value: str) -> str:
        """Attribute value with holes -> JS expression."""
        holes = HOLE.findall(value)
        if HOLE.fullmatch(value.strip()):
            return self.ref(holes[0])
        if not holes:
            return '"' + value.replace('"', '\\"') + '"'
        tpl = HOLE.sub(lambda m: "${" + self.ref(m.group(1)) + "}", value.replace("`", "\\`"))
        return "`" + tpl + "`"

    def style(self, value: str) -> str:
        items = []
        for decl in value.split(";"):
            if ":" not in decl:
                continue
            key, val = decl.split(":", 1)
            key, val = key.strip(), val.strip()
            if not key:
                continue
            if key.startswith("--"):
                k = f'"{key}"'
            else:
                k = re.sub(r"-(\w)", lambda m: m.group(1).upper(), key.lstrip("-"))
                if key.startswith("-webkit"):
                    k = "Webkit" + k[6:]
            items.append(f"{k}: {self.text_with_holes(val)}")
        return "{{" + ", ".join(items) + "}}"

    def attrs(self, raw: str, tag: str) -> str:
        out = []
        for name, value in ATTR.findall(raw):
            if name.startswith("hint-"):
                continue
            jname = camel(name)
            if value == "" and "=" not in raw.split(name, 1)[1][:2]:
                out.append(jname)  # boolean attribute
                continue
            if name == "style":
                out.append(f"style={self.style(value)}")
            elif HOLE.search(value):
                expr = self.text_with_holes(value)
                out.append(f"{jname}={{{expr}}}")
            else:
                if tag == "input" and jname == "value":
                    jname = "defaultValue"
                if tag == "input" and jname == "checked":
                    jname = "defaultChecked"
                if jname == "selected":
                    continue
                safe = value.replace("{", "&#123;").replace("}", "&#125;")
                out.append(f'{jname}="{safe}"')
        return (" " + " ".join(out)) if out else ""

    def convert(self, html: str) -> str:
        out: list[str] = []
        for m in TOKEN.finditer(html):
            tok = m.group(0)
            if tok.startswith("<!--"):
                out.append("{/* " + tok[4:-3].strip().replace("*/", "") + " */}")
                continue
            if not tok.startswith("<"):
                text = tok.replace("{", "&#123;").replace("}", "&#125;")
                text = re.sub(r"&#123;&#123;\s*(.*?)\s*&#125;&#125;",
                              lambda h: "{" + self.ref(h.group(1)) + "}", text)
                out.append(text)
                continue
            closing = tok.startswith("</")
            name = re.match(r"</?\s*([\w-]+)", tok).group(1)
            if name == "sc-if":
                if closing:
                    out.append("</>)}")
                else:
                    cond = HOLE.search(tok).group(1)
                    out.append("{" + self.ref(cond) + " && (<>")
                continue
            if name == "sc-for":
                if closing:
                    out.append("</React.Fragment>))}")
                    self.loop_vars.pop()
                else:
                    lst = HOLE.search(re.search(r'list="([^"]*)"', tok).group(1)).group(1)
                    var = re.search(r'as="([^"]*)"', tok).group(1)
                    src = self.ref(lst)
                    self.loop_vars.append(var)
                    idx = f"{var}_i"
                    out.append(f"{{({src} || []).map(({var}: any, {idx}: number) => "
                               f"(<React.Fragment key={{{idx}}}>")
                continue
            if closing:
                if name in VOID:
                    continue
                out.append(f"</{name}>")
                continue
            body = tok[1 + len(name):-1].rstrip("/").strip()
            self_close = tok.endswith("/>") or name in VOID
            out.append(f"<{name}{self.attrs(body, name)}{' /' if self_close else ''}>")
        return "".join(out)


def main(only: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for screen, (file, first, last) in SCREENS.items():
        if only and screen not in only:
            continue
        lines = (MOCKUP / file).read_text(encoding="utf-8").splitlines()[first - 1 : last]
        html = "\n".join(lines)
        jsx = Converter().convert(html)
        code = (
            "// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.\n"
            "// @ts-nocheck\n"
            'import React from "react";\n\n'
            f"export default function {screen}View({{ v }}: {{ v: any }}) {{\n"
            f"  return (\n    <>\n{jsx}\n    </>\n  );\n}}\n"
        )
        (OUT / f"{screen}View.tsx").write_text(code, encoding="utf-8")
        print(f"{screen}: {len(lines)} lines -> {OUT / (screen + 'View.tsx')}")


if __name__ == "__main__":
    import sys

    main(sys.argv[1:])  # optional screen names; views are adapted by hand after conversion
