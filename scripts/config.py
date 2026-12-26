# -*- coding: utf-8 -*-
"""配置加载：环境变量优先，其次 skill 根目录的 .env。"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_config(env_path=None):
    path = Path(env_path) if env_path else (ROOT / '.env')
    file_values = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
                v = v[1:-1]
            file_values[k.strip()] = v

    def get(key, default=None, required=False):
        val = os.environ.get(key) or file_values.get(key) or default
        if required and not val:
            raise RuntimeError('缺少配置 %s：请在 %s 中设置，或设置同名环境变量' % (key, path))
        return val

    return get
