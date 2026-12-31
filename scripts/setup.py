#!/usr/bin/env python3
"""business-troubleshooting-skill 初始化脚手架（确定性部分）。

setup 分两半：本脚本做确定性的（建工作区目录、落模板、校验
profile 完整性）；盘点域/识别对象/实测证据面/冒烟验证是查证
工作，由 Agent 按 references/profile-setup.md 六步完成，
脚本不冒充。幂等：已存在文件不覆盖。

用法:
  python3 scripts/setup.py init  <workspace-dir> [--system <系统名>]
  python3 scripts/setup.py check <workspace-dir>
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KNOWLEDGE_FILES = {
    "knowledge/domain-facts.md": "# 域事实\n\n对象/状态机/枚举/上下游。只有已证结论能进，标注来源与时间。\n",
    "knowledge/rules.md": "# 判别规则\n\n信号 → 检查动作。编号、衰减、退役见 learning-loop 规则退役扫描。\n",
    "knowledge/pitfalls.md": "# 坑表\n\n被推翻的判断 / 实际情况 / 代价。\n",
}

NEXT_STEPS = """下一步（Agent 按 references/profile-setup.md 查证后填，不许凭猜）:
  1. 盘点仓库与域：domains + 每域信号词
  2. 识别业务对象：objects + identifier_registry（同形编号全列）
  3. 实测证据面：日志/数据只读/代码逐项验证，缺口写降级声明
  4. 登记知识契约与受众，读/写各实测一次
  5. 冒烟验证：2-3 个已知结论历史问题盲跑对照
  校验: python3 scripts/setup.py check <workspace-dir>"""


def init(ws: Path, system: str):
    created, skipped = [], []
    for d in ("trajectories", "cases", "knowledge"):
        (ws / d).mkdir(parents=True, exist_ok=True)
    profile = ws / "profile.yaml"
    if profile.exists():
        skipped.append("profile.yaml")
    else:
        text = (ROOT / "templates/profile.yaml").read_text(encoding="utf-8")
        if system:
            text = text.replace('system: ""', f'system: "{system}"', 1)
        profile.write_text(text, encoding="utf-8")
        created.append("profile.yaml")
    for rel, content in KNOWLEDGE_FILES.items():
        p = ws / rel
        if p.exists():
            skipped.append(rel)
        else:
            p.write_text(content, encoding="utf-8")
            created.append(rel)
    print(f"工作区: {ws}")
    print(f"新建: {created or '无'}；已存在跳过: {skipped or '无'}")
    print(NEXT_STEPS)


def check(ws: Path):
    problems, warnings = [], []
    for d in ("trajectories", "cases", "knowledge"):
        if not (ws / d).is_dir():
            problems.append(f"缺目录 {d}/（先跑 init）")
    profile = ws / "profile.yaml"
    if not profile.exists():
        problems.append("缺 profile.yaml（先跑 init）")
        text = ""
    else:
        text = profile.read_text(encoding="utf-8")
    # 模板占位未填 = setup 未完成（查证后填，空着不许上线）
    placeholders = {
        'system: ""': "system 未填",
        "domains: []": "domains 未盘点（域信号词是知识路由依据）",
        'pattern: ""': "identifier_registry 未建（入口路由只能靠猜）",
        'type: ""': "objects 未识别",
        'logs: {tool: ""': "日志证据面未登记/未实测",
        'mode: "api|replica|prod-readonly|none"': "数据只读接法未定",
        "repos: []": "代码仓库未登记",
        'form: "none|internal|external"': "知识形态未登记",
    }
    for needle, msg in placeholders.items():
        if needle in text:
            problems.append(msg)
    if 'change_events: {source: "有|无' in text:
        warnings.append("变更事件面未确认（无则明说靠人工时间坐标）")
    if 'recall: "有|无"' in text:
        warnings.append("召回接法未确认（无则排查声明降级）")
    for w in warnings:
        print(f"WARN {w}")
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        print(f"setup 未完成: {len(problems)} 项待查证填写（见 profile-setup 六步）")
        return 1
    print("OK: profile 必填项齐全（冒烟验证仍须 Agent 盲跑历史问题对照）")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "init":
        system = args[args.index("--system") + 1] if "--system" in args else ""
        init(Path(args[1]), system)
    elif len(args) >= 2 and args[0] == "check":
        sys.exit(check(Path(args[1])))
    else:
        print(__doc__)
        sys.exit(2)
