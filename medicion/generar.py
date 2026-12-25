"""Escribe el examen: toma secciones al azar de tus skills y pide a un modelo la pregunta que haría una persona.

OPENAI_BASE_URL=http://localhost:11434/v1 MODELO=qwen3 python medicion/generar.py 60 > medicion/examen.json
"""
import json
import os
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from arana_skills import fuentes, motor

PEDIDO = """Esta es una sección de una guía para agentes de programación:

---
Skill: {fuente}
Título: {titulo}
{texto}
---

Escribe UNA pregunta o pedido corto en español (6 a 14 palabras) que haría una persona que necesita justo esta sección y
todavía no la ha leído. Que se entienda sola, con palabras de la calle, sin copiar el título y sin nombrar la skill.
Si la sección no responde a nada concreto (un índice, una lista de enlaces, una licencia), escribe solo: NADA
Responde solo con la pregunta."""


def preguntar(t):
    cuerpo = {"model": os.environ.get("MODELO", "rapido"), "temperature": 0.7, "max_tokens": 2000,
              "messages": [{"role": "user", "content": PEDIDO.format(**t)}]}
    req = urllib.request.Request(os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions", json.dumps(cuerpo).encode(),
                                 {"Content-Type": "application/json", "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'x')}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            q = json.loads(r.read())["choices"][0]["message"]["content"] or ""
    except (OSError, ValueError, KeyError) as e:
        print("sin respuesta:", e, file=sys.stderr)
        return None
    q = re.sub(r"<think>.*?</think>", "", q, flags=re.S).strip().strip("\"«»")
    return None if not q or "NADA" in q or "\n" in q else {"consulta": q, "fuente": t["fuente"], "titulo": t["titulo"]}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    omitir = set(os.environ.get("OMITIR", "").split(","))
    skills = [s for s in fuentes.skills() if s["nombre"] not in omitir]
    random.seed(int(os.environ.get("SEMILLA", "7")))
    elegidas = []
    for s in random.sample(skills, min(len(skills), n * 2)):       # una por skill: que no gane la que más páginas tiene
        trozos = [t for a in s["archivos"] for t in motor.trocear(a.read_text(errors="replace")) if 300 < len(t[3]) < 1700 and t[0]]
        if trozos:
            titulo, _, _, texto = random.choice(trozos)
            elegidas.append({"fuente": s["nombre"], "titulo": titulo, "texto": texto})
    with ThreadPoolExecutor(4) as ex:
        examen = [x for x in ex.map(preguntar, elegidas[:int(n * 1.3)]) if x][:n]
    print(json.dumps(examen, ensure_ascii=False, indent=1))
