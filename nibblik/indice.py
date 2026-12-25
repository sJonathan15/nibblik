"""El índice, en un solo archivo SQLite de este equipo: secciones, vectores, búsquedas y si sirvieron.

Se pone al día solo: en cada búsqueda se releen únicamente los archivos que cambiaron.
"""
import difflib
import hashlib
import json
import sqlite3
import time
from array import array
from contextlib import closing

from . import motor
from .fuentes import DATOS, texto_de

RRF = 20
CANDIDATOS = 100
COLUMNAS = "fuente, titulo, texto, ruta, leida, ini, fin, rowid"


class Indice:
    def __init__(self, ruta=None, embed=None):
        self.ruta, self.embed, self._matriz = ruta or DATOS / "nibblik.db", embed, None
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._abrir()) as c, c:
            for intento in range(100):                     # este cambio no respeta el timeout si otro proceso crea el índice a la vez
                try:
                    c.execute("pragma journal_mode=wal")
                    break
                except sqlite3.OperationalError:
                    if intento == 99:
                        raise
                    time.sleep(0.05)
            c.executescript("""
                create virtual table if not exists trozos using fts5(fuente, descripcion, titulo, texto, ruta unindexed,
                    leida unindexed, ini unindexed, fin unindexed, vector unindexed,
                    tokenize='porter unicode61 remove_diacritics 2');
                create virtual table if not exists palabras using fts5vocab(trozos, row);
                create table if not exists archivos(ambito text, ruta text, fuente text, firma text, desde int, hasta int,
                    primary key(ambito, ruta));
                create table if not exists vectores(clave text primary key, v blob);
                create table if not exists busquedas(id integer primary key, fecha real, consulta text, partes text);
                create table if not exists votos(busqueda int, parte int, valor int, primary key(busqueda, parte));""")
        self.ruta.chmod(0o600)

    def _abrir(self):
        return sqlite3.connect(self.ruta, timeout=10)     # una conexión por operación: un servicio usa varios hilos

    # ---------------------------------------------------------------- poner al día

    def sincronizar(self, ambito, fuentes):
        """Deja en el índice exactamente estas fuentes para `ambito`. Devuelve (archivos releídos, no legibles)."""
        ahora, fallos = {}, []
        for f in fuentes:
            base = ""
            for i, r in enumerate(f["archivos"]):
                try:
                    st = r.stat()
                except OSError:
                    continue
                firma = f"{st.st_mtime_ns}:{st.st_size}"
                base = base or firma                       # si cambia el SKILL.md cambia la descripción de todas sus secciones
                ahora[str(r)] = (f, r, f"{base}|{firma}")

        def cambios(c):
            antes = {r: (firma, a, b) for r, firma, a, b in
                     c.execute("select ruta, firma, desde, hasta from archivos where ambito=?", (ambito,))}
            return (antes, [r for r in antes if r not in ahora or antes[r][0] != ahora[r][2]],
                    [r for r in ahora if r not in antes or antes[r][0] != ahora[r][2]])

        with closing(self._abrir()) as c:
            _, sobran, faltan = cambios(c)
            if not sobran and not faltan:
                return 0, fallos
            leidos = {}
            for r in faltan:                               # leer y convertir puede tardar: antes de bloquear la base
                try:
                    texto, leida = texto_de(ahora[r][1])
                    leidos[r] = motor.trocear(texto), leida
                except Exception as e:                     # un PDF dañado no puede tumbar la búsqueda
                    fallos.append(f"{r}: {e}")
                    leidos[r] = [], r                      # anotado sin secciones: no se reintenta hasta que cambie
            with c:
                c.execute("begin immediate")
                antes, sobran, faltan = cambios(c)         # otro proceso pudo adelantarse mientras se leía
                for r in sobran:
                    c.execute("delete from trozos where rowid between ? and ?", antes[r][1:])
                    c.execute("delete from archivos where ambito=? and ruta=?", (ambito, r))
                n = (c.execute("select max(hasta) from archivos").fetchone()[0] or 0) + 1
                for r in (r for r in faltan if r in leidos):
                    f, ruta, firma = ahora[r]
                    trozos, leida = leidos[r]
                    desde = n
                    for titulo, a, b, t in trozos:
                        titulo = titulo or ruta.stem
                        clave = hashlib.sha1(f"{titulo}: {t[:600]}".encode()).hexdigest()
                        c.execute("insert into trozos(rowid,fuente,descripcion,titulo,texto,ruta,leida,ini,fin,vector) "
                                  "values(?,?,?,?,?,?,?,?,?,?)",
                                  (n, f["nombre"], f["descripcion"][:500], titulo, t, r, str(leida), a, b, clave))
                        n += 1
                    c.execute("insert into archivos values(?,?,?,?,?,?)", (ambito, r, f["nombre"], firma, desde, n - 1))
        self._matriz = None
        return len(faltan), fallos

    def sin_vector(self):
        with closing(self._abrir()) as c:
            return c.execute("select count(distinct vector) from trozos where vector not in (select clave from vectores)").fetchone()[0]

    def vectorizar(self, tope=None, avisar=None):
        """Calcula los vectores que faltan, de a poco: se puede cortar y seguir después."""
        hechos = 0
        while self.embed and (tope is None or hechos < tope):
            with closing(self._abrir()) as c:
                filas = c.execute("select vector, titulo || ': ' || substr(texto, 1, 600) from trozos "
                                  "where vector not in (select clave from vectores) group by vector limit 64").fetchall()
            if not filas:
                break
            vs = self.embed([t for _, t in filas])
            with closing(self._abrir()) as c, c:
                c.executemany("insert or ignore into vectores values(?,?)",
                              [(k, array("f", map(float, v)).tobytes()) for (k, _), v in zip(filas, vs)])
            hechos += len(filas)
            if avisar:
                avisar(hechos)
        if hechos:
            self._matriz = None
        return hechos

    # ---------------------------------------------------------------- buscar

    def _cercanos(self, consulta, permitidos):
        """rowid de los trozos más parecidos en significado."""
        import numpy as np
        if self._matriz is None:
            with closing(self._abrir()) as c:
                filas = c.execute("select t.rowid, v.v from trozos t join vectores v on v.clave = t.vector").fetchall()
            if not filas:                                  # instalado, pero todavía sin «nibblik indexar»
                return []
            self._matriz = (np.array([r for r, _ in filas], dtype=np.int64),
                            np.frombuffer(b"".join(v for _, v in filas), dtype=np.float32).reshape(len(filas), -1))
        ids, m = self._matriz
        cos = m @ np.asarray(self.embed([consulta])[0], dtype=np.float32)
        cos[~np.isin(ids, np.fromiter(permitidos, dtype=np.int64))] = -1
        orden = np.argsort(-cos)[:CANDIDATOS]
        return [int(ids[i]) for i in orden if cos[i] > 0]

    def buscar(self, consulta, ambitos, solo=(), k=3, traducida=""):
        """Las `k` secciones que mejor responden dentro de `ambitos` (y, si se dice, solo de las fuentes `solo`).
        `traducida`: la misma consulta en inglés; se busca con las dos."""
        t0 = time.perf_counter()
        consulta = (consulta or "")[:1500]
        ambas = f"{consulta} {traducida}".strip()
        with closing(self._abrir()) as c:
            c.row_factory = sqlite3.Row
            sql = f"select desde, hasta from archivos where ambito in ({','.join('?' * len(ambitos))})"
            if solo:
                sql += f" and fuente in ({','.join('?' * len(solo))})"
            permitidos = {i for a, b in c.execute(sql, [*ambitos, *solo]) for i in range(a, b + 1)}

            def existe(p):
                return c.execute("select 1 from trozos where trozos match ? limit 1", (f'"{p}"',)).fetchone()

            def parecida(p):
                vocab = [r[0] for r in c.execute("select term from palabras where doc > 2")]
                return difflib.get_close_matches(p, vocab, n=1, cutoff=0.82)

            palabras = motor.terminos(ambas, existe, parecida)
            nota = {}
            if palabras and permitidos:
                q = " OR ".join(f'"{p}"' for p in palabras)
                lexico = [r[0] for r in c.execute("select rowid from trozos where trozos match ? "
                                                  "order by bm25(trozos, 1, 0.5, 2, 1)", (q,)) if r[0] in permitidos]
                nota = {i: 1 / (RRF + n) for n, i in enumerate(lexico[:CANDIDATOS])}
                if self.embed:
                    for n, i in enumerate(self._cercanos(ambas, permitidos)):
                        nota[i] = nota.get(i, 0) + 1 / (RRF + n)
            filas = {r["rowid"]: dict(r) for r in c.execute(
                f"select {COLUMNAS} from trozos where rowid in ({','.join(map(str, nota))})")}
            suyas = set(motor.contenido(consulta))
            for antes, clave, valor in self.votos():
                for i, f in filas.items():
                    if clave == [f["ruta"], f["titulo"]]:
                        nota[i] += valor * len(suyas & antes) / len(suyas | antes or {0}) / RRF
            partes, vistos, queda = [], set(), motor.SALIDA_MAX
            for i in sorted(filas, key=lambda i: -nota[i]):
                f = filas[i]
                if f["texto"] in vistos:                   # la misma referencia copiada en dos sitios
                    continue
                vistos.add(f["texto"])
                partes.append({**f, "texto": f["texto"][:queda], "cortado": len(f["texto"]) > queda})
                queda -= len(partes[-1]["texto"])
                if len(partes) >= k or queda < 200:
                    break
            avisos, entero = [], 0
            for fuente, ruta in {p["fuente"]: p["ruta"] for p in partes}.items():
                r = c.execute(f"select ruta, desde, hasta from archivos where fuente=? and ambito in ({','.join('?' * len(ambitos))}) "
                              "order by ruta like '%/SKILL.md' desc, ruta=? desc limit 1", (fuente, *ambitos, ruta)).fetchone()
                try:
                    entero += len(texto_de(r["ruta"])[0])
                except OSError:
                    pass
                if r["ruta"].endswith("/SKILL.md"):
                    dados = {(p["leida"], p["ini"]) for p in partes}
                    avisos += motor.avisos_de([dict(x) for x in c.execute(
                        f"select {COLUMNAS} from trozos where rowid between ? and ? order by rowid", (r["desde"], r["hasta"]))], dados)
        return {"partes": partes, "avisos": avisos[:4], "miradas": len(permitidos), "entero": entero,
                "ms": round((time.perf_counter() - t0) * 1000)}

    # ---------------------------------------------------------------- aprender

    def anotar(self, consulta, partes):
        datos = [{k: p[k] for k in ("fuente", "titulo", "ruta", "leida", "ini", "fin")} for p in partes]
        with closing(self._abrir()) as c, c:
            return c.execute("insert into busquedas(fecha, consulta, partes) values(?,?,?)",
                             (time.time(), consulta, json.dumps(datos, ensure_ascii=False))).lastrowid

    def votar(self, busqueda, valor, partes=()):
        """valor 1 = sirvió, -1 = no sirvió. Sin `partes`, vale para todas las de esa búsqueda."""
        with closing(self._abrir()) as c, c:
            fila = c.execute("select partes from busquedas where id=?", (busqueda,)).fetchone()
            if not fila:
                raise ValueError(f"no hay búsqueda {busqueda}")
            n = len(json.loads(fila[0]))
            elegidas = list(partes) or range(1, n + 1)
            if any(not 1 <= p <= n for p in elegidas):
                raise ValueError(f"la búsqueda {busqueda} tiene partes de 1 a {n}")
            c.executemany("insert or replace into votos values(?,?,?)", [(busqueda, p, valor) for p in elegidas])

    def _historial(self):
        with closing(self._abrir()) as c:
            votos = {(b, p): v for b, p, v in c.execute("select * from votos")}
            for i, consulta, partes in c.execute("select id, consulta, partes from busquedas order by id"):
                for n, p in enumerate(json.loads(partes), 1):
                    yield consulta, p, votos.get((i, n), 0)

    def votos(self):
        return [(set(motor.contenido(q)), [p["ruta"], p["titulo"]], v) for q, p, v in self._historial() if v]

    def aprendido(self):
        """Lo que sirvió, o salió 3 veces sin quejas: candidatas a tus notas esenciales."""
        d = {}
        for q, p, v in self._historial():
            e = d.setdefault((p["ruta"], p["titulo"]), {"veces": 0, "util": 0, "no": 0, "consultas": []})
            e.update(p)
            e["veces"] += 1
            e["util"] += v > 0
            e["no"] += v < 0
            if q not in e["consultas"]:
                e["consultas"].append(q)
        buenas = [e for e in d.values() if e["util"] > e["no"] or (e["veces"] >= 3 and not e["no"])]
        return sorted(buenas, key=lambda e: (-e["util"], -e["veces"]))
