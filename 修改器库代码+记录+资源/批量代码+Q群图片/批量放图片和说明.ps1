<#
.SYNOPSIS
    批量把指定文件复制到目标目录下的每个第一层子文件夹（并行）
.DESCRIPTION
    默认把 Q群图片 和 3000+说明txt 复制到 修改器库 下的每个子文件夹。
    支持 -Files / -Target / -MaxJobs 参数自定义。
    全程使用 -LiteralPath，避免文件夹名含 [ ] 时被当作通配符。
.EXAMPLE
    .\批量放图片和说明.ps1
    .\批量放图片和说明.ps1 -MaxJobs 8
    .\批量放图片和说明.ps1 -Files @("a.jpg","b.txt") -Target "D:\其他目录"
#>
param(
    [string[]]$Files = @(
        "d:\codex_env\修改器库-Game Cheats Manager\Q群1092247875.jpg",
        "d:\codex_env\修改器库-Game Cheats Manager\3000+大量修改器免费下载.txt"
    ),
    [string]$Target = "d:\codex_env\修改器库-Game Cheats Manager\修改器库代码+记录+资源\修改器库",
    [int]$MaxJobs = 4
)

$ErrorActionPreference = "Stop"

# 1. 校验源文件
Write-Host "=== 校验源文件 ===" -ForegroundColor Cyan
foreach ($f in $Files) {
    if (-not (Test-Path -LiteralPath $f)) {
        Write-Host "[X] 源文件不存在: $f" -ForegroundColor Red
        exit 1
    }
    $sz = (Get-Item -LiteralPath $f).Length
    Write-Host "[OK] $f ($sz 字节)"
}

# 2. 校验目标目录
if (-not (Test-Path -LiteralPath $Target)) {
    Write-Host "[X] 目标目录不存在: $Target" -ForegroundColor Red
    exit 1
}

# 3. 获取第一层子文件夹
$dirs = Get-ChildItem -LiteralPath $Target -Directory -Force
Write-Host "`n=== 目标子文件夹数量: $($dirs.Count) ===" -ForegroundColor Cyan
if ($dirs.Count -eq 0) {
    Write-Host "目标目录下没有子文件夹，无需处理。" -ForegroundColor Yellow
    Write-Host "（未来把修改器文件夹放入目标目录后，重新运行本脚本即可）" -ForegroundColor Yellow
    exit 0
}

# 4. 并行复制（每个子文件夹一个 Job）
Write-Host "`n=== 开始并行复制 (并发数: $MaxJobs) ===" -ForegroundColor Cyan
$scriptBlock = {
    param($dirPath, $files)
    $result = @()
    foreach ($f in $files) {
        $name = Split-Path -Leaf $f
        $dst = Join-Path $dirPath $name
        try {
            Copy-Item -LiteralPath $f -Destination $dst -Force
            $sz = (Get-Item -LiteralPath $dst).Length
            $result += [PSCustomObject]@{ Dir = $dirPath; File = $name; Size = $sz; OK = $true }
        } catch {
            $result += [PSCustomObject]@{ Dir = $dirPath; File = $name; Size = 0; OK = $false; Err = $_.Exception.Message }
        }
    }
    return $result
}

$jobs = @()
foreach ($d in $dirs) {
    $jobs += Start-Job -ScriptBlock $scriptBlock -ArgumentList $d.FullName, $Files
    # 控制并发数：达到上限时等待其中一个完成
    while (($jobs | Where-Object State -eq 'Running').Count -ge $MaxJobs) {
        Start-Sleep -Milliseconds 100
    }
}

# 5. 等待并接收结果
$results = $jobs | Wait-Job | Receive-Job
$jobs | Remove-Job

# 6. 验证报告
Write-Host "`n=== 验证报告 ===" -ForegroundColor Cyan
$ok = 0; $fail = 0
foreach ($r in $results) {
    $dirName = Split-Path -Leaf $r.Dir
    if ($r.OK) {
        Write-Host "[V] $dirName | $($r.File) | $($r.Size) 字节" -ForegroundColor Green
        $ok++
    } else {
        Write-Host "[X] $dirName | $($r.File) | 失败: $($r.Err)" -ForegroundColor Red
        $fail++
    }
}

Write-Host "`n=== 汇总 ===" -ForegroundColor Cyan
Write-Host "成功: $ok 个文件复制"
Write-Host "失败: $fail 个"
Write-Host "处理子文件夹数: $($dirs.Count)"
