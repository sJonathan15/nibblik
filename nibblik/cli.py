"""nibblik — la sección exacta de tus skills y notas, sin leerlas enteras."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__, fuentes, motor, uso, vectores
from .indice import Indice
from .traducir import al_ingles

ORDENES = "partes", "indexar", "util", "no", "aprendido", "sin-uso"


def opciones():
    ap = argparse.ArgumentParser(prog="nibblik", description=__doc__)
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="orden", required=True)
    p = sub.add_parser("partes", help="busca y devuelve las secciones exactas; es lo mismo que: nibblik \"lo que busco\"")
    i = sub.add_parser("indexar", help="lee todo ahora (solo hace falta una vez; después se actualiza solo)")
    for x in (p, i):
        x.add_argument("--en", action="append", default=[], metavar="RUTA", help="esta carpeta o archivo de notas, no las skills")
        x.add_argument("--skills-en", action="append", default=[], metavar="CARPETA", help="las skills de esta carpeta")
    p.add_argument("consulta", nargs="+")
    p.add_argument("-s", "--skill", default="", help="mirar solo en estas skills, separadas por coma")
    p.add_argument("-n", type=int, default=3, help="cuántas secciones (3)")
    p.add_argument("--json", action="store_true")
    for orden, ayuda in (("util", "marca que sirvió: nibblik util 12 1"), ("no", "marca que no sirvió: nibblik no 12")):
        v = sub.add_parser(orden, help=ayuda)
        v.add_argument("busqueda", type=int)
        v.add_argument("partes", type=int, nargs="*")
    sub.add_parser("aprendido", help="lo más útil hasta ahora, para subirlo a tus notas")
    u = sub.add_parser("sin-uso", help="skills instaladas que no se cargaron en los últimos días")
    u.add_argument("--dias", type=int, default=45)
    return ap


def pintar_aprendido(filas):
    if not filas:
        return f"Todavía no hay nada: marca lo que sirve con «{motor.COMANDO} util <búsqueda> <n>»."
    return "\n".join(f"- {e['fuente']} · {e['titulo']} — útil {e['util']}, salió {e['veces']} · {e['leida']}:{e['ini']}-{e['fin']}\n"
                     f"  buscado como: {' | '.join(e['consultas'][-3:])}" for e in filas[:20])


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] not in ORDENES + ("-h", "--help", "--version"):
        argv = ["partes", *argv]                           # nibblik "lo que busco"
    o = opciones().parse_args(argv)
    ind = Indice(embed=vectores.cargar())
    if o.orden in ("partes", "indexar"):
        if o.en:
            try:
                donde, ambito = fuentes.notas(o.en), "notas:" + "|".join(sorted(str(Path(r).expanduser().resolve()) for r in o.en))
            except FileNotFoundError as e:
                sys.exit(str(e))
        else:
            donde, ambito = fuentes.skills(o.skills_en), "skills:" + "|".join(o.skills_en)
        leidos, fallos = ind.sincronizar(ambito, donde)
        for f in fallos:
            print("no pude leer", f, file=sys.stderr)
    if o.orden == "indexar":
        faltan = ind.sin_vector() if ind.embed else 0
        n = ind.vectorizar(avisar=lambda h: print(f"\r{h}/{faltan} secciones con significado", end="", file=sys.stderr, flush=True))
        print(f"{len(donde)} fuentes al día, {leidos} archivos releídos, {n} vectores nuevos"
              + ("" if ind.embed else ". Para buscar también por significado: pip install 'nibblik[significado]'"))
    elif o.orden == "partes":
        consulta = " ".join(o.consulta)
        solo = [s for s in o.skill.split(",") if s]
        faltan = set(solo) - {f["nombre"] for f in donde}
        if faltan:
            sys.exit("no conozco: " + ", ".join(sorted(faltan)))
        faltan = ind.sin_vector() if ind.embed else 0
        if 0 < faltan <= 64:                               # unas pocas secciones cambiadas se calculan al momento
            faltan -= ind.vectorizar()
        res = ind.buscar(consulta, [ambito], solo, o.n, "" if o.en else al_ingles(consulta))
        numero = ind.anotar(consulta, res["partes"])
        print(json.dumps({**res, "busqueda": numero}, ensure_ascii=False, indent=1) if o.json else motor.pintar(res, numero))
        if faltan:
            print(f"({faltan} secciones aún sin significado: ejecuta «nibblik indexar» una vez)", file=sys.stderr)
    elif o.orden in ("util", "no"):
        try:
            ind.votar(o.busqueda, 1 if o.orden == "util" else -1, o.partes)
        except ValueError as e:
            sys.exit(str(e))
        print("Anotado.")
    elif o.orden == "aprendido":
        print(pintar_aprendido(ind.aprendido()))
    else:
        c, chats = uso.usadas(o.dias)
        todas = [f["nombre"] for f in fuentes.skills()]
        nunca = [n for n in todas if n not in c]
        print(f"{chats} chats en {o.dias} días · {len(todas) - len(nunca)} skills usadas de {len(todas)}\nSin uso: " + ", ".join(nunca))


if __name__ == "__main__":
    main()
