# WhoAmI Windows installer: use a project-local virtual environment.
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))
Set-Location $Root

function Find-Python {
  foreach ($candidate in @('python', 'python3', 'py')) {
    $command = Get-Command $candidate -ErrorAction SilentlyContinue
    if (-not $command) { continue }
    $prefix = @()
    if ($candidate -eq 'py') { $prefix = @('-3') }
    try {
      & $command.Source @prefix -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>$null
      if ($LASTEXITCODE -eq 0) { return @{ Exe = $command.Source; Prefix = $prefix } }
    } catch { }
  }
  return $null
}

try {
  $venvPython = Join-Path $Root '.venv\Scripts\python.exe'
  if (-not (Test-Path -LiteralPath $venvPython)) {
    $python = Find-Python
    if (-not $python) { throw '需要 Python 3.9 或更新版本。请先安装 Python，并确保 python 或 py 命令可用。' }
    Write-Host '正在创建项目内的 Python 虚拟环境...'
    & $python.Exe @($python.Prefix) -m venv (Join-Path $Root '.venv')
    if ($LASTEXITCODE -ne 0) { throw '创建虚拟环境失败，请检查 Python 安装后重试。' }
  }

  & $venvPython -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'
  if ($LASTEXITCODE -ne 0) { throw '项目虚拟环境需要 Python 3.9 或更新版本，请检查 .venv。' }
  Write-Host '正在安装项目依赖（需要联网）...'
  & $venvPython -m pip install -r (Join-Path $Root 'requirements.txt')
  if ($LASTEXITCODE -ne 0) { throw '依赖安装失败，请检查网络和 Python 环境后重试。' }

  Write-Host '正在初始化目录...'
  & $venvPython (Join-Path $Root 'system\tools\setup.py')
  if ($LASTEXITCODE -ne 0) { throw '初始化失败，请查看上面的提示。' }
  Write-Host '安装完成。以后运行 Python 工具可使用 .venv\Scripts\python.exe。'
} catch {
  Write-Error $_
  exit 1
}
