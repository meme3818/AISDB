# =====================================================================
# start_mysql.ps1 —— 启动本地 MySQL 8.0（端口 3307）
# 说明：MySQL 引擎安装在 C:\AISDB\mysql，数据目录为 C:\AISDB\data
#       （MySQL 无法解析含中文的 basedir，因此引擎放在纯英文路径）
# =====================================================================
$ErrorActionPreference = 'Stop'

$mysqlHome = 'C:\AISDB\mysql'
$dataDir = 'C:\AISDB\data'
$port = 3307

function Test-Port([int]$p) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect('127.0.0.1', $p, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne(800)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

if (-not (Test-Path "$mysqlHome\bin\mysqld.exe")) {
    throw "未找到 MySQL：$mysqlHome\bin\mysqld.exe。请确认 C:\AISDB 是否完整。"
}
if (-not (Test-Path "$dataDir\mysql")) {
    throw "未找到数据目录：$dataDir。初始化步骤见《运行与截图指导》附录。"
}
if (-not (Test-Path "$dataDir\tmp")) {
    New-Item -ItemType Directory -Force "$dataDir\tmp" | Out-Null
}

if (Test-Port $port) {
    Write-Host "[OK] MySQL 已在 $port 端口运行，无需重复启动。"
    exit 0
}

$args = @(
    '--no-defaults',
    "--basedir=$mysqlHome",
    "--datadir=$dataDir",
    "--tmpdir=$dataDir\tmp",
    "--port=$port",
    '--character-set-server=utf8mb4',
    '--collation-server=utf8mb4_0900_ai_ci',
    '--local-infile=1',
    '--max_allowed_packet=64M',
    '--innodb-buffer-pool-size=512M',
    '--log-bin-trust-function-creators=1',
    "--log-error=$dataDir\error.log"
)
Start-Process -FilePath "$mysqlHome\bin\mysqld.exe" -ArgumentList $args -WorkingDirectory $mysqlHome -WindowStyle Hidden
Write-Host "[..] 正在启动 MySQL ..."

for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Port $port) {
        Write-Host "[OK] MySQL 已启动：127.0.0.1:$port（数据目录 $dataDir）"
        exit 0
    }
}
Write-Host "[ERR] MySQL 启动失败，请查看 $dataDir\error.log" -ForegroundColor Red
exit 1
