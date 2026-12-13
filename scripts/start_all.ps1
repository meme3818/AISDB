# =====================================================================
# start_all.ps1 —— 一键启动 MySQL、后端、前端并打开浏览器
# =====================================================================
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

Write-Host '============================================='
Write-Host ' AIS 船舶轨迹动态监管与港口查询系统 - 启动'
Write-Host '============================================='

& (Join-Path $PSScriptRoot 'start_mysql.ps1')

Write-Host '[..] 新窗口启动后端 ...'
Start-Process -FilePath 'powershell.exe' -ArgumentList '-NoExit', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSScriptRoot\start_backend.ps1`""

Write-Host '[..] 新窗口启动前端 ...'
Start-Process -FilePath 'powershell.exe' -ArgumentList '-NoExit', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSScriptRoot\start_frontend.ps1`""

Write-Host '[..] 等待后端就绪 ...'
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 1000
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8080/api/stats/overview' -UseBasicParsing -TimeoutSec 3
        if ($r.StatusCode -eq 200) { $ready = $true; break }
    } catch { }
}
if ($ready) { Write-Host '[OK] 后端已就绪' } else { Write-Host '[WARN] 后端尚未就绪，请查看后端窗口日志' -ForegroundColor Yellow }

Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:5173/#/dashboard'
Write-Host ''
Write-Host '浏览器已打开： http://127.0.0.1:5173/#/dashboard'
Write-Host '关闭系统：在各窗口按 Ctrl+C，或运行 scripts\stop_all.ps1'
