$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
if (Test-Path '.venv') { throw 'Existing environment preserved. Use documented installation commands to inspect or repair.' }
$env:UV_PYTHON_INSTALL_DIR = "$projectRoot\.runtime\python"
$env:UV_CACHE_DIR = "$projectRoot\.runtime\cache"
New-Item -ItemType Directory -Path '.runtime' -Force | Out-Null
if (!(Test-Path '.runtime/uv/uv.exe')) {
    if (Test-Path '.runtime/uv.zip') { throw 'Existing archive preserved; inspect before retry.' }
    Invoke-WebRequest 'https://github.com/astral-sh/uv/releases/download/0.13.0/uv-x86_64-pc-windows-msvc.zip' -OutFile '.runtime/uv.zip'
    Expand-Archive -LiteralPath '.runtime/uv.zip' -DestinationPath '.runtime/uv'
}
& '.runtime/uv/uv.exe' python install 3.11.17 --no-bin
if ($LASTEXITCODE -ne 0) { throw 'Python installation failed' }
& '.runtime/uv/uv.exe' venv --python 3.11.17 .venv
if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
& '.runtime/uv/uv.exe' pip install --python .venv/Scripts/python.exe torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu126
if ($LASTEXITCODE -ne 0) { throw 'PyTorch installation failed' }
$dependencyFile = if (Test-Path requirements.lock.txt) { 'requirements.lock.txt' } else { 'requirements.txt' }
& '.runtime/uv/uv.exe' pip install --python .venv/Scripts/python.exe -r $dependencyFile
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
