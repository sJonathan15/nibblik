![nibblik finds the exact section inside hundreds of skills, without reading them whole](docs/portada-en.jpg)

<p align="center"><a href="README.md">Español</a> · <b>English</b></p>

Claude Code, Codex and other agents load a **whole** skill even when they only need one table from it. With hundreds of skills
installed, that burns thousands of tokens and buries the part that matters. `nibblik` (from *nibble*, a small bite) searches inside all of
them and returns the section that answers, with file and line numbers.

![Demo: nibblik "modal animation duration" returns an 84-token table](docs/demo.gif)

## How it works

- **Everything stays on your machine.** The index is one SQLite file. No server, no account, no API.
- **It keeps itself up to date.** Each search rereads only the files that changed.
- **It flags mandatory rules.** If the skill has a "Critical rules" section or an "IMPORTANT" line elsewhere, it points to it.
- **It learns.** `nibblik util` (useful) and `nibblik no` (not useful) change the order of similar searches later.
- **Spanish or English queries.** English keywords work better, because most skills are written in English.

## Install

```bash
pipx install git+https://github.com/sJonathan15/nibblik
```

To search by meaning too (recommended for Spanish questions; the model is about 220 MB and runs on the CPU):

```bash
pipx install "nibblik[significado] @ git+https://github.com/sJonathan15/nibblik"
nibblik indexar    # once; with hundreds of skills it can take several minutes
```

If you ask in Spanish and have [Ollama](https://ollama.com), a local model can translate the question before searching:

```bash
ollama pull qwen3:4b-instruct
export NIBBLIK_TRADUCTOR=qwen3:4b-instruct    # without it, or with Ollama off, search works as usual
```

To let your agent use it on its own, copy the bundled skill:

```bash
git clone https://github.com/sJonathan15/nibblik
cp -r nibblik/habilidad/nibblik ~/.claude/skills/     # Codex: ~/.codex/skills/
```

## Use

Commands and output are in Spanish.

| Command | What it does |
| --- | --- |
| `nibblik "modal animation duration"` | searches all your skills |
| `nibblik "tracked changes" -s docx` | searches only inside one skill, or several separated by commas |
| `nibblik "replace the cartridge" --en ~/manuals` | searches your notes and documents |
| `nibblik util 12 1` | section 1 of search 12 was useful |
| `nibblik no 12` | search 12 did not help |
| `nibblik aprendido` | lists what has helped the most |
| `nibblik sin-uso` | lists skills Claude Code has not loaded in 45 days |

It reads skills from `~/.claude/skills`, the project's `.claude/skills`, Claude Code plugins and `~/.codex/skills`. Notes can be
Markdown or text; with the `documentos` extra, also PDF, Word, PowerPoint and Excel.

## How accurate it is

![493 tokens per answer instead of 8,260; exact section in 61 of 74 questions when the skill is known](docs/medicion-en.png)

Another model wrote the questions from randomly picked sections, and they were not used to tune the search. "Exact section" requires
the source section itself among the three returned, so an equally good answer from another skill counts as a miss. Whether the text
"answers the question" was judged by another model, not by a person.

| Searching all 696 skills | Exact section | Right skill |
| --- | --- | --- |
| English keywords, no meaning search (zero dependencies) | 39/74 | 49/74 |
| English keywords, with meaning search | 34/74 | 47/74 |
| Spanish question, meaning search and local translation | 30/74 | 42/74 |
| Spanish question, with meaning search | 24/74 | 36/74 |
| Spanish question, local translation only | 24/74 | 37/74 |
| Spanish question, no meaning search | 10/74 | 23/74 |

In short: if you know the skill, pass it with `-s`; if not, search in English. Meaning search and translation help with
Spanish questions; meaning search shows no clear gain in English. You can rerun this on your own skills: [`medicion/`](medicion).

## Limits

- A section may depend on something written elsewhere. The ⚠ notices help but do not catch everything.
- If the skill is a full procedure, load it whole.
- Meaning search looks at the beginning of each section (about 100 words).

## License

Code under the [MIT](LICENSE) license · made in Ecuador by [Jack-Jonathan](https://github.com/sJonathan15), a MIRAI project.

The hamster illustration (`docs/portada*.jpg` and `docs/fuente/hamster-qwen.jpg`) was generated with Qwen-Image-2.1 and is not covered
by that license: non-commercial use only. The MIRAI name and logo are not included either.
