"""Añade a cada pregunta los términos en inglés que buscaría un agente. Solo ve la pregunta, nunca la sección ni la skill."""
import json
import os
import sys
import urllib.request
from pathlib import Path

ruta = Path(sys.argv[1])
examen = json.loads(ruta.read_text())
pedido = ("Eres un agente de programación. Para cada pregunta escribe la búsqueda que harías en una documentación técnica en inglés: "
          "entre 4 y 8 palabras clave en inglés. Responde solo con un arreglo JSON de textos, en el mismo orden.\n\n"
          + "\n".join(f"{i}. {x['consulta']}" for i, x in enumerate(examen, 1)))
req = urllib.request.Request(os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
                             json.dumps({"model": os.environ["MODELO"], "max_tokens": 8000,
                                         "messages": [{"role": "user", "content": pedido}]}).encode(),
                             {"Content-Type": "application/json", "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'x')}"})
with urllib.request.urlopen(req, timeout=100) as r:
    t = json.loads(r.read())["choices"][0]["message"]["content"]
claves = json.loads(t[t.index("["):t.rindex("]") + 1])
assert len(claves) == len(examen), f"{len(claves)} respuestas para {len(examen)} preguntas"
ruta.write_text(json.dumps([{**x, "agente": k} for x, k in zip(examen, claves)], ensure_ascii=False, indent=1) + "\n")
