# BYFD Photocraft - Edit and Translate

**Português** | [English](README.en.md)

Plugin do Claude para **limpar, redesenhar e traduzir mangá/HQ** no PhotoCraft, com o Claude controlando o programa pelo canal de controle local — sem usar o seu mouse.

## Antes e depois

| Antes | Depois |
|---|---|
| ![Página original, em inglês](exemplos/antes.png) | ![Mesma página limpa e traduzida para PT-BR pelo plugin](exemplos/depois.png) |

Limpeza numa camada "Limpeza", máscara que confina o branco aos balões e texto em camadas editáveis com a fonte Lula Borges. Arte: autoria do dono deste repositório, usada com permissão só como demonstração.

## O que vem dentro

- **Skill `limpar-e-traduzir-manga`**:
  - limpeza de balão liso e em degradê;
  - redesenho da arte embaixo do texto;
  - fonte, estilo, cor e contorno do texto;
  - regras de tradução para PT-BR.
- **Servidor MCP `byfd-photocraft`**, com estas ferramentas:
  - `photocraft_status`: confere se o PhotoCraft está aberto com o canal de controle;
  - `photocraft_commands`: lista os comandos que a sua versão do PhotoCraft aceita;
  - `photocraft_call`: executa um comando no PhotoCraft;
  - `photocraft_screenshot`: tira uma captura da janela para conferir o resultado;
  - `photocraft_confinar_limpeza`: depois da limpeza, coloca uma máscara na camada "Limpeza" para que o branco **não passe da borda dos balões** (borda, pontas e arte em volta continuam como no original). Mostra antes uma prévia: azul é o interior do balão, vermelho é o que volta ao original.

  Ele **nunca salva nem exporta** o seu arquivo: quem salva é você. Para liberar, defina `PHOTOCRAFT_ALLOW_SAVE=1`.

## Requisitos

- Windows e PhotoCraft (Aero) 0.7 ou mais novo.
- Python 3.8 ou mais novo.
  - O servidor em si só usa a biblioteca padrão.
  - A ferramenta `photocraft_confinar_limpeza` precisa também de **numpy, scipy e Pillow**:
    ```powershell
    python -m pip install numpy scipy pillow
    ```
- Recomendado: a fonte **Lula Borges**, instalada à parte (ela tem licença própria e não vem no plugin).

### Qual Python o plugin usa

Ele procura nesta ordem:
1. a variável de ambiente `PHOTOCRAFT_PYTHON`;
2. o caminho gravado em `%LOCALAPPDATA%\PhotoCraftControl\python.txt`, que o instalador cria quando você passa `-PythonPath`;
3. `py -3`;
4. `python`.

Use um Python que tenha numpy, scipy e Pillow instalados.

## Instalação

1. No Claude, abra **Plugins → Adicionar** e adicione este marketplace com o endereço deste repositório no GitHub.
2. Instale o plugin **byfd-photocraft-edit-and-translate**.
3. Baixe este repositório (**Code → Download ZIP**) e extraia em qualquer pasta.
4. Crie o atalho que abre o PhotoCraft com o canal de controle. No PowerShell, dentro da pasta extraída:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\plugins\byfd-photocraft-edit-and-translate\setup\instalar-atalho-windows.ps1 -ExePath "C:\caminho\do\PhotoCraft.exe" -PythonPath "C:\caminho\do\python.exe"
   ```
   Opções do instalador:
   - `-PythonPath`: o Python com numpy, scipy e Pillow (recomendado);
   - `-ReadRoot`: a pasta de onde o Claude pode abrir imagens (padrão: `Downloads`);
   - `-Port`: a porta do canal (padrão `7878`).
5. Abra o PhotoCraft sempre por esse atalho, **PhotoCraft (Claude)**. Se quiser, fixe-o na barra de tarefas.
6. Reinicie o app do Claude para ele carregar o plugin.

## Como usar

Abra as páginas no PhotoCraft, pelo atalho, e peça ao Claude, por exemplo:

> Limpa e traduz as páginas da pasta C:\...\capitulo-1 para PT-BR.

O Claude mostra a lista de traduções antes de aplicar. Ele limpa numa cópia da camada original, chamada "Limpeza", e põe o texto em camadas de texto editáveis. No fim de cada página, confina a limpeza aos balões. Quem salva o arquivo é você.

## Encontrou um erro ou tem uma ideia?

Este projeto é aberto a contribuições. Para participar:
- **Erro**: abra uma [issue de erro](../../issues/new?template=erro.md). Diga o que você pediu ao Claude, o que aconteceu e o que esperava, e anexe uma captura de tela. Informe também as versões do PhotoCraft e do plugin. Não envie arquivos de token nem dados pessoais.
- **Ideia ou melhoria**: abra uma [issue de ideia](../../issues/new?template=ideia.md). Pode ser uma ferramenta nova, um ajuste na skill ou uma regra de tradução.
- **Código**: pull requests são bem-vindos. Descreva o que mudou e como você testou.

## Segurança

- O canal escuta só em `127.0.0.1`.
- O token fica em `%LOCALAPPDATA%\PhotoCraftControl`, numa pasta que só o seu usuário acessa.
- Antes de enviar o token, o servidor confere que quem escuta na porta é mesmo o PhotoCraft.
