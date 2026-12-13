# =====================================================================
# start_backend.ps1 —— 启动 Spring Boot 后端（端口 8080）
# 依赖：_env\jdk-17.0.21+9、backend\target\ais-monitor.jar、config\local.env
# =====================================================================
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

$envFile = Join-Path $root 'config\local.env'
if (Test-Path $envFile) {
    Get-Content $envFile -Encoding UTF8 | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') {
            Set-Item -Path "env:$($matches[1])" -Value $matches[2].Trim()
        }
    }
} else {
    Write-Host "[WARN] 未找到 config\local.env，将使用环境变量中的数据库口令" -ForegroundColor Yellow
}
if (-not $env:AIS_DB_PASSWORD) {
    throw '缺少数据库口令：请在 config\local.env 中配置 AIS_DB_PASSWORD'
}

$java = Join-Path $root '_env\jdk-17.0.21+9\bin\java.exe'
$jar = Join-Path $root 'backend\target\ais-monitor.jar'
if (-not (Test-Path $java)) { throw "未找到 JDK：$java" }
if (-not (Test-Path $jar)) { throw "未找到 jar：$jar，请先执行 mvn package 或运行 scripts\build_backend.ps1" }

Write-Host "[..] 启动后端 http://127.0.0.1:8080 （Ctrl+C 停止）"
& $java -jar $jar --server.port=8080
