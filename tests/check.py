#!/usr/bin/env python3
"""business-troubleshooting-skill 静态契约校验（确定性，秒级）。

用法:
  python3 tests/check.py                # 校验 Skill 本体
  python3 tests/check.py <trajectory.md> [case-tag.json]  # 校验一条轨迹

防的是多文件同步改漏：链接断、枚举不一致、路由表与实际文件不一致、
模板不合法、敏感标识混入公开 Skill、轨迹必填段缺失/打标不一致。
行为回归（分类/过程评测）不在此列，见 evals/。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors, warnings = [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def read(p):
    return p.read_text(encoding="utf-8")


def check_skill():
    skill = read(ROOT / "SKILL.md")
    refs = sorted((ROOT / "references").glob("*.md"))
    templates = sorted((ROOT / "templates").glob("*"))

    # 1. SKILL.md 路由表与实际文件一致
    for f in refs:
        if f"references/{f.name}" not in skill:
            err(f"SKILL.md 未路由 references/{f.name}")
    for m in re.findall(r"\]\((references/[\w.-]+)\)", skill):
        if not (ROOT / m).exists():
            err(f"SKILL.md 链接不存在: {m}")

    # 2. 全部 md 内部链接不断
    for md in [ROOT / "SKILL.md", ROOT / "README.md", *refs]:
        for m in re.findall(r"\]\(([\w./-]+\.md)\)", read(md)):
            if m.startswith("http"):
                continue
            if not (md.parent / m).resolve().exists() and not (ROOT / m).exists():
                err(f"{md.name} 链接不存在: {m}")

    # 3. 模板合法性
    tag = json.loads(read(ROOT / "templates/case-tag.json"))
    for t in templates:
        if t.suffix == ".json":
            json.loads(read(t))
        if t.suffix in (".yaml", ".yml"):
            for i, line in enumerate(read(t).splitlines(), 1):
                if "\t" in line:
                    err(f"{t.name}:{i} YAML 含 tab")

    # 4. 十六类形态枚举三处一致（case-tag / form-checklists / SKILL 描述）
    forms = [s.strip() for s in tag["form"].split("|")]
    if len(forms) != 17:  # 十六类 + unclassified
        err(f"case-tag form 枚举应为 17 项，实际 {len(forms)}")
    checklists = read(ROOT / "references/form-checklists.md")
    heads = re.findall(r"^## \d+ ", checklists, re.M)
    if len(heads) != 16:
        err(f"form-checklists 应有 16 类，实际 {len(heads)}")
    for kw in ("交人决断",):
        if kw not in checklists:
            err(f"form-checklists 缺关键词 {kw}")
    if "交人决断" not in skill:
        warn("SKILL.md 未出现交人决断")

    # 5. trigger 枚举含 latency-timeout
    if "latency-timeout" not in tag["trigger"]:
        err("case-tag trigger 缺 latency-timeout")

    # 6. 敏感标识扫描（真实单号形态不得进公开 Skill；示例须脱敏）
    pat = re.compile(r"\b[A-Z]{2,}\d{10,}\b")
    for f in [ROOT / "SKILL.md", ROOT / "README.md", *refs, *templates]:
        for m in pat.findall(read(f)):
            err(f"{f.name} 疑似真实标识: {m}")

    # 7. 关键契约条款存在
    must = {
        "references/workflow.md": ["知识路由", "回填", "同状态"],
        "references/knowledge-adapter.md": ["工作区", "人审", "脱敏"],
        "references/learning-loop.md": ["轨迹", "完结自检"],
        "templates/trajectory.md": ["假设账本", "评分栏", "提炼产出"],
        "templates/profile.yaml": ["identifier_registry", "knowledge"],
    }
    for path, kws in must.items():
        text = read(ROOT / path)
        for kw in kws:
            if kw not in text:
                err(f"{path} 缺契约条款关键词: {kw}")


def check_trajectory(traj_path, tag_path=None):
    text = read(Path(traj_path))
    for sec in ("入口", "知识路由", "形态分类", "取证", "假设账本",
                "结论", "已证", "交人决断", "提炼产出", "评分栏"):
        if sec not in text:
            err(f"轨迹缺必填段: {sec}")
    if tag_path:
        tag = json.loads(read(Path(tag_path)))
        if tag.get("trigger") == "unknown" and "超时" in text:
            err("打标 trigger=unknown 但轨迹已明确超时触发（一致性自检）")
        if tag.get("conclusion_level") == "proven" and "已证" not in text:
            err("打标 proven 但轨迹无已证结论")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        check_trajectory(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        check_skill()
    for w in warnings:
        print(f"WARN {w}")
    for e in errors:
        print(f"FAIL {e}")
    print(f"{'FAIL' if errors else 'OK'}: {len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)
