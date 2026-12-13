# =====================================================================
# start_frontend.ps1 —— 启动 Vue 前端开发服务器（端口 5173）
# =====================================================================
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$fe = Join-Path $root 'frontend'

if (-not (Test-Path (Join-Path $fe 'node_modules'))) {
    throw '前端依赖未安装：请先在 frontend 目录执行 npm install'
}

Set-Location $fe
Write-Host "[..] 启动前端 http://127.0.0.1:5173 （Ctrl+C 停止）"
npm run dev
