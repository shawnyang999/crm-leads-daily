#!/usr/bin/env bash
# 安装/更新 crm-leads-daily skill（macOS / Linux / Git Bash）
set -e
REPO="https://github.com/shawnyang999/crm-leads-daily.git"
TARGET="${HOME}/.workbuddy/skills/crm-leads-daily"

mkdir -p "${HOME}/.workbuddy/skills"
if [ -d "${TARGET}/.git" ]; then
  echo "更新已有安装: ${TARGET}"
  git -C "${TARGET}" pull --ff-only
else
  echo "克隆到: ${TARGET}"
  git clone "${REPO}" "${TARGET}"
fi

if [ ! -f "${TARGET}/.env" ]; then
  cp "${TARGET}/.env.example" "${TARGET}/.env"
  echo "已创建 .env，请填写 CRM_USER / CRM_PASS / DINGTALK_WEBHOOK / DINGTALK_SECRET"
fi

command -v python3 >/dev/null || { echo "需要 Python 3.9+"; exit 1; }
if ! command -v agent-browser >/dev/null; then
  echo "未检测到 agent-browser，请执行: npm install -g agent-browser && agent-browser install"
fi
echo "完成。验证: cd \"${TARGET}\" && python3 scripts/run_daily.py --dry-run"
