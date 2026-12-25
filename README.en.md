# BYFD Photocraft - Edit and Translate

[Português](README.md) | **English**

A Claude plugin that **cleans, redraws and translates manga/comics** in PhotoCraft. Claude drives the program through its local control channel, so it never touches your mouse.

## Before and after

| Before | After |
|---|---|
| ![Original page, in English](exemplos/antes.png) | ![Same page cleaned and translated into Brazilian Portuguese by the plugin](exemplos/depois.png) |

The cleanup goes on a "Limpeza" layer, a mask keeps the white inside the balloons, and the text sits on editable type layers (suggested font: Lula Borges; any other works).

## What's inside

- **Skill `limpar-e-traduzir-manga`**, which covers:
  - cleaning flat and gradient balloons, and text over the art;
  - redrawing the art under the text;
  - font, style, color and outline of the lettering;
  - translation rules for Brazilian Portuguese (PT-BR), with a glossary and a memory for each series;
  - a "clean only" mode and review in a table.
- **Skill `bruce-way`**: the BYFD way of translating bara/yaoi into PT-BR (spicy vocabulary, each character's voice, moans and ♥, onomatopoeia in Portuguese, clean spelling).
- **Skill `name-adaptation`** (optional): suggests options to adapt character names to the target language (keep, fix the spelling, translate the meaning or swap for a local name). Nothing changes until you choose.
- **Skill `font-finder`**: looks at the balloon and cover lettering and suggests a font: Lula Borges as the base for the text, similar free fonts (downloaded only with your OK) or, for covers, the installed font closest to the original title.
- **MCP server `byfd-photocraft`**, with these tools:
  - `photocraft_verificar`: checks Python, the commands of your PhotoCraft version and whether the font is installed;
  - `photocraft_analisar_qualidade`: checks the pages before cleaning (resolution, JPEG compression and blocking, gray or color) and, if they are poor, Claude **suggests** improving them;
  - `photocraft_melhorar_paginas`: improves the pages with **MangaJaNai** (2x, optional, only if you accept). Writes copies to a new folder; the original is never overwritten;
  - `photocraft_fontes`: lists installed fonts by category and renders a sample sheet to compare with the original lettering;
  - `photocraft_abrir_capitulo`: opens a chapter from a **.cbz, .zip or .pdf** file or a folder, with the pages in order;
  - `photocraft_glossario` and `photocraft_glossario_salvar`: the series **glossary** (`glossario.tsv`) and **memory** (`memoria.md`), so names and the way each character talks stay the same in every chapter. Only the terms that appear on the page are used;
  - `photocraft_amostrar_cores`: measures on the original page the balloon fill (flat or gradient), the text color, the **outline** and the letter size;
  - `photocraft_limpar_baloes`: **cleans all balloons at once**, filling each interior with the measured color or **gradient**, along the exact balloon outline. The white never crosses the border;
  - `photocraft_remover_texto_arte`: erases text **over the art** with PhotoCraft's Remove tool (or Content-Aware Fill), only around the letters and their outline;
  - `photocraft_encaixar_texto`: creates the translated text already **fitted to the balloon shape**: the largest size that fits, wider lines in the middle of oval balloons, hyphens only when needed, centered, with color and outline;
  - `photocraft_revisao`: **review in a table** (.tsv, opens in Excel): exports the translations, replaces a term everywhere and applies the corrections to the type layers;
  - `photocraft_confinar_limpeza`: adds a mask to the "Limpeza" layer that hides any white that spilled past the balloon borders (for cleanups made with rectangles);
  - `photocraft_status`, `photocraft_commands`, `photocraft_call` and `photocraft_screenshot`: direct access to the control channel and screenshots.

  The server **never saves or exports** your file: you do the saving. To allow it, set `PHOTOCRAFT_ALLOW_SAVE=1`.

## Requirements

- Windows and PhotoCraft (Aero) 0.7 or newer.
- Python 3.8 or newer.
  - The server itself uses only the standard library.
  - The `photocraft_confinar_limpeza` tool also needs **numpy, scipy and Pillow**:
    ```powershell
    python -m pip install numpy scipy pillow
    ```
- Optional, to open chapters in PDF: `python -m pip install pypdfium2`.
- Optional: the **Lula Borges** font, installed separately (see the credits below). It is not required: without it the plugin uses another comic or system font, or the one you ask for.
- Optional, to improve low-quality pages: [MangaJaNai](https://github.com/the-database/MangaJaNaiConverterGui) with its models installed and a GPU. The plugin finds `mangajanai_upscale.exe` on its own; if it doesn't, set `MANGAJANAI_EXE` to its path.

### Which Python the plugin uses

It looks in this order:
1. the `PHOTOCRAFT_PYTHON` environment variable;
2. the path saved in `%LOCALAPPDATA%\PhotoCraftControl\python.txt`, which the installer writes when you pass `-PythonPath`;
3. `py -3`;
4. `python`.

Use a Python that has numpy, scipy and Pillow installed.

## Installation

1. In Claude, open **Plugins → Add** and add this marketplace using this repository's GitHub address.
2. Install the **byfd-photocraft-edit-and-translate** plugin.
3. Download this repository (**Code → Download ZIP**) and extract it to any folder.
4. Create the shortcut that opens PhotoCraft with the control channel on. In PowerShell, inside the extracted folder:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\plugins\byfd-photocraft-edit-and-translate\setup\instalar-atalho-windows.ps1 -ExePath "C:\path\to\PhotoCraft.exe" -PythonPath "C:\path\to\python.exe"
   ```
   Installer options:
   - `-PythonPath`: the Python that has numpy, scipy and Pillow (recommended);
   - `-ReadRoot`: the folder Claude may open images from (default: `Downloads`);
   - `-Port`: the channel port (default `7878`).
5. Always open PhotoCraft through that shortcut, **PhotoCraft (Claude)**. You can pin it to the taskbar.
6. Restart the Claude app so it loads the plugin.

## How to use

Open PhotoCraft through the shortcut and ask Claude, for example:

> Open the chapter C:\...\MySeries\ch-05.cbz, clean it and translate it into PT-BR. The series folder is C:\...\MySeries.

> Just clean the open pages; I'll do the lettering myself.

> Give me the translations in a table so I can review them first.

Claude reads the series glossary and memory, and the whole chapter, before translating. It cleans each page on a "Limpeza" layer (the original layer stays untouched), erases the text over the art and creates the translated text on editable type layers, already fitted to the balloons. At the end of the chapter it saves the new terms to the glossary and a summary to the memory. You do the saving.

The first time, ask: "check whether the plugin is ready". It checks Python, the PhotoCraft version and the font.

## Found a bug or have an idea?

This project is open to contributions, in English or Portuguese:
- **Bug**: open a [bug issue](../../issues/new?template=erro.md). Say what you asked Claude, what happened and what you expected, and attach a screenshot. Include your PhotoCraft and plugin versions. Never send token files or personal data.
- **Idea or improvement**: open an [idea issue](../../issues/new?template=ideia.md). It can be a new tool, a change to the skill or a translation rule.
- **Code**: pull requests are welcome. Describe what changed and how you tested it.

## Credits

- **Lula Borges font**, created by **Lula Borges** from his own handwriting for comic balloons and released for free to the public under the Creative Commons **CC BY** license. It is the font the plugin suggests for the text. Thank you, Lula, for sharing it with everyone who makes comics! 💛
  - Page and download: https://lulaborges.blogspot.com/2009/07/fonte-lula-borges-versao-25.html
  - Version 3.0 on Zenodo: https://doi.org/10.5281/zenodo.18315501
  - The license asks for the font name in the publication, e.g. "Balloon font: Lula Borges".
- **MangaJaNai**, by the-database, used (if installed) to improve pages: https://github.com/the-database/MangaJaNaiConverterGui

## Security

- The channel listens only on `127.0.0.1`.
- The token lives in `%LOCALAPPDATA%\PhotoCraftControl`, in a folder only your user can access.
- Before sending the token, the server checks that whatever is listening on the port really is PhotoCraft.
