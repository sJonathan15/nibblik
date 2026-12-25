---
name: buscar-en-skills
description: Finds the exact section inside the installed skills or the user's notes with the `arana` command, instead of loading whole files. Use before loading a long skill, when you only need one fact, value or recipe from it, or when you do not know which skill covers a topic. Encuentra la sección exacta de una skill sin leerla entera.
---
# Buscar en skills

1. Run `arana partes "<what you need>"`. Ask for one concrete thing ("modal animation duration"), not a topic ("animation").
   Skills are mostly written in English: write 4 to 8 English keywords even if the user speaks another language.
2. Add `-s skill1,skill2` to look only inside those skills, `-n 5` for more sections, `--en <folder>` to search notes and manuals.
3. Use the text it returns. If it says `[…cortado]`, read only those lines of that file.
4. Lines starting with `⚠` point to rules of that skill that still apply. Read them before acting on the section.
5. Afterwards run `arana util <search> <n>` for the section that helped, or `arana no <search>` if none did. That is how it learns.

Load the whole skill only when it is a procedure to follow from start to finish, when it ships scripts to run, when the user
names it, or after two searches that did not help.
