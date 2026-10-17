# NEW installations only. Does not alter global Python, drivers, or an existing venv.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if ((Get-Location).Path -ne $projectRoot) { throw 'Run from the independent project root' }
if (Test-Path -LiteralPath '.venv') { throw 'Existing environment preserved; setup is not a repair command' }
$env:UV_CACHE_DIR = Join-Path $projectRoot '.runtime/cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $projectRoot '.runtime/python'
$env:UV_PYTHON_BIN_DIR = Join-Path $projectRoot '.runtime/bin'
$env:UV_LINK_MODE = 'copy'
$env:UV_NO_CONFIG = '1'
$env:PYTHONHOME = ''
$env:PYTHONPATH = ''
$env:TEMP = Join-Path $projectRoot '.runtime/temp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
New-Item -ItemType Directory -Path '.runtime/uv' -Force | Out-Null
if (!(Test-Path -LiteralPath '.runtime/uv/uv.exe')) {
    if (Test-Path -LiteralPath '.runtime/uv-bootstrap.zip') { throw 'Existing bootstrap archive preserved' }
    Invoke-WebRequest 'https://github.com/astral-sh/uv/releases/download/0.13.0/uv-x86_64-pc-windows-msvc.zip' -OutFile '.runtime/uv-bootstrap.zip'
    Expand-Archive -LiteralPath '.runtime/uv-bootstrap.zip' -DestinationPath '.runtime/uv'
}
& '.runtime/uv/uv.exe' python install 3.11.17 --no-bin
if ($LASTEXITCODE -ne 0) { throw 'Local Python install failed' }
$interpreter = Join-Path $projectRoot '.runtime/python/cpython-3.11.17-windows-x86_64-none/python.exe'
& '.runtime/uv/uv.exe' venv --python $interpreter .venv
if ($LASTEXITCODE -ne 0) { throw 'Local venv creation failed' }
& '.runtime/uv/uv.exe' pip install --python .venv/Scripts/python.exe --link-mode copy torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu126
if ($LASTEXITCODE -ne 0) { throw 'PyTorch install failed' }
& '.runtime/uv/uv.exe' pip install --python .venv/Scripts/python.exe --link-mode copy -r requirements.lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Locked dependency install failed' }
& '.runtime/uv/uv.exe' --offline pip check --python .venv/Scripts/python.exe
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
foreach ($directory in @('datasets/raw','datasets/staging','datasets/processed','models','experiments','reports')) {
    New-Item -ItemType Directory -Path $directory -Force | Out-Null
}
$policy = Join-Path $projectRoot '.isolation/preserved-files.json'
$stream = [IO.File]::Open($policy,[IO.FileMode]::CreateNew)
try {
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes('["configs/train.yaml","configs/data.yaml"]')
    $stream.Write($bytes,0,$bytes.Length)
} finally { $stream.Dispose() }
$guard = Join-Path $projectRoot '.venv/Lib/site-packages/sitecustomize.py'
& '.venv/Scripts/python.exe' -B '.isolation/portable/initialize_settings.py'
if ($LASTEXITCODE -ne 0) { throw 'Fresh runtime settings initialization failed' }
[IO.File]::Copy((Join-Path $PSScriptRoot 'sitecustomize.py'),$guard,$false)
& '.venv/Scripts/python.exe' -B '.isolation/portable/check_lock.py'
if ($LASTEXITCODE -ne 0) { throw 'Isolated runtime verification failed' }
Write-Output 'New local environment ready. Dataset/model downloads remain explicit; runtime network is disabled.'
