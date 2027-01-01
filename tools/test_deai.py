# -*- coding: utf-8 -*-
"""deai 技能行为测试（纯标准库、零网络）。

覆盖：manifest（upstream.json 清单与哈希）、pinned（钉死值）、prompt（上游 prompt 关键行）、
write（上游 WRITE 与人格关键行）、manifest_skill（SKILL.md frontmatter 与边界）、lint（八个 iLang 文件严格校验）、
gene（AGENTS.local.md 的 dsh_deai GENE）。

用法: python -X utf8 tools/test_deai.py （工作目录=仓库根）
"""
import hashlib
import io
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, ".dsh", "skills", "deai")
UP = os.path.join(SKILL_DIR, "upstream")
PY = sys.executable
RESULTS = []

PINNED = {
    "prompt.md": "959c239e71706ecd5fbedfedc3862704072ab32db00feaca44c62aafa719d0ce",
    "SKILL.md": "1d2dab34dcbe5e1f22ad25cd13e9d9716b8d10d6354be53aff3f8c96490998d4",
    "WRITE.ilang.md": "da99140e834305c367ccb34bb024d39fc78e9fa1cbd6355eb5dc33d9a46d9289",
    "personas/CROSSOVER.ilang.md": "daa330d57876efd72ccb322f9b8b9ed309ce7d92a89799c9ecae97f6b07db3be",
    "sun-writing-v1.2-2026-11-06.ilang.md": "6be862ee42ea7e77691eb7a18558fb9cb45f2217258d499688a1dc85f03e7ee8",
    "references/profile-mode-v1.2-2026-11-06.ilang.md": "08acbf7cc81b1e862e96ca0b20966855d3e2e60d9ce14c1db66cb257fd35e421",
    "profiles/sun-v1.1-2026-10-03.ilang.md": "75c107bb6b27b8e61c9f9a0dc28803b3f3175c43556ae2db12a0197ecdb7dcbf",
    "LICENSE": "80f9e6d60d5aeef09ca72274b55c54133be5ee330ad42a8ac30e1ba6af38e0da",
}


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print("[%s] %s %s" % (name, "PASS" if cond else "FAIL", detail))


def lf_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def test_manifest():
    try:
        m = json.load(io.open(os.path.join(SKILL_DIR, "upstream.json"), encoding="utf-8"))
    except Exception as e:
        check("manifest", False, str(e))
        return
    files = m.get("files", {})
    ok = m.get("tag") == "v2.0.1" and len(files) == 22
    if ok:
        for p, v in files.items():
            fp = os.path.join(UP, p)
            if not os.path.exists(fp) or lf_sha256(fp) != v:
                ok = False
                break
    check("manifest", ok, "tag=%s files=%d" % (m.get("tag"), len(files)))


def test_pinned():
    m = json.load(io.open(os.path.join(SKILL_DIR, "upstream.json"), encoding="utf-8"))
    files = m["files"]
    bad = [p for p, v in PINNED.items() if files.get(p) != v]
    check("pinned", not bad, "bad=%s" % bad)


def test_prompt():
    s = io.open(os.path.join(UP, "prompt.md"), encoding="utf-8").read()
    ok = s.startswith("::ILANG::v5.0") and all(k in s for k in (
        "[VERSION:1.5.0]", "STEP_1B_READER_ESTIMATE", "STEP_2B_CONVERGE", "收敛：删除N处，P轮到定点", "STEP_5B_TONE", "Never propose profanity",
        "Personal figures", "never estimate one")) and "add specific number" not in s
    check("prompt", ok)


def test_write():
    w = io.open(os.path.join(UP, "WRITE.ilang.md"), encoding="utf-8").read()
    p = io.open(os.path.join(UP, "personas", "CROSSOVER.ilang.md"), encoding="utf-8").read()
    ok = w.startswith("::ILANG::v5.0") and all(k in w for k in (
        "::MODULE{stage_1_fact_sheet}", "::MODULE{stage_2_write}", "::MODULE{stage_3_pick}", "::RULE{voice}")) \
        and p.startswith("::ILANG::v5.0") and "罗永浩" not in p and "锤子" not in p
    check("write", ok)


def test_manifest_skill():
    s = io.open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
    ok = "name: deai" in s and "version: 2.0.1" in s and "收敛清单" in s and "license: MIT" in s \
        and "upstream/prompt.md" in s and "upstream/WRITE.ilang.md" in s and "personas/CROSSOVER.ilang.md" in s and "profile=SUN" in s and "npx" not in s \
        and "public_figures_searched_with_source_and_date_or_left_as_written" in s \
        and "不往这块写" in s \
        and "估算" not in s and "contextual_estimate" not in s
    check("manifest_skill", ok)


def test_lint():
    files = [
        os.path.join(SKILL_DIR, "SKILL.md"),
        os.path.join(UP, "prompt.md"),
        os.path.join(UP, "SKILL.md"),
        os.path.join(UP, "sun-writing-v1.2-2026-11-06.ilang.md"),
        os.path.join(UP, "references", "profile-mode-v1.2-2026-11-06.ilang.md"),
        os.path.join(UP, "profiles", "sun-v1.1-2026-10-03.ilang.md"),
    ]
    bad = []
    for f in files:
        r = subprocess.run([PY, "-B", "-X", "utf8", os.path.join(ROOT, "tools", "ilang_grammar_validator.py"),
                            "--lint", f, "--strict"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            bad.append(os.path.relpath(f, SKILL_DIR))
    check("lint", not bad, "bad=%s" % bad)


def test_gene():
    s = io.open(os.path.join(ROOT, "AGENTS.local.md"), encoding="utf-8").read()
    check("gene", "::GENE{dsh_deai" in s
          and "applying_the_SUN_profile_to_a_user_who_did_not_name_it" in s
          and "personal_figures_left_as_written_never_estimated" in s
          and "lists_every_removal_for_the_user_to_restore" in s
          and "never_ask_the_user_to_fill_them" not in s)


def main():
    os.chdir(ROOT)
    test_manifest()
    test_pinned()
    test_prompt()
    test_write()
    test_manifest_skill()
    test_lint()
    test_gene()
    failed = [n for n, ok, _ in RESULTS if not ok]
    print("-" * 60)
    print("SUMMARY:", "ALL PASS (%d scenarios)" % len(RESULTS) if not failed else ("FAIL: " + ", ".join(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
