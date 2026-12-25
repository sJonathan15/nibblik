"""Palabras clave en inglés para una pregunta en español, con un modelo local de Ollama. Opcional: NIBBLIK_TRADUCTOR=<modelo>."""
import json
import os
import re
import urllib.request

OLLAMA = "http://127.0.0.1:11434/api/generate"
ESPANOL = re.compile(r"[¿¡ñáéíóú]|\b(el|la|los|las|un|una|del|al|que|como|cuando|donde|para|por|con|sin|mi|se)\b", re.I)
PEDIDO = """Turn this Spanish question into a search query for English technical documentation. \
Reply only with 4 to 8 English keywords, no punctuation, no explanations.

Question: ¿Cuánto debe durar la animación al abrir una ventana emergente?
Keywords: modal dialog open animation duration timing

Question: {}
Keywords:"""


def al_ingles(consulta, modelo=None):
    """La traducción, o "" si no hay modelo, la consulta no está en español u Ollama no responde: se busca igual sin ella."""
    modelo = modelo or os.environ.get("NIBBLIK_TRADUCTOR")
    if not modelo or not ESPANOL.search(consulta):
        return ""
    cuerpo = {"model": modelo, "prompt": PEDIDO.format(consulta[:500]), "stream": False, "think": False, "keep_alive": "2m",
              "options": {"temperature": 0, "num_predict": 40, "num_ctx": 1024}}
    try:
        with urllib.request.urlopen(urllib.request.Request(OLLAMA, json.dumps(cuerpo).encode()), timeout=10) as r:
            return json.load(r)["response"].strip().split("\n")[0][:200]
    except (OSError, ValueError, KeyError):
        return ""
