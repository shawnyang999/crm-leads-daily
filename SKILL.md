---
name: crm-leads-daily
description: CRM 运营线索日报工作流。统计当月 1 号至今日五名运营的线索分布（客户信息 + 系统公海 + 成交客户核查），合并校验后以卡片式 markdown 推送钉钉群。触发词：CRM 日报、线索日报、线索统计、跑日报、三池统计、发钉钉线索日报、运营线索。
---

# CRM 运营线索日报

一个命令跑完全流程：登录 → 三池全查 → 合并校验 → 生成卡片式 markdown → 发钉钉群。

## 最高优先级口径

三个数据池必须全部看到，一个都不能漏：

1. 「客户信息」`ListAll.asp` — 在手跟进
2. 「系统公海」`Recycler.asp` — **已被回收的线索，仍属原运营，是当月线索大头，绝不能漏**
3. 「成交客户」`ListAll_cj.asp` — 核查本月录入新增；正常应为 0，若不为 0 要在回复中说明，不擅自改口径

**完整口径 = ① + ②**，两部分客户 ID 无重复。日报语义是「本月录入线索的累计存量分布（含已回收）」，不等于「当前在手可跟进」。

任何池子抓不到、记录数为 0 或与历史量级明显不符，必须明确报告异常，不许静默跳过、不许编数、不许发假数据到钉钉。

## 运行

```bash
cd <skill目录>
python scripts/run_daily.py                       # 跑当天并发送钉钉
python scripts/run_daily.py --dry-run             # 只抓数生成报告，不发送
python scripts/run_daily.py --date 2026-12-25 --dry-run
python scripts/run_daily.py --config /path/to/.env --output /path/to/report.md
```

前置条件：
- Python 3.9+，仅标准库，无需 pip 安装
- `agent-browser`：缺失时执行 `npm install -g agent-browser && agent-browser install`
- 配置：skill 根目录 `.env`（或同名环境变量），字段见 `.env.example`。环境变量优先级高于 `.env`。

输出：
- `output/last_report.md` — 钉钉卡片式 markdown
- `output/result.json` — 三池原始量与合并结果，供核对
- 控制台打印完整数据表、三池核查和发送结果

## 关键实现要点（改代码前必读）

- CRM 页面 GBK 编码：fetch 后 `new TextDecoder('gbk').decode()`；中文筛选参数**必须 iframe + `form.submit()` 原生提交**，fetch+URLSearchParams(UTF-8) 到服务器会乱码。
- 记录数正则必须精确：`/记录：<B[^>]*>\s*(\d+)\s*<\/B>条/`。宽泛正则会误读 CSS `#f30` 里的 30，页数算少就漏抓。
- 客户信息每页 20 条：`table.table_1` 中含 `input[name=cId]` 的行，td[2]=录入时间、td[9]=客户类型、td[13]=运营专员。
- 公海筛选：action 含 `subAction=searchItem` 的表单；TimeBegin/TimeEnd=获客时间，Type=客户类型，`zdyseach='运营专员'` + `zdyseachwb=姓名`（精确按运营专员）；`User` 是业务员，别混用。未填写 = 总量 − 四类之和。
- 连续表单查询有加载竞态，用 iframe onload 等待，别用短 sleep 读旧值。
- 登录：验证码明文在 `name=bzyzm` 输入框，填入 `name=yzm`；`login.asp?errMsg=5` 自动重开登录页重试一次。
- 钉钉发送失败等 5 秒重试一次；仍失败进程返回非 0，必须报告失败。
- agent-browser daemon 关闭后任何命令会自动重启浏览器，脚本在 finally 里统一 `close --all`。

## 版式约束

钉钉正文严禁表格或代码块（窄屏折行错位）。只用卡片式 markdown，口径行写明「客户信息 + 系统公海（含已回收线索）」，指标缩写：意向=潜在意向，无法满足=有意向-无法满足。

## 换电脑部署

见 `README.md` 与 `references/automation-prompt.md`。一句话：克隆仓库到 `~/.workbuddy/skills/crm-leads-daily`，复制 `.env.example` 为 `.env` 填凭证，装 `agent-browser`，跑 `--dry-run` 验证。
