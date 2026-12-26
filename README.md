# crm-leads-daily

CRM 运营线索日报工作流 Skill。可在 WorkBuddy 中直接调用，也可定时无人值守运行；换电脑只需装好依赖并填一份本地 `.env`。

## 目录

```
SKILL.md                     WorkBuddy skill 说明与口径规则
scripts/run_daily.py         主编排：登录、三池抓取、合并、报告、推送
scripts/dingtalk_send.py     钉钉加签推送（失败重试一次）
scripts/config.py            .env / 环境变量加载
scripts/js/list_all.js       客户信息 ListAll.asp
scripts/js/recycler.js       系统公海 Recycler.asp
scripts/js/list_all_cj.js    成交客户 ListAll_cj.asp
.env.example                 配置模板（无真实凭证）
references/automation-prompt.md  定时任务提示词模板
install.sh / install.ps1     一键安装/更新脚本
```

## 换电脑怎么用（3 步）

### 1. 装到 skills 目录

仓库为公开仓库，新电脑直接克隆即可，不需要 GitHub 鉴权。

Windows PowerShell：

```powershell
git clone https://github.com/shawnyang999/crm-leads-daily.git "$env:USERPROFILE\.workbuddy\skills\crm-leads-daily"
# 或已有则更新
& "$env:USERPROFILE\.workbuddy\skills\crm-leads-daily\install.ps1"
```

macOS / Linux / Git Bash：

```bash
git clone https://github.com/shawnyang999/crm-leads-daily.git ~/.workbuddy/skills/crm-leads-daily
# 或已有则更新
bash ~/.workbuddy/skills/crm-leads-daily/install.sh
```

### 2. 填凭证

```bash
cp ~/.workbuddy/skills/crm-leads-daily/.env.example ~/.workbuddy/skills/crm-leads-daily/.env
```

编辑 `.env`，填 `CRM_USER`、`CRM_PASS`、`DINGTALK_WEBHOOK`、`DINGTALK_SECRET`。
也可以不建 `.env`，直接设同名环境变量（优先级更高）。
`.env` 已被 `.gitignore` 排除，不会被提交。

### 3. 装依赖并验证

```bash
npm install -g agent-browser
agent-browser install
python --version   # 3.9+

cd ~/.workbuddy/skills/crm-leads-daily
python scripts/run_daily.py --dry-run
```

`--dry-run` 会跑完登录和三池抓取、生成 `output/last_report.md` 与 `output/result.json`，**不发送钉钉**。
确认数据与 CRM 一致后，不带参数再跑一次即发送。

## 定时任务

在 WorkBuddy 里建一条自动化，提示词见 `references/automation-prompt.md`，调度设为工作日 8:30：

```
FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;BYHOUR=8;BYMINUTE=30
```

## 安全

- 仓库不含任何账号密码、Webhook、secret。
- 不要把 `.env` 发给别人或提交到仓库。
- 若凭证泄漏，先在 CRM / 钉钉后台重置，再更新 `.env`。

## 常见问题

- `agent-browser 未安装`：按上面第 3 步安装；Windows 需重启终端让 PATH 生效，并确认 `node -e "console.log('ok')"` 正常。
- `登录失败`：检查 `CRM_USER` / `CRM_PASS`；验证码错误会自动重试一次。
- `公海查询失败`：多为登录态失效或表单结构改动，先重跑；仍失败检查 `Recycler.asp` 表单字段名。
- `钉钉发送失败`：检查 Webhook / secret 与加签配置；脚本自动等 5 秒重试一次。
