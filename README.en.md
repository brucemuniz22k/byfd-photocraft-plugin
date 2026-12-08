# BYFD Photocraft - Edit and Translate

[Português](README.md) | **English**

A Claude plugin that **cleans, redraws and translates manga/comics** in PhotoCraft. Claude drives the program through its local control channel, so it never touches your mouse.

## Before and after

| Before | After |
|---|---|
| ![Original page, in English](exemplos/antes.png) | ![Same page cleaned and translated into Brazilian Portuguese by the plugin](exemplos/depois.png) |

The cleanup goes on a "Limpeza" layer, a mask keeps the white inside the balloons, and the text sits on editable type layers in the Lula Borges font. Art by the owner of this repository, used with permission as a demo only.

## What's inside

- **Skill `limpar-e-traduzir-manga`**, which covers:
  - cleaning flat and gradient balloons;
  - redrawing the art under the text;
  - font, style, color and outline of the lettering;
  - translation rules for Brazilian Portuguese (PT-BR).
- **MCP server `byfd-photocraft`**, with these tools:
  - `photocraft_status`: checks that PhotoCraft is open with the control channel on;
  - `photocraft_commands`: lists the commands your PhotoCraft version accepts;
  - `photocraft_call`: runs a command in PhotoCraft;
  - `photocraft_screenshot`: captures the window to check the result;
  - `photocraft_confinar_limpeza`: after cleaning, adds a mask to the "Limpeza" layer so the white **never spills past the balloon border**. The border, the tails and the art around them stay as in the original. It first shows a preview: blue is the balloon interior, red is what goes back to the original.

  The server **never saves or exports** your file: you do the saving. To allow it, set `PHOTOCRAFT_ALLOW_SAVE=1`.

> The skill and its instructions are written in Portuguese, and its translation rules target PT-BR. Claude still follows them when you talk to it in English. To translate into another language, just say so in your request.

## Requirements

- Windows and PhotoCraft (Aero) 0.7 or newer.
- Python 3.8 or newer.
  - The server itself uses only the standard library.
  - The `photocraft_confinar_limpeza` tool also needs **numpy, scipy and Pillow**:
    ```powershell
    python -m pip install numpy scipy pillow
    ```
- Recommended: the **Lula Borges** font, installed separately (it has its own license and is not bundled).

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

Open your pages in PhotoCraft through the shortcut, then ask Claude something like:

> Clean and translate the pages in C:\...\chapter-1 into Brazilian Portuguese.

Claude shows you the list of translations before applying them. It cleans on a copy of the original layer, named "Limpeza", and puts the text on editable type layers. At the end of each page, it confines the cleanup to the balloons. You do the saving.

## Found a bug or have an idea?

This project is open to contributions, in English or Portuguese:
- **Bug**: open a [bug issue](../../issues/new?template=erro.md). Say what you asked Claude, what happened and what you expected, and attach a screenshot. Include your PhotoCraft and plugin versions. Never send token files or personal data.
- **Idea or improvement**: open an [idea issue](../../issues/new?template=ideia.md). It can be a new tool, a change to the skill or a translation rule.
- **Code**: pull requests are welcome. Describe what changed and how you tested it.

## Security

- The channel listens only on `127.0.0.1`.
- The token lives in `%LOCALAPPDATA%\PhotoCraftControl`, in a folder only your user can access.
- Before sending the token, the server checks that whatever is listening on the port really is PhotoCraft.
