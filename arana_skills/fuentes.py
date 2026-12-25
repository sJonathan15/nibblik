"""De dónde se lee: skills instaladas, carpetas de notas y documentos (PDF, Word…) pasados a texto."""
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

HOME = Path.home()
DATOS = Path(os.environ.get("ARANA_DATOS") or
             Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share") / "arana-skills")
NO_LEER = re.compile(r"^(readme|license|changelog|contributing|code_of_conduct|security|third_party|agents|claude)", re.I)
NO_ENTRAR = {"node_modules", "tests", "test", "evals", "venv", "__pycache__", "dist", "build"}
TEXTO = {".md", ".markdown", ".txt"}
CONVERTIR = {".pdf", ".docx", ".pptx", ".xlsx"}


def convertido(ruta):
    return DATOS / "convertidos" / (hashlib.sha1(str(ruta).encode()).hexdigest()[:16] + ".md")


def texto_de(ruta):
    """(texto, archivo donde valen los números de línea). PDF y Office pasan por markitdown una sola vez."""
    ruta = Path(ruta)
    if ruta.suffix.lower() not in CONVERTIR:
        return ruta.read_text(errors="replace"), ruta
    md = convertido(ruta)
    if not md.exists() or md.stat().st_mtime < ruta.stat().st_mtime:
        r = subprocess.run(["markitdown", str(ruta)], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise OSError(f"markitdown no pudo leer {ruta.name}")
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(r.stdout)
        md.chmod(0o600)
    return md.read_text(errors="replace"), md


def cabecera(ruta):
    """name y description del frontmatter, sin depender de PyYAML."""
    t = Path(ruta).read_text(errors="replace")[:8000]
    m = re.match(r"---\n(.*?)\n---", t, re.S)
    d, clave = {}, None
    for l in (m.group(1) if m else "").splitlines():
        c = re.match(r"([\w-]+):\s*(.*)", l)
        if c:
            clave = c.group(1)
            d[clave] = "" if c.group(2) in (">", "|", ">-", "|-") else c.group(2).strip("\"' ")
        elif clave and l.startswith((" ", "\t")):
            d[clave] = (d[clave] + " " + l.strip()).strip()
    return d


def archivos_skill(skill_md):
    """SKILL.md y sus .md de referencia; no entra en skills anidadas ni en papeles del repo."""
    skill_md = Path(skill_md)
    base, out = skill_md.parent, [skill_md]
    for d, dirs, fs in os.walk(base):
        if Path(d) != base and "SKILL.md" in fs:
            dirs[:] = []
            continue
        dirs[:] = sorted(x for x in dirs if x not in NO_ENTRAR and not x.startswith("."))
        out += [Path(d) / f for f in sorted(fs) if f.endswith(".md") and f != "SKILL.md" and not NO_LEER.match(f)]
    return out


def fuente_skill(nombre, skill_md, descripcion=None):
    if descripcion is None:
        descripcion = cabecera(skill_md).get("description", "")
    return {"nombre": nombre, "descripcion": descripcion, "archivos": archivos_skill(skill_md), "tipo": "skill"}


def skills(carpetas=None):
    """Skills de Claude Code (usuario, proyecto y plugins instalados) y de Codex, o las de `carpetas`."""
    vistas, out = set(), []

    def poner(nombre, f):
        if f.is_file() and nombre not in vistas:
            vistas.add(nombre)
            out.append(fuente_skill(nombre, f))

    for base in carpetas or [Path.cwd() / ".claude/skills", HOME / ".claude/skills", HOME / ".codex/skills"]:
        for f in sorted(Path(base).glob("*/SKILL.md")):
            poner(f.parent.name, f)
    if not carpetas:
        try:
            inst = json.loads((HOME / ".claude/plugins/installed_plugins.json").read_text()).get("plugins", {})
        except (OSError, ValueError):
            inst = {}
        for clave, entradas in sorted(inst.items()):
            for e in entradas[:1]:
                for f in sorted(Path(e.get("installPath", "/nada")).glob("**/skills/*/SKILL.md")):
                    poner(f"{clave.split('@')[0]}:{f.parent.name}", f)
    return out


def notas(rutas):
    """Cada archivo de texto o documento dentro de `rutas` es una fuente."""
    puede = bool(shutil.which("markitdown"))
    vale = TEXTO | (CONVERTIR if puede else set())
    out = []
    for r in map(lambda x: Path(x).expanduser().resolve(), rutas):
        if not r.exists():
            raise FileNotFoundError(f"no existe {r}")
        if r.is_file():
            hallados = [r]
        else:
            hallados, pasadas = [], set()
            for d, dirs, fs in os.walk(r, followlinks=True):     # hay quien enlaza carpetas dentro de sus notas
                if os.path.realpath(d) in pasadas:               # un enlace que vuelve sobre sí mismo
                    dirs[:] = []
                    continue
                pasadas.add(os.path.realpath(d))
                dirs[:] = sorted(x for x in dirs if x not in NO_ENTRAR and not x.startswith("."))
                hallados += [Path(d) / f for f in sorted(fs) if not f.startswith((".", "~$"))]
        out += [{"nombre": str(f.relative_to(r)) if f != r else f.name, "descripcion": "", "archivos": [f], "tipo": "nota"}
                for f in hallados if f.suffix.lower() in vale]
    return out
