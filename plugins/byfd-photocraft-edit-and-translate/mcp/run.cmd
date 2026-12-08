@echo off
rem Inicia o servidor MCP com o primeiro Python encontrado:
rem 1) variavel PHOTOCRAFT_PYTHON  2) caminho em %LOCALAPPDATA%\PhotoCraftControl\python.txt  3) py -3  4) python
setlocal
set "PY=%PHOTOCRAFT_PYTHON%"
if not defined PY if exist "%LOCALAPPDATA%\PhotoCraftControl\python.txt" set /p PY=<"%LOCALAPPDATA%\PhotoCraftControl\python.txt"
if defined PY (
  "%PY%" -I "%~dp0photocraft_mcp.py"
  exit /b %errorlevel%
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -I "%~dp0photocraft_mcp.py"
  exit /b %errorlevel%
)
python -I "%~dp0photocraft_mcp.py"
