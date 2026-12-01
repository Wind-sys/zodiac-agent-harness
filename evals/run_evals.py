#!/usr/bin/env python3
"""极简评测运行器：执行 astrology_engine.py 并校验 JSON 路径断言。"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "scripts" / "astrology_engine.py"
CASES = ROOT / "evals" / "test_cases.json"


def get_path(data, dotted):
    cur = data
    for part in dotted.split("."):
        if part.isdigit() and isinstance(cur, list):
            idx = int(part)
            cur = cur[idx]
        elif isinstance(cur, dict):
            cur = cur[part]
        else:
            raise KeyError(dotted)
    return cur


def main():
    spec = json.loads(CASES.read_text())
    failures = []
    for case in spec["cases"]:
        cmd = [sys.executable, str(ENGINE), *case["args"]]
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode != 0:
            failures.append((case["name"], f"脚本失败: {proc.stderr.strip()}"))
            continue
        data = json.loads(proc.stdout)
        for dotted, expected in case["assert"].items():
            try:
                actual = get_path(data, dotted)
            except Exception as exc:
                failures.append((case["name"], f"{dotted} 缺失: {exc}"))
                continue
            if actual != expected:
                failures.append((case["name"], f"{dotted} 期望 {expected!r}，实际 {actual!r}"))
        for key in spec["schema_required_keys"]:
            if key not in data:
                failures.append((case["name"], f"缺少顶层字段 {key}"))
    if failures:
        print("FAIL")
        for name, msg in failures:
            print(f"- {name}: {msg}")
        raise SystemExit(1)
    print(f"PASS: {len(spec['cases'])} cases")


if __name__ == "__main__":
    main()