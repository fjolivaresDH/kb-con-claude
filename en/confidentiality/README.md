# Confidentiality control for Claude Code

> **Important: the list of terms is confidential in itself.** It contains exactly what must not get out.
> It is not shared, not emailed, not uploaded to a repository and not pasted into a chat. This package
> only includes an example list with made-up data.

## What it is

A small program that **watches what Claude Code writes** in the folders you choose (by default, `deliverables/`,
where you keep the documents that are going to be shown or sent to others). It compares the text with **your list of
reserved terms**: a project that cannot be named, a client that has not given permission, an amount.

- If something appears that **must never get out**, it **blocks**: the file is not written and Claude tells you what to remove.
- If something appears that **depends on who receives it** (an amount, for example), it **warns**: the file is written,
  but it is flagged.
- What a list cannot see (a reserved topic told without naming it) is checked by a Claude **reviewer agent**,
  which only warns and never writes.

## What it is not

- **It is not a guarantee.** A list only detects what you wrote in it. If something is said in other words, it does not see it.
- **It does not protect email, or what you write by hand in Word or Outlook.** It only sees what is done with Claude Code.
  In a company, that is the job of the data protection tools for email and documents *(for example, Microsoft Purview)*.
- **It does not replace a person's judgement.** Before sending something important, the person accountable for it reads it.

## What this package contains

| File | What for |
|---|---|
| [`confidencialidad.py`](../../confidencialidad/confidencialidad.py) | The program *(shared with the Spanish version; its messages are in Spanish)* |
| `confidentiality.example.json` | Example list, with an explanation of each section |
| `agents/confidentiality-reviewer.md` | The reviewer agent |
| `agents/confidentiality-topics.template.md` | Template of the reserved topics the agent reads |
| `settings.example.json` | The configuration of the automatic checks |
| [`pruebas/probar.py`](../../confidencialidad/pruebas/probar.py) | Checks that everything works, with made-up data *(shared with the Spanish version)* |
| `.gitignore` | Stops your list and your state from being uploaded |

## How to install it (step by step)

You need **Python 3** (on Windows, installed from python.org with the "Add to PATH" option and the `py` launcher).
To also check Word, Excel, PowerPoint and PDF: `py -m pip install python-docx python-pptx openpyxl pypdf`.

1. **Copy the program:** `confidencialidad.py` goes into a `_tools/` folder at the root of your project.
2. **Create your list:** copy `confidentiality.example.json` to `.claude/confidencialidad.json` (inside your project) and
   edit it (next section). You can change the location with the `CONFIDENCIALIDAD_LISTA` environment variable. The keys of
   the list (`vigilar`, `grupos`, `nivel`, `bloquear`, `avisar`…) stay in Spanish: they are what the program reads.
3. **Copy the agent:** `agents/confidentiality-reviewer.md` goes into `.claude/agents/`.
4. **Write your reserved topics:** copy `agents/confidentiality-topics.template.md` to
   `.claude/confidentiality-topics.md` and fill it in. It is as confidential as the list.
5. **Turn on the automatic checks:** open `settings.example.json` and copy the `hooks` section to
   `.claude/settings.json` (shared with the team) or to `.claude/settings.local.json` (only your computer).
   On a Mac, change `py` to `python3`. A *hook* is a command that Claude Code runs on its own before or after writing a file.
6. **Add the `.gitignore`:** merge its content with your project's if you use git.
7. **Check that it works:** `py pruebas/probar.py` (from the `confidencialidad/` folder of the kit) must end with "todas las pruebas pasan".
   Then, in your project, `py _tools/confidencialidad.py barrer` checks what is already in the watched folders.

Claude Code reads the hooks when it starts: **close and reopen the session** after changing the configuration.

## How to write your list and who should maintain it

- **One person maintains it**, someone who knows what is reserved and why *(whoever runs the business or the area; in a company,
  with support from technology, but it is not decided by technology alone)*. Everyone else asks them for changes; nobody copies or edits it on their own.
- Each **group** is a reserved topic: a short name (`id`), `bloquear` (block) or `avisar` (warn), a **reason** shown to whoever
  writes, and the **patterns** that detect it. For a name, just write it; `\s` means "a space" and `\b`, "word boundary".
- Put under **bloquear** what must never get out; under **avisar**, what depends on who receives it.
- Include **every way** of naming the same thing: acronyms, long name, internal code.
- **Test every change:** `py _tools/confidencialidad.py revisar <file>`.
- Exceptions go in `permitidos`, **with a reason and a date**, and only the person who maintains the list decides them.
- Review it from time to time: what is no longer reserved is removed, what is new is added.

## What to do when it blocks

1. Read the message: it says which term, in which sentence and why.
2. **Remove it or tell it without naming it** and ask Claude to write the file again.
3. If you think that **it can go** in that file (for example, the document is for the client itself), **do not skip it**:
   ask the person who maintains the list to note it under `permitidos`, with a reason and a date.
4. Before **sending something important**, ask Claude to run it through the agent: `@confidentiality-reviewer`, telling it
   the path of the file and **who it is for**.

## Limits

- **It only protects what is done with Claude Code**, and only in the watched folders.
- For **email, Word and files outside Claude Code**, the protection is something else *(in a company, for example, Microsoft Purview)*. This control
  is a complement, not a replacement.
- It does not detect what is reserved when told in other words (that is what the agent is for, and it is not infallible either).
- If the list is missing or badly written, the program fails: **better to fail than to let things through silently**. Tell the person who maintains the list.

**One last time, because it matters: the list and the reserved topics file are not shared, not uploaded and not quoted in any chat.**
