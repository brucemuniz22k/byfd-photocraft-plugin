<#
  BYFD Photocraft - Edit and Translate: cria o atalho "PhotoCraft (Claude)" que abre o PhotoCraft
  com o canal de controle ligado, para o Claude editar sem usar o seu mouse.

  Uso (PowerShell):
    powershell -ExecutionPolicy Bypass -File .\instalar-atalho-windows.ps1 -ExePath "C:\caminho\PhotoCraft.exe"
  Opcional: -ReadRoot <pasta de onde o Claude pode abrir imagens> (padrão: sua pasta Downloads)
            -Port <porta> (padrão 7878)
#>
param(
  [Parameter(Mandatory = $true)][string]$ExePath,
  [string]$ReadRoot = (Join-Path $env:USERPROFILE 'Downloads'),
  [int]$Port = 7878,
  [string]$PythonPath = ''
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $ExePath)) { throw "Executável não encontrado: $ExePath" }
$ExePath = (Resolve-Path $ExePath).Path
$ReadRoot = (Resolve-Path $ReadRoot).Path

$base = Join-Path $env:LOCALAPPDATA 'PhotoCraftControl'
$out = Join-Path $base 'out'
New-Item -ItemType Directory -Force $base, $out | Out-Null

# Pasta só acessível pelo seu usuário (o token fica aqui)
icacls $base /inheritance:r /grant:r "$($env:USERNAME):(OI)(CI)F" "SYSTEM:(OI)(CI)F" | Out-Null

$token = Join-Path $base 'control.token'
$log = Join-Path $base 'launch.log'
$vbs = Join-Path $base 'abrir-photocraft.vbs'
$vbsText = @"
' Abre o PhotoCraft com o canal de controle local (porta $Port), sem janela de console.
Set sh = CreateObject("WScript.Shell")
q = Chr(34)
cmd = "cmd /c " & q & q & "$ExePath" & q & " --control $Port --control-token-file " & q & "$token" & q & _
      " --automation-read-root " & q & "$ReadRoot" & q & _
      " --automation-write-root " & q & "$out" & q & " 2>> " & q & "$log" & q & q
sh.Run cmd, 0, False
"@
Set-Content -Path $vbs -Value $vbsText -Encoding ASCII

if ($PythonPath) {
  if (-not (Test-Path $PythonPath)) { throw "Python não encontrado: $PythonPath" }
  Set-Content -Path (Join-Path $base 'python.txt') -Value (Resolve-Path $PythonPath).Path -Encoding ASCII -NoNewline
}

$ws = New-Object -ComObject WScript.Shell
$targets = @(
  (Join-Path ([Environment]::GetFolderPath('Programs')) 'PhotoCraft (Claude).lnk'),
  (Join-Path ([Environment]::GetFolderPath('Desktop')) 'PhotoCraft (Claude).lnk')
)
foreach ($t in $targets) {
  $s = $ws.CreateShortcut($t)
  $s.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'
  $s.Arguments = """$vbs"""
  $s.IconLocation = "$ExePath,0"
  $s.WorkingDirectory = Split-Path $ExePath
  $s.Save()
  Write-Output "Atalho criado: $t"
}
Write-Output "Pronto. Abra o PhotoCraft por esse atalho (pode fixar na barra de tarefas)."
Write-Output "Canal de controle: 127.0.0.1:$Port  |  token: $token  |  imagens liberadas em: $ReadRoot"
