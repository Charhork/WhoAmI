# -*- coding: utf-8 -*-
<# 
  WhoAmI Windows 一键安装
  用法：
    .\install.cmd                         # 交互
    .\install.cmd -Yes                    # 全程默认同意
    .\install.cmd -PortablePython         # 强制使用便携 Python
    .\install.cmd -SkipOpenCode           # 不处理 OpenCode
#>
param(
  [switch]$Yes,
  [switch]$PortablePython,
  [switch]$SkipOpenCode,
  [switch]$NoPath
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))
Set-Location $Root
$Runtime = Join-Path $Root "runtime"
New-Item -ItemType Directory -Force -Path $Runtime | Out-Null

function Step($m) { Write-Host ""; Write-Host "== $m" -ForegroundColor Cyan }
function Ok($m) { Write-Host "  [ok] $m" -ForegroundColor Green }
function Warn($m) { Write-Host "  [!]  $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host "  [x]  $m" -ForegroundColor Red }

function Ask($q) {
  if ($Yes) { return $true }
  $a = Read-Host "$q [Y/n]"
  return ($a -eq "" -or $a -match '^[Yy]')
}

function Add-UserPath($dir) {
  if ($NoPath) { Warn "已跳过修改 PATH（-NoPath）"; return }
  $cur = [Environment]::GetEnvironmentVariable("Path", "User")
  if (-not $cur) { $cur = "" }
  $parts = $cur -split ';' | Where-Object { $_ -and $_.Trim() }
  if ($parts -contains $dir) { return }
  $new = (($parts + $dir) -join ';')
  [Environment]::SetEnvironmentVariable("Path", $new, "User")
  $env:Path = "$env:Path;$dir"
  Ok "已把 $dir 加入用户 PATH（新开的终端生效）"
}

function Test-Python($exe) {
  try {
    $v = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if (-not $v) { return $null }
    $major, $minor = $v.Split('.')
    if ([int]$major -gt 3 -or ([int]$major -eq 3 -and [int]$minor -ge 9)) { return $exe }
  } catch { }
  return $null
}

function Find-SystemPython {
  foreach ($cand in @("python", "python3", "py")) {
    $cmd = Get-Command $cand -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    if ($cand -eq "py") {
      try {
        $v = & py -3 -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($v) { return @{ Args = @("py", "-3"); Version = $v } }
      } catch { }
      continue
    }
    if (Test-Python $cmd.Source) {
      return @{ Args = @($cmd.Source); Version = (& $cmd.Source -c "import sys; print('%d.%d' % sys.version_info[:2])") }
    }
  }
  return $null
}

function Install-PortablePython {
  $url = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
  $zip = Join-Path $Runtime "python-embed.zip"
  $dest = Join-Path $Runtime "python"
  Step "下载便携 Python 3.11（约 11MB）"
  Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
  if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
  Expand-Archive -Path $zip -DestinationPath $dest -Force
  # 让嵌入式 Python 能找到 site-packages
  $pth = Get-ChildItem $dest -Filter "python*._pth" | Select-Object -First 1
  if ($pth) {
    $content = Get-Content $pth.FullName
    $content = $content -replace '^#\s*import site', 'import site'
    if (-not ($content -match 'Lib\\site-packages')) { $content += "Lib\site-packages" }
    Set-Content -Path $pth.FullName -Value $content -Encoding ASCII
  }
  Step "安装 pip"
  $getpip = Join-Path $Runtime "get-pip.py"
  Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $getpip -UseBasicParsing
  & (Join-Path $dest "python.exe") $getpip | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "pip 安装失败" }
  Add-UserPath $dest
  Ok "便携 Python 已就绪：$dest"
  return @{ Args = @((Join-Path $dest "python.exe")); Version = "3.11" }
}

function Invoke-Py($py, [string[]]$rest) {
  $exe = $py[0]
  $pre = @()
  if ($py.Length -gt 1) { $pre = $py[1..($py.Length - 1)] }
  & $exe @pre @rest
}

