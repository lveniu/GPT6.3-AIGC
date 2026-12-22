param([string]$Python = 'python', [string]$Output = (Split-Path $PSScriptRoot -Parent))
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & npm.cmd run build
    if ($LASTEXITCODE) { throw '前端构建失败' }
    $build = Join-Path ([IO.Path]::GetTempPath()) 'trendlens-pyinstaller'
    & $Python -m PyInstaller --noconfirm --onefile --windowed --name '趋势透镜' `
        --specpath $build --workpath "$build\work" --distpath $Output `
        --icon "$PSScriptRoot\lens.ico" --add-data "$PSScriptRoot\static;static" `
        --add-data "$PSScriptRoot\samples;samples" --hidden-import _duckdb `
        --hidden-import defusedxml.ElementTree "$PSScriptRoot\main.py"
    if ($LASTEXITCODE) { throw '程序打包失败' }
} finally {
    Pop-Location
}
