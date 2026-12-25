"""Qué skills se cargan de verdad, según los chats guardados de Claude Code (solo lee nombres, nada sale del equipo)."""
import re
import time
from collections import Counter

from .fuentes import HOME

USO = re.compile(r'"name":"Skill","input":\{"skill":"([^"]+)"')


def usadas(dias=45, raices=None):
    c, chats = Counter(), 0
    for raiz in raices or sorted(HOME.glob(".claude*/projects")):
        for f in raiz.glob("**/*.jsonl"):
            if time.time() - f.stat().st_mtime > dias * 86400:
                continue
            chats += 1
            with open(f, errors="replace") as h:
                for l in h:
                    if '"name":"Skill"' in l:
                        c.update(USO.findall(l))
    return c, chats
