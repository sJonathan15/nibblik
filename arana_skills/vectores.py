"""Búsqueda por significado, opcional: pip install 'arana-skills[significado]'."""
from .fuentes import DATOS

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def cargar():
    """Función textos → vectores, o None si fastembed no está instalado. El modelo se carga al primer uso."""
    try:
        from fastembed import TextEmbedding
    except ImportError:
        return None
    modelo = []

    def embed(textos):
        if not modelo:
            modelo.append(TextEmbedding(MODELO, cache_dir=str(DATOS / "modelos")))
        out = []
        for v in modelo[0].embed(textos):
            largo = float((v * v).sum()) ** 0.5 or 1
            out.append([float(x) / largo for x in v])
        return out
    return embed
