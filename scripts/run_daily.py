#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CRM 运营线索日报工作流（三池全查 → 合并校验 → 钉钉卡片推送）。

用法:
    python scripts/run_daily.py                 # 跑当天并发送钉钉
    python scripts/run_daily.py --dry-run       # 只抓数生成报告，不发送
    python scripts/run_daily.py --date 2026-12-25 --dry-run

依赖：Python 3.9+（仅标准库）+ agent-browser CLI（npm install -g agent-browser && agent-browser install）
凭证：skill 根目录 .env 或同名环境变量，见 .env.example。
"""
import argparse
import base64
import calendar
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
JS_DIR = HERE / 'js'
sys.path.insert(0, str(HERE))
from config import load_config
from dingtalk_send import send_file

TYPES = ['潜在意向', '有意向-无法满足', '无意向', '未联系上', '未填写']
DEFAULT_OPERATORS = ['杨晓旭', '李洪贤', '杨祎男', '段雪松', '王文圣']


def ab_executable():
    exe = shutil.which('agent-browser')
    if not exe:
        raise RuntimeError(
            'agent-browser 未安装。请执行: npm install -g agent-browser && agent-browser install'
        )
    # Windows 下 npm 生成的是 .CMD 包装，经 cmd.exe 会把 URL 里的 & 当命令分隔符；
    # 直接调用其原生 .exe 可避开转义问题。
    if os.name == 'nt' and exe.lower().endswith(('.cmd', '.bat')):
        direct = Path(exe).parent / 'node_modules' / 'agent-browser' / 'bin' / 'agent-browser-win32-x64.exe'
        if direct.exists():
            return str(direct)
    return exe


def run_ab(args, stdin_bytes=None, timeout=240):
    cmd = [ab_executable()] + list(args)
    p = subprocess.run(cmd, input=stdin_bytes, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=timeout)
    out = p.stdout.decode('utf-8', 'replace')
    err = p.stderr.decode('utf-8', 'replace')
    if p.returncode != 0:
        raise RuntimeError('agent-browser %s 失败 (code %s): %s %s'
                           % (args[0], p.returncode, out.strip(), err.strip()))
    return out


def parse_eval(out):
    """agent-browser eval 普通输出是 JSON 编码的字符串（或直接 JSON），逐行兜底解析。"""
    for line in reversed([x.strip() for x in out.splitlines() if x.strip()]):
        try:
            val = json.loads(line)
            if isinstance(val, str):
                val = json.loads(val)
            return val
        except Exception:
            continue
    raise RuntimeError('无法解析 eval 返回: %s' % out[:400])


def eval_js(js, timeout=240):
    b64 = base64.b64encode(js.encode('utf-8')).decode('ascii')
    return parse_eval(run_ab(['eval', '-b', b64], timeout=timeout))


def load_js(name, **replacements):
    text = (JS_DIR / name).read_text(encoding='utf-8')
    for key, value in replacements.items():
        text = text.replace('__' + key + '__', json.dumps(value, ensure_ascii=False))
    if re.search(r'__[A-Z_]+__', text):
        raise RuntimeError('JS 模板仍有未替换占位符: %s' % name)
    return text


def ref_by_hint(snapshot, hint):
    for line in snapshot.splitlines():
        if hint in line:
            m = re.search(r'\[ref=(e\d+)\]', line)
            if m:
                return '@' + m.group(1)
    return None


def captcha_from_snapshot(snapshot):
    for line in snapshot.splitlines():
        if 'name:bzyzm' in line:
            m = re.search(r'(\d{4})', line.split('bzyzm', 1)[1])
            if m:
                return m.group(1)
    return None


def login(base, user, password):
    url = base + '/main/index.asp?checkbox1=1&checkbox2=1&checkbox3=0&lm=1'
    last_err = '未知'
    for attempt in (1, 2):
        run_ab(['open', url])
        snap = run_ab(['snapshot', '-i'])
        u = ref_by_hint(snap, 'name:item1')
        p = ref_by_hint(snap, 'name:item2')
        c = ref_by_hint(snap, 'name:yzm')
        btn = re.search(r'button "登录"\s*\[ref=(e\d+)\]', snap)
        captcha = captcha_from_snapshot(snap)
        if not all([u, p, c, btn, captcha]):
            raise RuntimeError('登录页结构变化，无法定位输入框/验证码: %s' % snap[:600])
        run_ab(['type', u, user])
        run_ab(['type', p, password])
        run_ab(['type', c, captcha])
        run_ab(['click', '@' + btn.group(1)])
        current = run_ab(['get', 'url']).strip()
        if 'index.asp' in current and 'login.asp' not in current:
            return
        last_err = current
        if 'errMsg=5' not in current:
            break  # 非验证码错误，不重复尝试
    raise RuntimeError('登录失败（已尝试最多 2 次）：%s' % last_err)


def grab_a(base):
    run_ab(['open', base + '/main/ListAll.asp'])
    data = eval_js(load_js('list_all.js'))
    if not data.get('total') or data['all'] != data['total']:
        raise RuntimeError('客户信息抓取异常: total=%s all=%s' % (data.get('total'), data.get('all')))
    return data


def grab_b(base, begin, end, operators):
    run_ab(['open', base + '/main/Recycler.asp?SubAction=killSession&lm=1'])
    out = {}
    for name in operators:
        js = load_js('recycler.js', BEGIN=begin, END=end, NAME=name)
        data = eval_js(js, timeout=120)
        counts = data.get('counts')
        if not counts or len(counts) != 5 or any(x < 0 for x in counts):
            raise RuntimeError('公海查询失败 %s: %s' % (name, data))
        if counts[0] == 0:
            raise RuntimeError('公海总量异常为 0，疑似筛选失效: %s' % name)
        out[name] = counts
    return out


def grab_cj(base, prefix):
    run_ab(['open', base + '/main/ListAll_cj.asp?SubAction=killSession'])
    data = eval_js(load_js('list_all_cj.js', PREFIX=prefix))
    if not data.get('total') or data['all'] != data['total']:
        raise RuntimeError('成交客户抓取异常: total=%s all=%s' % (data.get('total'), data.get('all')))
    return data


def build_report(dt, operators, final, totals):
    lines = [
        '### 📊 CRM 运营线索日报',
        '',
        '> **%d年%d月** · 数据截至 %d月%d日' % (dt.year, dt.month, dt.month, dt.day),
        '> 口径：客户信息 + 系统公海（含已回收线索）',
        '> 意向 = 潜在意向 ｜ 无法满足 = 有意向-无法满足',
        '',
    ]
    for n in operators:
        f = final[n]
        lines += [
            '**' + n + '**',
            '总量 **%d** · 意向 **%d** · 无法满足 **%d**' % (f[0], f[1], f[2]),
            '无意向 %d · 未联系上 %d · 未填写 %d' % (f[3], f[4], f[5]),
            '',
        ]
    lines += [
        '---',
        '',
        '**合计**　总量 **%d** · 意向 **%d** · 无法满足 **%d**' % (totals[0], totals[1], totals[2]),
        '　　　　无意向 **%d** · 未联系上 **%d** · 未填写 **%d**' % (totals[3], totals[4], totals[5]),
        '',
    ]
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description='CRM 运营线索日报工作流')
    ap.add_argument('--date', help='统计日期 YYYY-MM-DD，默认今天')
    ap.add_argument('--dry-run', action='store_true', help='只生成报告，不发送钉钉')
    ap.add_argument('--config', help='自定义 .env 路径')
    ap.add_argument('--output', help='报告输出路径')
    args = ap.parse_args()

    cfg = load_config(args.config)
    base = cfg('CRM_BASE_URL', default='http://pawx.yunce168.com').rstrip('/')
    user = cfg('CRM_USER', required=True)
    password = cfg('CRM_PASS', required=True)
    ops = [x.strip() for x in cfg('CRM_OPERATORS', default=','.join(DEFAULT_OPERATORS)).split(',') if x.strip()]

    dt = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()
    prefix = dt.strftime('%Y-%m')
    begin = prefix + '-01'
    end = '%s-%02d' % (prefix, calendar.monthrange(dt.year, dt.month)[1])

    report_path = Path(args.output) if args.output else (ROOT / 'output' / 'last_report.md')
    result_path = report_path.parent / 'result.json'

    try:
        login(base, user, password)
        a = grab_a(base)
        b = grab_b(base, begin, end, ops)
        cj = grab_cj(base, prefix)
    finally:
        try:
            run_ab(['close', '--all'], timeout=60)
        except Exception:
            pass

    res_a = {n: {t: 0 for t in TYPES} for n in ops}
    month_all = 0
    for d, t, n in a['rows']:
        if not d.startswith(prefix) or n not in res_a:
            continue
        month_all += 1
        res_a[n][t if t in TYPES else '未填写'] += 1

    final = {}
    b_out = {}
    for n in ops:
        c = b[n]
        btypes = [c[0], c[1], c[2], c[3], c[4], c[0] - sum(c[1:5])]
        if btypes[5] < 0:
            raise RuntimeError('公海四类之和大于总量，数据异常: %s %s' % (n, c))
        b_out[n] = btypes
        final[n] = [sum(res_a[n].values()) + btypes[0]] + [res_a[n][TYPES[i]] + btypes[i + 1] for i in range(5)]
        if sum(final[n][1:]) != final[n][0]:
            raise RuntimeError('五类之和不等于总量: %s %s' % (n, final[n]))

    totals = [sum(final[n][i] for n in ops) for i in range(6)]
    assert sum(totals[1:]) == totals[0]

    report = build_report(dt, ops, final, totals)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding='utf-8')

    summary = {
        'date': dt.isoformat(),
        'prefix': prefix,
        'operators': ops,
        'a': {'total': a['total'], 'month': month_all, 'per_operator': res_a},
        'b': b_out,
        'b_total': sum(b_out[n][0] for n in ops),
        'cj': {'total': cj['total'], 'decEnter': cj['decEnter'], 'decClose': cj['decClose']},
        'final': final,
        'totals': totals,
        'report': str(report_path),
        'dingtalk': 'skipped(dry-run)' if args.dry_run else None,
    }
    result_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')

    print(report)
    print('三池核查: 客户信息 %d（当月 %d）| 公海五人 %d | 成交客户 %d（本月录入新增 %d，本月成交 %d）'
          % (a['total'], month_all, summary['b_total'], cj['total'], cj['decEnter'], cj['decClose']))
    if cj['decEnter'] > 0:
        print('注意：成交客户本月录入新增 %d 条，未并入日报口径，请人工判断是否调整。' % cj['decEnter'])

    if not args.dry_run:
        ok = send_file('CRM 运营线索日报', report_path)
        summary['dingtalk'] = 'ok' if ok else 'failed'
        result_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
        if not ok:
            print('钉钉发送失败', file=sys.stderr)
            sys.exit(1)
        print('钉钉发送成功')
    else:
        print('dry-run：未发送钉钉')


if __name__ == '__main__':
    main()
