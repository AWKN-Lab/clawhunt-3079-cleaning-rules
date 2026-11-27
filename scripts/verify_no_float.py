"""AC3 代码检索：src/ 下全部 .py 文件不得出现 float 类型名。"""

from __future__ import annotations

import re
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
TOKEN = re.compile(r"\bfloat\b")


def main() -> int:
    hits = []
    for path in sorted(SRC_DIR.rglob("*.py")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if TOKEN.search(line):
                hits.append(f"{path.relative_to(SRC_DIR)}:{lineno}: {line.strip()}")
    if hits:
        print("NO-FLOAT CHECK: FAIL")
        print("\n".join(hits))
        return 1
    count = len(list(SRC_DIR.rglob("*.py")))
    print(f"NO-FLOAT CHECK: PASS ({count} 个源码文件，0 处 float 相关代码)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
