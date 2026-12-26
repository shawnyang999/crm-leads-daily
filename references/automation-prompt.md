# 定时任务提示词模板

在 WorkBuddy 新建自动化时使用以下提示词（`SKILL.md` 已安装到 `~/.workbuddy/skills/crm-leads-daily`）：

---

加载 `crm-leads-daily` skill，执行其工作流脚本统计 CRM 当月 1 号至今日五名运营的线索数据，并发送到钉钉群。

命令（按本机实际路径调整）：

```
python "<skill目录>/scripts/run_daily.py"
```

要求：
- 三个数据池必须全部抓全：客户信息 ListAll.asp、系统公海 Recycler.asp、成交客户 ListAll_cj.asp。完整口径 = 客户信息 + 系统公海；成交客户仅核查本月有无录入新增。
- 若任一池抓取失败、记录数为 0 或与历史量级明显不符，或钉钉发送失败，必须在回复中明确报告异常，不许编造数据、不许发假数据。
- 回复中输出完整数据表，注明统计范围（含公海）、成交客户核查结果与发送结果。

调度：`FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;BYHOUR=8;BYMINUTE=30`（工作日 8:30，月初自动按新月份统计）。
渠道：只发钉钉群。

---

Windows 本机示例（用户级 skill 目录）：

```
C:/Users/x270/.workbuddy/binaries/python/versions/3.13.12/python.exe "C:/Users/x270/.workbuddy/skills/crm-leads-daily/scripts/run_daily.py"
```