function Ensure-Deps($pyArgs) {
  Step "安装依赖（requirements.txt）"
  Invoke-Py $pyArgs @("-m", "pip", "install", "--upgrade", "pip") | Out-Null
  Invoke-Py $pyArgs @("-m", "pip", "install", "-r", (Join-Path $Root "requirements.txt"))
  if ($LASTEXITCODE -ne 0) { throw "依赖安装失败，请检查网络后重试" }
  Ok "依赖已安装"
}

function Run-Setup($pyArgs) {
  Step "初始化文件夹"
  Invoke-Py $pyArgs @((Join-Path $Root "99-meta\tools\setup.py"))
}

function Setup-OpenCode {
  $cmd = Get-Command opencode -ErrorAction SilentlyContinue
  if ($cmd) { Ok "已检测到 OpenCode：$($cmd.Source)"; return }
  if ($SkipOpenCode) { Warn "已跳过 OpenCode"; return }
  Step "OpenCode（AI 终端）"
  Warn "没有检测到 OpenCode CLI。它是可选的 AI 软件；也可以使用 Codex 等能访问本地文件夹的 AI 软件。"
  Write-Host "  官方下载：https://opencode.ai/docs/"
  Write-Host "  也可以装桌面版：https://opencode.ai/update/api/latest/desktop/opencode/opencode-desktop-win-x64.exe"
  if (-not (Ask "现在下载官方 Windows CLI（约 30MB）到本目录吗？")) { return }
  $zip = Join-Path $Runtime "opencode.zip"
  $dest = Join-Path $Runtime "opencode"
  Invoke-WebRequest -Uri "https://opencode.ai/update/api/latest/cli/opencode/opencode-windows-x64.zip" -OutFile $zip -UseBasicParsing
  if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
  Expand-Archive -Path $zip -DestinationPath $dest -Force
  $exe = Get-ChildItem $dest -Recurse -Filter "opencode.exe" | Select-Object -First 1
  if (-not $exe) { throw "下载包里没有 opencode.exe" }
  Add-UserPath $exe.DirectoryName
  Ok "OpenCode 已就绪：$($exe.FullName)"
}

Step "WhoAmI 一键安装"
Write-Host "  目录：$Root"

Step "检查 Python"
$py = $null
$runtimeExe = Join-Path $Runtime "python\python.exe"
if ((-not $PortablePython) -and (Test-Path $runtimeExe)) {
  $py = @{ Args = @($runtimeExe); Version = "3.11（本目录）" }
  Ok "使用本目录的便携 Python（$runtimeExe）"
}
if (-not $py -and -not $PortablePython) {
  $found = Find-SystemPython
  if ($found) {
    $py = $found
    Ok "使用系统 Python $($found.Version)"
  }
}
if (-not $py) {
  if ($PortablePython -or (Ask "没有找到 Python 3.9+。现在下载便携版（约 11MB）吗？")) {
    $py = Install-PortablePython
  } else {
    Fail "需要 Python 3.9+ 才能继续。安装后重新运行 install.cmd。"
    exit 1
  }
}

Ensure-Deps $py.Args
Run-Setup $py.Args
Setup-OpenCode

Step "完成"
Write-Host "  1. 在 Codex、OpenCode 等 AI 软件中打开此文件夹，并配置模型和文件访问权限。"
Write-Host "     「打开 WhoAmI.cmd」只用于启动 OpenCode。"
Write-Host "  2. 在聊天框输入：请先阅读 AGENTS.md 和 99-meta/rules/first-run.md，帮我首次建档。"
Write-Host "  3. 想先体验一下就运行：python 99-meta/tools/demo.py"
Write-Host ""
Write-Host "  个人档案请勿推到公开仓库；远程模型可能接收提交给它的内容。详见 99-meta/rules/privacy.md"
