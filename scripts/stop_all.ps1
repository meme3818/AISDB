# =====================================================================
# stop_all.ps1 —— 停止后端、前端与 MySQL
# =====================================================================
function Stop-ByPort([int]$port, [string]$name) {
    $lines = netstat -ano | Select-String ":$port\s" | Select-String 'LISTENING'
    $pids = @()
    foreach ($line in $lines) {
        $parts = ($line.ToString().Trim() -split '\s+')
        $procId = $parts[-1]
        if ($procId -match '^\d+$') { $pids += [int]$procId }
    }
    $pids = $pids | Select-Object -Unique
    if ($pids.Count -eq 0) {
        Write-Host "[--] $name 未在运行"
        return
    }
    foreach ($procId in $pids) {
        Write-Host "[..] 停止 $name（PID $procId）"
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
}

Stop-ByPort 5173 '前端 Vite'
Stop-ByPort 8080 '后端 Spring Boot'

Get-Process mysqld -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "[..] 停止 MySQL（PID $($_.Id)）"
    Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
}
Write-Host '[OK] 已停止'
