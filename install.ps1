# 安装/更新 crm-leads-daily skill（Windows PowerShell）
$ErrorActionPreference = 'Stop'
$Repo = 'https://github.com/shawnyang999/crm-leads-daily.git'
$Target = Join-Path $env:USERPROFILE '.workbuddy\skills\crm-leads-daily'

$parent = Split-Path $Target -Parent
if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }

if (Test-Path (Join-Path $Target '.git')) {
    Write-Output "更新已有安装: $Target"
    git -C $Target pull --ff-only
} else {
    Write-Output "克隆到: $Target"
    git clone $Repo $Target
}

$envFile = Join-Path $Target '.env'
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $Target '.env.example') $envFile
    Write-Output '已创建 .env，请填写 CRM_USER / CRM_PASS / DINGTALK_WEBHOOK / DINGTALK_SECRET'
}

if (-not (Get-Command agent-browser -ErrorAction SilentlyContinue)) {
    Write-Output '未检测到 agent-browser，请执行: npm install -g agent-browser; agent-browser install'
}
Write-Output "完成。验证: cd `"$Target`"; python scripts/run_daily.py --dry-run"
