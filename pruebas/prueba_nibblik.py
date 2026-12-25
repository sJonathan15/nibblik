"""python -m unittest discover -s pruebas -p 'prueba_*.py'"""
import os
import shutil
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest import mock

TMP = Path(tempfile.mkdtemp())
os.environ["NIBBLIK_DATOS"] = str(TMP / "datos")            # nunca tocar los datos reales de quien prueba

from nibblik import cli, fuentes, motor, traducir, uso, vectores   # noqa: E402
from nibblik.indice import Indice                    # noqa: E402

DATOS = Path(__file__).parent / "datos"
vectores.cargar = lambda: None                            # las pruebas no bajan el modelo


def tearDownModule():
    shutil.rmtree(TMP)


class Caso(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=TMP))
        shutil.copytree(DATOS, self.dir / "d")
        self.skills = self.dir / "d/skills"
        self.ind = Indice(self.dir / "a.db")
        self.poner()

    def poner(self):
        return self.ind.sincronizar("s", fuentes.skills([self.skills]))

    def primero(self, q, **k):
        return self.ind.buscar(q, ["s"], **k)["partes"][0]


class Buscar(Caso):
    def test_lineas_citadas_son_reales(self):
        for q in ("drying time between coats", "roller nap for brick", "water per cup of rice"):
            for p in self.ind.buscar(q, ["s"])["partes"]:
                real = "\n".join(Path(p["leida"]).read_text().splitlines()[p["ini"] - 1:p["fin"]]).strip()
                self.assertEqual(real, p["texto"])

    def test_pregunta_en_espanol(self):
        self.assertIn("palette", self.primero("cómo elegir la paleta de colores")["titulo"])

    def test_llega_a_las_referencias(self):
        self.assertTrue(self.primero("roller nap for brick")["ruta"].endswith("rodillos.md"))

    def test_solo_en_una_skill(self):
        r = self.ind.buscar("water", ["s"], solo=["cocinar"])
        self.assertEqual({p["fuente"] for p in r["partes"]}, {"cocinar"})

    def test_avisa_reglas_obligatorias(self):
        r = self.ind.buscar("drying time between coats", ["s"], k=1)
        self.assertEqual([a["titulo"] for a in r["avisos"]], ["Critical rules"])

    def test_no_avisa_lo_que_ya_mostro(self):
        r = self.ind.buscar("critical rules wet wall fumes", ["s"], k=1)
        self.assertEqual(r["avisos"], [])

    def test_consultas_raras_no_rompen(self):
        for q in ("", "   ", 'comillas " y * ( ) AND OR NOT', "日本語", "a" * 5000):
            self.ind.buscar(q, ["s"])


class Cortar(unittest.TestCase):
    def test_comentario_en_codigo_no_es_titulo(self):
        t = motor.trocear((DATOS / "skills/pintar/SKILL.md").read_text())
        self.assertFalse(any("not a heading" in x[0] for x in t))

    def test_seccion_larga_se_corta(self):
        t = motor.trocear("# A\n" + ("palabra " * 20 + "\n") * 60)
        self.assertGreater(len(t), 3)
        self.assertTrue(all(len(x[3]) < motor.PARTE_MAX * 1.3 for x in t))

    def test_claves_cortas_no_confunden(self):
        self.assertNotIn("network", motor.terminos("reducir el peso"))
        self.assertIn("network", motor.terminos("problemas de red"))


class AlDia(Caso):
    def test_solo_relee_lo_que_cambia(self):
        self.assertEqual(self.poner()[0], 0)
        f = self.skills / "cocinar/SKILL.md"
        f.write_text(f.read_text() + "\n## Beans\n\n" + "Soak the beans overnight in cold water and change the water before you cook them slowly. " * 2)
        self.assertEqual(self.poner()[0], 1)
        self.assertIn("Beans", self.primero("soak beans overnight")["titulo"])

    def test_skill_quitada_desaparece(self):
        shutil.rmtree(self.skills / "cocinar")
        self.poner()
        self.assertNotIn("cocinar", {p["fuente"] for p in self.ind.buscar("rice water", ["s"])["partes"]})

    def test_un_documento_danado_no_tumba(self):
        malo = self.dir / "roto.pdf"
        malo.write_bytes(b"esto no es un pdf")
        original, fuentes.subprocess.run = fuentes.subprocess.run, lambda *a, **k: type("R", (), {"returncode": 1})()
        try:
            leidos, fallos = self.ind.sincronizar("n", [{"nombre": "roto.pdf", "descripcion": "", "archivos": [malo], "tipo": "nota"}])
        finally:
            fuentes.subprocess.run = original
        self.assertEqual(len(fallos), 1)

    def test_dos_a_la_vez(self):
        """Varios chats indexando lo mismo no duplican secciones ni chocan."""
        otro = self.dir / "b.db"
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(lambda _: Indice(otro).sincronizar("s", fuentes.skills([self.skills])), range(12)))
        self.assertEqual(Indice(otro).buscar("rice", ["s"])["miradas"], self.ind.buscar("rice", ["s"])["miradas"])
        with closing(sqlite3.connect(otro)) as c:
            self.assertEqual(*c.execute("select (select count(*) from trozos), (select sum(hasta - desde + 1) from archivos)").fetchone())


    def test_notas_con_enlaces(self):
        n = self.dir / "mis-notas"
        n.mkdir()
        (n / "enlace").symlink_to(DATOS / "notas")
        (n / "vuelta").symlink_to(n)
        self.assertEqual([f["nombre"] for f in fuentes.notas([n])], ["enlace/manual-impresora.md"])


