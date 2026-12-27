import sys
import tempfile
import unittest
from pathlib import Path

# __pycache__ 會被稽核當成孤兒檔案
sys.dont_write_bytecode = True

import audit_skill  # noqa: E402

HEAD = """---
name: demo
description: >
  示範用的 skill，用來測試稽核腳本能不能抓到缺少的章節。
  觸發詞：「示範」「demo」。
  English: demo skill.
---

# demo

## When to Use

- 測試

## Skill Boundaries

- 無
"""


def rules_hit(body: str) -> set[str]:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "demo"
        d.mkdir()
        (d / "SKILL.md").write_text(HEAD + body, encoding="utf-8")
        return {f.rule for f in audit_skill.audit(d) if f.level == audit_skill.MUST}


def rules_hit_any(text: str) -> set[str]:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "demo"
        d.mkdir()
        (d / "SKILL.md").write_text(text, encoding="utf-8")
        return {f.rule for f in audit_skill.audit(d)}


class Goal(unittest.TestCase):
    # S19: 讀的人第一眼就要知道這個 skill 交出什麼，而且每個 skill 都在同一個位置，
    # 才比得出兩個 skill 有沒有重疊。

    def with_goal(self, text: str = HEAD) -> str:
        return text.replace("# demo\n", "# demo\n\n## Goal\n\n把示範輸入變成示範輸出。\n")

    def test_no_goal_is_flagged(self):
        self.assertIn("S19", rules_hit_any(HEAD))

    def test_goal_as_first_section_passes(self):
        self.assertNotIn("S19", rules_hit_any(self.with_goal()))

    def test_goal_below_another_section_does_not_count(self):
        # 放到 When to Use 後面就不是「同一個位置」了
        self.assertIn("S19", rules_hit_any(HEAD + "\n## Goal\n\n示範。\n"))

    def test_empty_goal_is_flagged(self):
        # 只有標題沒有句子，等於沒寫
        self.assertIn("S19", rules_hit_any(HEAD.replace("# demo\n", "# demo\n\n## Goal\n")))


class Verification(unittest.TestCase):
    # S15: 沒有交回前的檢查清單，模型會在「看起來寫完了」時交回。

    def test_missing_section_is_a_must(self):
        self.assertIn("S15", rules_hit("\n## Process\n\n1. 做事\n"))

    def test_heading_without_checkboxes_is_a_must(self):
        # 只有標題、底下是散文，等於沒有清單——項目才是能逐一答是或否的東西
        self.assertIn("S15", rules_hit("\n## Verification\n\n記得檢查。\n"))

    def test_checkbox_in_another_section_does_not_count(self):
        body = "\n## Verification\n\n記得檢查。\n\n## Rules\n\n- [ ] 告訴對方\n"
        self.assertIn("S15", rules_hit(body))

    def test_section_with_checkboxes_passes(self):
        body = "\n## Verification\n\n- [ ] 產物存在\n\n## Rules\n\n- 不捏造。\n"
        self.assertNotIn("S15", rules_hit(body))


def skill(flow: str, products: str = "") -> str:
    return HEAD + flow + products


TABLE = "\n## Outputs\n\n| 檔 | 哪一步寫 | 格式在哪 |\n| --- | --- | --- |\n"


class StepOutputs(unittest.TestCase):
    # S17: 每一步交出什麼要寫在步驟開頭，讀的人不必讀完整步才知道它產出什麼。

    def test_numbered_step_without_output_is_flagged(self):
        self.assertIn("S17", rules_hit_any(skill("\n## Process\n\n### Step 1. 讀\n\n- x\n")))

    def test_step_with_output_passes(self):
        self.assertNotIn("S17", rules_hit_any(skill("\n## Process\n\n### Step 1. 讀\n\n產出：無，只讀\n")))

    def test_legacy_number_heading_still_counts(self):
        # 還沒遷移的 skill 用「### 1.」，不能因為換了寫法就逃過檢查
        self.assertIn("S17", rules_hit_any(skill("\n## Process\n\n### 1. 讀\n\n- x\n")))

    def test_unnumbered_subsection_is_exempt(self):
        # 「續跑」「不越界」這類不是步驟，沒有自己的產出
        self.assertNotIn("S17", rules_hit_any(skill("\n## Process\n\n### 續跑\n\n- x\n")))

    def test_no_flow_section_skips_both(self):
        # 照搬原文的 skill 沒有 `## Process`，不受這兩條約束
        rules = rules_hit_any(skill("\n## Overview\n\n### 1. Do\n\n- x\n"))
        self.assertFalse({"S17", "S18"} & rules)


class ProductTable(unittest.TestCase):
    # S18: 有流程就要有產物表，否則得讀完每一步才知道這個 skill 交出哪些檔。

    FLOW = "\n## Process\n\n### Step 1. 寫\n\n產出：`a.md`\n"

    def test_missing_table_is_flagged(self):
        self.assertIn("S18", rules_hit_any(skill(self.FLOW)))

    def test_table_in_another_section_does_not_count(self):
        self.assertIn("S18", rules_hit_any(skill(self.FLOW + TABLE.replace("Outputs", "Rules") + "| `a.md` | 1 | x |\n")))

    def test_table_present_passes(self):
        self.assertNotIn("S18", rules_hit_any(skill(self.FLOW, TABLE + "| `a.md` | 1 | x |\n")))


def findings_with_subdir(name: str) -> list:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "demo"
        (d / name).mkdir(parents=True)
        (d / name / "x.md").write_text("x", encoding="utf-8")
        (d / "SKILL.md").write_text(HEAD + f"\n見 `{name}/x.md`。\n", encoding="utf-8")
        return [(f.rule, f.level) for f in audit_skill.audit(d)]


class ExtraSubdirs(unittest.TestCase):
    # S3 是 SHOULD NOT：擋的是隨意增生，不是擋住有正當需求的例外。
    # structure.md 明文認可 templates/（跟隨 commit-message 的慣例）。

    def test_templates_is_the_documented_exception(self):
        self.assertNotIn("S3", {r for r, _ in findings_with_subdir("templates")})

    def test_other_extra_subdir_is_a_should_not_a_must(self):
        # 腳本若判 MUST，照規範用目錄的 skill 會被 exit 1 擋下，等於腳本比規範還嚴
        self.assertIn(("S3", audit_skill.SHOULD), findings_with_subdir("evals"))


if __name__ == "__main__":
    unittest.main()
