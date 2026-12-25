"""Pasa el examen (ver generar.py) sobre tus skills: python medicion/medir.py [--sin-significado] [--agente] [--con-skill] [--traducir] [-v]

Acierto exacto = entre las 3 secciones devueltas está la misma de donde salió la pregunta. Es una nota exigente: muchas veces otra
skill responde lo mismo y aquí cuenta como fallo. «Misma skill» = al menos llegó a la skill correcta.
--agente busca con los términos en inglés que escribiría un agente al leer la pregunta (ver como_agente.py).
--con-skill mira solo dentro de la skill correcta, como cuando el agente ya sabe cuál es (arana partes … -s skill).
--traducir añade la traducción de un modelo local (Ollama con qwen3:4b-instruct).
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from arana_skills import fuentes, vectores
from arana_skills.indice import Indice
from arana_skills.traducir import al_ingles

ind = Indice(embed=None if "--sin-significado" in sys.argv else vectores.cargar())
todas = fuentes.skills()
ind.sincronizar("skills:", todas)
examen = json.loads((Path(__file__).parent / "examen.json").read_text())
agente = "--agente" in sys.argv
exacto = skill = dado = entero = 0
ms = []
for c in examen:
    r = ind.buscar(c["agente"] if agente else c["consulta"], ["skills:"], [c["fuente"]] if "--con-skill" in sys.argv else [],
                     traducida=al_ingles(c["consulta"], "qwen3:4b-instruct") if "--traducir" in sys.argv else "")
    corta = c["fuente"].split(":")[-1]                       # la misma skill instalada suelta y como plugin
    mismas = [p for p in r["partes"] if p["fuente"].split(":")[-1] == corta]
    ok = any(p["titulo"] == c["titulo"] for p in mismas)
    exacto, skill = exacto + ok, skill + bool(mismas)
    dado, entero = dado + sum(len(p["texto"]) for p in r["partes"]) // 4, entero + r["entero"] // 4
    ms.append(r["ms"])
    if "-v" in sys.argv:
        print("✓" if ok else "~" if mismas else "✗", c["consulta"], "|", c["fuente"], "→", ", ".join(p["fuente"] for p in r["partes"]))
n = len(examen)
print(f"{len(todas)} skills, {r['miradas']} secciones, {n} preguntas, {'con' if ind.embed else 'sin'} significado, "
      f"{'términos del agente' if agente else 'pregunta en español'}{', skill conocida' if '--con-skill' in sys.argv else ''}")
print(f"sección exacta {exacto}/{n} · misma skill {skill}/{n} · {statistics.median(ms):.0f} ms · "
      f"{dado // n} tokens por respuesta en vez de {entero // n} ({100 - 100 * dado / max(entero, 1):.0f} % menos)")
