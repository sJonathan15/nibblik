![araña: encuentra la sección exacta dentro de cientos de skills, sin leerlas enteras](docs/portada.jpg)

<p align="center">
<a href="https://github.com/sJonathan15/arana-skills/actions/workflows/pruebas.yml"><img alt="pruebas" src="https://github.com/sJonathan15/arana-skills/actions/workflows/pruebas.yml/badge.svg"></a>
<img alt="Python 3.10 o más" src="https://img.shields.io/badge/python-3.10%2B-17204d">
<img alt="Sin dependencias" src="https://img.shields.io/badge/dependencias-0-18b894">
<img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-ff5638">
</p>

<p align="center"><b>Español</b> · <a href="README.en.md">English</a></p>

Claude Code, Codex y otros agentes cargan una skill **entera** aunque solo necesiten una tabla de ella. Con cientos de skills
instaladas, eso gasta miles de tokens y lo importante se pierde entre el resto. `arana` busca dentro de todas y devuelve la
sección que responde, con archivo y líneas.

![Demostración: arana partes "modal animation duration" devuelve una tabla de 84 tokens](docs/demo.gif)

## Cómo funciona

![Preguntas algo concreto, busca en todas las secciones, devuelve solo esa parte y aprende de lo que sirvió](docs/como-funciona.png)

- **Todo queda en tu equipo.** El índice es un archivo SQLite; no hay servidor, cuenta ni API.
- **Se actualiza solo.** En cada búsqueda relee únicamente los archivos que cambiaron.
- **Avisa lo obligatorio.** Si la skill tiene un «Critical rules» o un «IMPORTANT», lo señala aunque la sección esté en otra parte.
- **Aprende.** `arana util` y `arana no` cambian el orden de las próximas búsquedas parecidas.

## Instalar

```bash
pipx install git+https://github.com/sJonathan15/arana-skills
```

Para buscar también por significado (recomendado si preguntas en español; el modelo pesa unos 220 MB y corre en el procesador):

```bash
pipx install "arana-skills[significado] @ git+https://github.com/sJonathan15/arana-skills"
arana indexar    # una sola vez; con cientos de skills puede tardar varios minutos
```

Si preguntas en español y tienes [Ollama](https://ollama.com), un modelo local puede traducir la pregunta antes de buscar:

```bash
ollama pull qwen3:4b-instruct
export ARANA_TRADUCTOR=qwen3:4b-instruct    # sin esta variable, o con Ollama apagado, busca como siempre
```

Para que tu agente la use por su cuenta, copia la skill incluida:

```bash
git clone https://github.com/sJonathan15/arana-skills
cp -r arana-skills/habilidad/buscar-en-skills ~/.claude/skills/     # en Codex: ~/.codex/skills/
```

## Usar

| Orden | Qué hace |
| --- | --- |
| `arana partes "modal animation duration"` | busca en todas tus skills |
| `arana partes "tracked changes" -s docx` | busca solo dentro de una, o de varias separadas por comas |
| `arana partes "cambiar el cartucho" --en ~/manuales` | busca en tus notas y documentos |
| `arana util 12 1` | en la búsqueda 12 sirvió la sección 1 |
| `arana no 12` | la búsqueda 12 no sirvió |
| `arana aprendido` | lista lo que más ha servido |
| `arana sin-uso` | lista las skills que Claude Code no ha cargado en 45 días |

Pregunta por una cosa concreta («duración de un modal»), no por un tema («animación»). Puedes escribir en español, pero casi todas
las skills están en inglés: **con palabras clave en inglés acierta más**, y a un agente traducirlas no le cuesta nada.

Lee skills de `~/.claude/skills`, `.claude/skills` del proyecto, plugins de Claude Code y `~/.codex/skills`. En notas lee Markdown y
texto; con el extra `documentos` también PDF, Word, PowerPoint y Excel.

## Qué tan bien acierta

![493 tokens por respuesta en vez de 8.260; sección exacta en 61 de 74 preguntas cuando se sabe la skill](docs/medicion.png)

Las preguntas las escribió otro modelo a partir de secciones tomadas al azar, y no se usaron para ajustar el buscador. «Sección
exacta» exige que entre las tres devueltas esté justo la de origen, así que cuenta como fallo una respuesta igual de buena que venga
de otra skill. Si el texto «responde la pregunta» lo juzgó otro modelo, no una persona.

| Cómo se busca en las 696 skills | Sección exacta | Skill correcta |
| --- | --- | --- |
| Palabras clave en inglés, sin significado (sin dependencias) | 39/74 | 49/74 |
| Palabras clave en inglés, con significado | 34/74 | 47/74 |
| Pregunta en español, con significado y traducción local | 30/74 | 42/74 |
| Pregunta en español, con significado | 24/74 | 36/74 |
| Pregunta en español, solo con traducción local | 24/74 | 37/74 |
| Pregunta en español, sin significado | 10/74 | 23/74 |

En resumen: si sabes la skill, dila con `-s`; si no, busca en inglés. El significado y la traducción ayudan cuando
preguntas en español; en inglés el significado no aporta de forma clara. Puedes repetir la medición con tus propias skills: [`medicion/`](medicion).

## Límites

- Una sección suelta puede depender de algo que está en otra parte. Los avisos ⚠ ayudan, pero no lo ven todo.
- Si la skill es un procedimiento completo, conviene cargarla entera.
- El significado mira el comienzo de cada sección (unas 100 palabras).

## Desarrollo

```bash
python -m unittest discover -s pruebas -p "prueba_*.py"
```

Tus búsquedas y votos se guardan solo en `~/.local/share/arana-skills/arana.db` (cambia la carpeta con `ARANA_DATOS`).

## Licencia

[MIT](LICENSE) · hecho en Ecuador por [Jack-Jonathan](https://github.com/sJonathan15), un proyecto de MIRAI.