class Aprender(Caso):
    def test_voto_sube_y_baja(self):
        q = "paint"
        r = self.ind.buscar(q, ["s"], k=3)["partes"]
        ultimo = r[-1]
        n = self.ind.anotar(q, r)
        self.ind.votar(n, 1, [len(r)])
        self.ind.votar(n, -1, [1])
        self.assertEqual(self.primero(q)["titulo"], ultimo["titulo"])
        self.assertEqual(self.ind.aprendido()[0]["titulo"], ultimo["titulo"])

    def test_voto_invalido(self):
        n = self.ind.anotar("x", self.ind.buscar("rice", ["s"], k=1)["partes"])
        for args in ((999, 1), (n, 1, [5])):
            with self.assertRaises(ValueError):
                self.ind.votar(*args)


class Traducir(Caso):
    def test_busca_con_las_dos(self):
        self.assertEqual(self.ind.buscar("zzgrano", ["s"])["partes"], [])
        self.assertEqual(self.ind.buscar("zzgrano", ["s"], traducida="rice")["partes"][0]["titulo"], self.primero("rice")["titulo"])

    def test_solo_llama_al_modelo_si_hace_falta(self):
        with mock.patch("urllib.request.urlopen", return_value=BytesIO(b'{"response": " cook rice\\nextra"}')) as pide:
            self.assertEqual(traducir.al_ingles("cook rice time", "m"), "")          # ya está en inglés
            with mock.patch.dict(os.environ, {"NIBBLIK_TRADUCTOR": ""}):
                self.assertEqual(traducir.al_ingles("¿cómo cocino arroz?"), "")      # sin modelo elegido
            pide.assert_not_called()
            self.assertEqual(traducir.al_ingles("¿cómo cocino arroz?", "m"), "cook rice")

    def test_sin_ollama_no_falla(self):
        for fallo in (ConnectionRefusedError(), TimeoutError()):
            with mock.patch("urllib.request.urlopen", side_effect=fallo):
                self.assertEqual(traducir.al_ingles("¿cómo cocino arroz?", "m"), "")


class Significado(Caso):
    def test_encuentra_sin_palabras_en_comun(self):
        """Con un `embed` de juguete: «guiso» queda cerca de la sección del arroz aunque no comparta palabras."""
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("necesita numpy")
        self.ind.embed = lambda ts: [[1.0, 0.0] if "guiso" in t or "rice" in t.lower() else [0.0, 1.0] for t in ts]
        self.assertEqual(self.primero("rice")["fuente"], "cocinar")      # con modelo pero sin indexar también busca
        self.assertEqual(self.ind.vectorizar(), self.ind.buscar("rice", ["s"])["miradas"])
        self.assertEqual(self.ind.sin_vector(), 0)
        self.assertEqual(self.primero("guiso")["fuente"], "cocinar")


class Comando(unittest.TestCase):
    def correr(self, *a):
        s = StringIO()
        with redirect_stdout(s):
            cli.main(list(a))
        return s.getvalue()

    def test_notas_y_votos(self):
        s = self.correr("partes", "cambiar", "cartucho", "--en", str(DATOS / "notas"))
        self.assertIn("manual-impresora.md:3-5", s)
        n = s.split("nibblik util ")[1].split()[0]
        self.assertEqual(self.correr("util", n, "1").strip(), "Anotado.")
        self.assertIn("cartucho", self.correr("aprendido"))

    def test_sin_decir_partes(self):
        for a in (["cambiar cartucho", "--en", str(DATOS / "notas")], ["--en", str(DATOS / "notas"), "--", "cambiar cartucho"]):
            self.assertIn("manual-impresora.md:3-5", self.correr(*a))

    def test_skill_desconocida(self):
        with self.assertRaises(SystemExit):
            self.correr("partes", "x", "-s", "no-existe", "--skills-en", str(DATOS / "skills"))

    def test_uso_en_chats(self):
        d = Path(tempfile.mkdtemp(dir=TMP))
        (d / "a.jsonl").write_text('{"x":{"type":"tool_use","name":"Skill","input":{"skill":"pintar"}}}\n')
        c, chats = uso.usadas(raices=[d])
        self.assertEqual((dict(c), chats), ({"pintar": 1}, 1))


if __name__ == "__main__":
    unittest.main()
