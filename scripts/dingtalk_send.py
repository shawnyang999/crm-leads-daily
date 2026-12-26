# -*- coding: utf-8 -*-
"""钉钉群机器人推送（加签 HMAC-SHA256），凭证从 .env / 环境变量读取。

用法: python dingtalk_send.py <标题> <markdown文件路径>
返回 errcode=0 为成功。
"""
import sys
import time
import hmac
import hashlib
import base64
import urllib.parse
import json
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import load_config


def send(title, text, webhook=None, secret=None):
    cfg = load_config()
    webhook = webhook or cfg('DINGTALK_WEBHOOK', required=True)
    secret = secret or cfg('DINGTALK_SECRET', required=True)
    ts = str(round(time.time() * 1000))
    string_to_sign = '{}\n{}'.format(ts, secret)
    hmac_code = hmac.new(
        secret.encode('utf-8'), string_to_sign.encode('utf-8'), digestmod=hashlib.sha256
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    url = '{}&timestamp={}&sign={}'.format(webhook, ts, sign)
    payload = {'msgtype': 'markdown', 'markdown': {'title': title, 'text': text}}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode('utf-8')


def send_file(title, text_path, retry=True):
    text = Path(text_path).read_text(encoding='utf-8')
    result = send(title, text)
    print(result)
    try:
        if json.loads(result).get('errcode') == 0:
            return True
    except Exception:
        pass
    if retry:
        print('发送失败，5 秒后重试一次', flush=True)
        time.sleep(5)
        result = send(title, text)
        print(result)
        try:
            return json.loads(result).get('errcode') == 0
        except Exception:
            return False
    return False


if __name__ == '__main__':
    title = sys.argv[1] if len(sys.argv) > 1 else 'CRM 线索日报'
    text_path = sys.argv[2]
    sys.exit(0 if send_file(title, text_path) else 1)
