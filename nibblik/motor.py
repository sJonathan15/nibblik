"""Partir markdown por secciones, entender la consulta y dar formato a la respuesta."""
import re
import unicodedata

from .palabras import ES_EN, VACIAS

PARTE_MAX = 1600     # caracteres por trozo: una sección más larga se corta al acabar una línea
COMANDO = "nibblik"      # lo que se sugiere escribir; otro programa que use este motor pone el suyo
SALIDA_MAX = 3200    # caracteres de texto por respuesta (≈800 tokens)

OBLIGA = r"critical|mandatory|must|never|always|required|non-negotiable|warning|safety|prerequisites?|" \
         r"obligatori[oa]s?|nunca|siempre|advertencias?|importante|requisitos|reglas|rules"
TITULO_OBLIGA = re.compile(rf"\b({OBLIGA})\b", re.I)
LINEA_OBLIGA = re.compile(r"^[\s>*_\-⚠️!]*(critical|important|mandatory|warning|importante|obligatorio|advertencia)\b",
                          re.I)


def plano(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def contenido(texto):
    return [t for t in re.findall(r"[a-z0-9]+", plano(texto)) if len(t) > 1 and t not in VACIAS]


def trocear(texto):
    """Markdown → [(título con sus padres, línea inicial, línea final, texto)], sin cortar bloques de código."""
    lineas = texto.splitlines()
    i0 = 0
    if lineas and lineas[0].strip() == "---":          # frontmatter
        i0 = next((i + 1 for i, l in enumerate(lineas[1:], 1) if l.strip() == "---"), 0)
    out, pila, ini, tam, codigo = [], [], i0, 0, False

    def cerrar(fin):
        cuerpo = lineas[ini:fin]
        # menos de 100 caracteres sin contar títulos es solo una introducción: gastaría un puesto sin decir nada
        if sum(len(l.strip()) for l in cuerpo if not re.match(r"#{1,6}\s", l)) >= 100:
            out.append((" › ".join(t for _, t in pila), ini + 1, fin, "\n".join(cuerpo).strip()))

    for i in range(i0, len(lineas)):
        l = lineas[i]
        m = None if codigo else re.match(r"(#{1,6})\s+(.+)", l)
        if m or (tam > PARTE_MAX and not codigo):
            cerrar(i)
            ini, tam = i, 0
        if m:
            n = len(m.group(1))
            pila = [p for p in pila if p[0] < n] + [(n, m.group(2).strip("# "))]
        if l.lstrip().startswith(("```", "~~~")):
            codigo = not codigo
        tam += len(l) + 1
    cerrar(len(lineas))
    return out


def terminos(consulta, existe=None, parecida=None):
    """Palabras de la consulta más sus traducciones. Una palabra desconocida se cambia por la más parecida del índice."""
    out = []
    for t in contenido(consulta):
        # las claves cortas («red», «ia») solo valen como palabra entera: «reducir» no es una red
        en = [w for k, ws in ES_EN.items() if (t in (k, k + "s", k + "es") if len(k) < 5 else t.startswith(k))
              for w in ws.split()]
        if not en and parecida and len(t) >= 5 and not existe(t):
            en = parecida(t)
        out += [w for w in [t, *en] if w not in out]
    return out


def avisos_de(trozos, dados):
    """Avisos de la skill que valen aunque solo se lea una sección: títulos tipo «Critical rules» y líneas «IMPORTANT»."""
    out = []
    for t in trozos:
        ultimo = t["titulo"].split(" › ")[-1]
        if (t["leida"], t["ini"]) in dados or ultimo in {o["titulo"] for o in out}:
            continue
        linea = next((l for l in t["texto"].splitlines() if LINEA_OBLIGA.match(l)), "")
        if TITULO_OBLIGA.search(ultimo) or linea:
            linea = re.sub(r"[*_`>#]+", "", linea).strip()
            out.append({"fuente": t["fuente"], "titulo": ultimo, "ruta": t["leida"], "ini": t["ini"], "fin": t["fin"],
                        "linea": linea[:160] + ("…" if len(linea) > 160 else "")})
    out.sort(key=lambda o: not TITULO_OBLIGA.search(o["titulo"]))    # un título entero pesa más que una línea suelta
    return out[:2]


def pintar(res, numero=None):
    """Salida para leer en terminal o por un agente; corta a propósito."""
    out = []
    for i, p in enumerate(res["partes"], 1):
        out.append(f"### {i}. {p['fuente']} · {p['titulo']}\n{p['leida']}:{p['ini']}-{p['fin']}"
                   + (f"  (texto de {p['ruta']})" if p["leida"] != p["ruta"] else "")
                   + f"\n{p['texto']}" + ("\n[…cortado: lee esas líneas]" if p["cortado"] else "") + "\n")
    if not res["partes"]:
        out.append("Nada claro. Prueba con otras palabras o di la skill con -s <skill>.")
    for a in res["avisos"]:
        out.append(f"⚠ {a['fuente']} obliga también a «{a['titulo']}» {a['ruta']}:{a['ini']}-{a['fin']}"
                   + (f" — {a['linea']}" if a["linea"] else ""))
    dado = sum(len(p["texto"]) for p in res["partes"]) // 4
    pie = f"— {res['miradas']} secciones · {res['ms']} ms · ~{dado} tokens"
    if res["entero"] // 4 > dado:
        pie += f" en vez de ~{res['entero'] // 4}"
    if numero and res["partes"]:
        pie += f" · ¿sirvió? {COMANDO} util {numero} <n>  |  {COMANDO} no {numero}"
    return "\n".join(out + [pie])
