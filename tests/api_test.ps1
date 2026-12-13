# =====================================================================
# api_test.ps1 —— 接口功能测试脚本（中期验收用）
# 用法： powershell -ExecutionPolicy Bypass -File tests\api_test.ps1
# 依赖： 后端已启动在 http://127.0.0.1:8080
# =====================================================================
$ErrorActionPreference = 'Continue'
$base = 'http://127.0.0.1:8080/api'
$results = @()

function Invoke-Test {
    param([string]$Id, [string]$Name, [string]$Method, [string]$Path, $Body, [int]$Expect)
    $uri = "$base$Path"
    $code = -1
    $text = ''
    try {
        $params = @{
            Uri             = $uri
            Method          = $Method
            TimeoutSec      = 20
            UseBasicParsing = $true
        }
        if ($null -ne $Body) {
            $params.ContentType = 'application/json; charset=utf-8'
            $params.Body = ($Body | ConvertTo-Json -Depth 5)
        }
        $resp = Invoke-WebRequest @params
        $code = [int]$resp.StatusCode
        $text = $resp.Content
    } catch {
        if ($_.Exception.Response) {
            $code = [int]$_.Exception.Response.StatusCode
            $text = $_.ErrorDetails.Message
            if (-not $text) {
                try {
                    $stream = $_.Exception.Response.GetResponseStream()
                    $reader = New-Object System.IO.StreamReader($stream)
                    $text = $reader.ReadToEnd()
                } catch { $text = '' }
            }
        } else {
            $code = -1
            $text = $_.Exception.Message
        }
    }
    $msg = ''
    try { $msg = ($text | ConvertFrom-Json).message } catch { $msg = $text }
    $pass = if ($Expect -eq 0) { $code -ge 200 -and $code -lt 300 } else { $code -eq $Expect }
    $script:results += [pscustomobject]@{
        Id = $Id; Name = $Name; Method = $Method; Path = $Path
        Expect = $Expect; Actual = $code; Pass = $pass; Message = $msg
    }
    $flag = if ($pass) { 'PASS' } else { 'FAIL' }
    Write-Host ("{0} | {1,-28} | {2,-6} {3,-38} | 期望 {4} 实际 {5} | {6} | {7}" -f `
        $Id, $Name, $Method, $Path, $Expect, $code, $flag, $msg)
}

Write-Host '=== 船舶档案接口 ==='
Invoke-Test 'TC01' '按 MMSI 前缀查询' 'GET' '/vessels?mmsi=3666&page=1&size=10' $null 200
Invoke-Test 'TC02' '查询不存在的 MMSI' 'GET' '/vessels?mmsi=000000000' $null 200
Invoke-Test 'TC03' '查询不存在的档案详情' 'GET' '/vessels/999999999' $null 404
Invoke-Test 'TC04' '重复主键新增档案' 'POST' '/vessels' @{ mmsi = '366629000'; shipName = 'DUP' } 409
Invoke-Test 'TC05' '非法 MMSI 新增' 'POST' '/vessels' @{ mmsi = '12345'; shipName = 'BAD' } 400
Invoke-Test 'TC06' '删除有轨迹的船舶' 'DELETE' '/vessels/366629000' $null 409

Write-Host '=== 轨迹接口 ==='
Invoke-Test 'TC07' '正常轨迹查询' 'GET' '/tracks?mmsi=366629000&start=2023-06-01%2000:00:00&end=2023-06-01%2023:59:59' $null 200
Invoke-Test 'TC08' '开始时间晚于结束时间' 'GET' '/tracks?mmsi=366629000&start=2023-06-01%2012:00:00&end=2023-06-01%2008:00:00' $null 400
Invoke-Test 'TC09' '轨迹查询不存在船舶' 'GET' '/tracks?mmsi=999999999&start=2023-06-01%2000:00:00&end=2023-06-01%2023:59:59' $null 404
Invoke-Test 'TC10' '空时间范围轨迹' 'GET' '/tracks?mmsi=366629000&start=2023-06-02%2000:00:00&end=2023-06-02%2023:59:59' $null 200

Write-Host '=== 港口泊位接口 ==='
Invoke-Test 'TC11' '港口列表' 'GET' '/ports' $null 200
Invoke-Test 'TC12' '洛杉矶港泊位' 'GET' '/ports/1/berths' $null 200
Invoke-Test 'TC13' '靠泊：不存在的船舶' 'POST' '/docks' @{ mmsi = '999999999'; berthId = 1 } 404

# 取洛杉矶港当前被占用的泊位，验证“重复占用”被拒绝
$occupied = $null
try {
    $berthResp = Invoke-WebRequest -Uri "$base/ports/1/berths" -UseBasicParsing -TimeoutSec 20
    $occupied = (($berthResp.Content | ConvertFrom-Json).data | Where-Object { $_.calcStatus -eq 'OCCUPIED' } | Select-Object -First 1)
} catch { }
if ($occupied) {
    Invoke-Test 'TC14' '靠泊：占用中的泊位' 'POST' '/docks' @{ mmsi = '366629000'; berthId = $occupied.berthId } 409
} else {
    Write-Host 'TC14 跳过：当前没有被占用的泊位'
}

Write-Host '=== 统计与系统接口 ==='
Invoke-Test 'TC15' '总览统计' 'GET' '/stats/overview' $null 200
Invoke-Test 'TC16' '系统信息' 'GET' '/system/info' $null 200
Invoke-Test 'TC17' '导入批次' 'GET' '/admin/batches' $null 200
Invoke-Test 'TC18' '数据质量问题' 'GET' '/admin/issues?page=1&size=20' $null 200

$passed = ($results | Where-Object Pass).Count
Write-Host ''
Write-Host ("=== 汇总：{0}/{1} 通过 ===" -f $passed, $results.Count)
$logDir = Join-Path $PSScriptRoot '..\data\reports'
New-Item -ItemType Directory -Force $logDir | Out-Null
$results | ConvertTo-Json -Depth 4 | Set-Content -Path (Join-Path $logDir 'api_test_result.json') -Encoding utf8
Write-Host ("结果已保存：{0}" -f (Resolve-Path (Join-Path $logDir 'api_test_result.json')))
