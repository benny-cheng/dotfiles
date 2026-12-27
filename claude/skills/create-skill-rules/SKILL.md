---
name: create-skill-rules
description: >
  benny-cheng/skills 撰寫與稽核 SKILL 的規範：資料夾結構、frontmatter 寫法、觸發詞設計、
  Skill Boundaries、品質清單，並可對現成 skill 做逐項稽核。
  觸發詞：「寫一個 skill」「建立技能」「新增 skill」「skill 要怎麼寫」
  「SKILL.md 格式」「技能規範」「skill 規範」「檢查這個 skill」
  「稽核 skill」「這個 skill 有問題嗎」「skill 的資料夾結構」。
  English: write a skill, create a new skill, author a SKILL.md,
  skill conventions, review this skill, audit a skill, skill folder structure.
disable-model-invocation: true
---

# SKILL 撰寫與稽核規範

## Goal

稽核一個 skill 合不合 `benny-cheng/skills` 與本地 `claude/skills/` 的房規，交一份必須修正／建議／通過的報告；
寫新 skill 時，同一套房規就是骨架。

## When to Use

- 要新增一個 skill，需要知道資料夾怎麼擺、SKILL.md 要有哪些章節
- 寫完一個 skill，想知道它合不合格
- 既有 skill 觸發不了、或在不該觸發時觸發
- 想確認 description 該寫多長、觸發詞該放幾個

## Skill Boundaries

| 情況 | 改用 |
| --- | --- |
| 要**完整的建立流程**（產草稿 → 跑測試案例 → 人工評分 → 迭代） | `skill-creator`，那是一整套 eval 迴圈，本 skill 不做 |
| 要**最佳化 description 的觸發率**（自動跑 20 題觸發測試） | 也在 `skill-creator` 裡 |

本 skill 只負責兩件事：**規範**（怎麼寫）與**稽核**（寫得對不對）。兩者可以接力：先用
`skill-creator` 迭代出內容，再用本 skill 校正結構與房規。

## Process

| 要做什麼 | 走哪裡 |
| --- | --- |
| 稽核現成 skill | Step 1 → Step 2 |
| 寫新 skill | 〈寫新 skill〉的表，寫完回到 Step 1 → Step 2 |

先跑機械檢查，再做人工判斷。順序不要顛倒——機械檢查會先淘汰掉大部分問題，省下人工判斷的力氣。

### Step 1. 機械檢查

產出：`audit_skill.py` 與 `claude plugin validate` 的輸出

```bash
python3 scripts/audit_skill.py <skill 目錄路徑>
```

檢查目錄結構、frontmatter 欄位、name 與目錄名是否一致、必要章節是否存在、是否有未被 SKILL.md
引用的孤兒參考檔。若該 skill 屬於某個 plugin，再跑：

```bash
claude plugin validate <plugin 路徑>
```

`benny-cheng/skills` 的閘門是不加 `--strict` 的版本：`--strict` 會因為 plugin 根目錄的 `CLAUDE.md` 失敗，那是
刻意的取捨（見該 repo 的 `CLAUDE.md`）。想看全部警告時再加。

IMPORTANT: `claude plugin validate` **不會遞迴巢狀目錄**。放在 `skills/<分類>/<名稱>/` 的 skill 在執行時
有效，但永遠不會被驗證。這是選擇扁平結構的實質理由，不只是美觀。詳見 `references/runtime-facts.md`。

### Step 2. 人工判斷

產出：稽核報告（必須修正／建議／通過，格式 `rules/quality-checklist.md`）

機械檢查過不了的東西，才需要讀：

- 觸發詞涵蓋動詞變化、名詞同義、口語與正式、中英文了嗎？
- Skill Boundaries 指到的 skill 真的存在嗎？
- 流程步驟具體到能執行，還是停在「分析一下」？
- 有沒有解釋**為什麼**，還是只有一串命令？
- 長流程有沒有使用者檢查點？

完整清單見 `rules/quality-checklist.md`。

### 寫新 skill

| 步驟 | 做什麼 | 產出 | 要問使用者嗎 |
| --- | --- | --- | --- |
| 1 | **確認它不該是別的東西**。只是一段常用提示詞 → 不需要 skill。只有你會手動叫 → 可能該是 command | 要不要寫的結論 | — |
| 2 | **先寫 `description`**。寫不出清楚的觸發條件，代表這個 skill 的職責還沒想清楚 | frontmatter | — |
| 3 | **寫 `## Skill Boundaries`**，特別是與既有 skill 的分界。這一步會逼你面對重疊 | `## Skill Boundaries` | 職責明顯重疊時要 |
| 4 | 寫 `## Process`（每個 `### Step N.` 第一行 `產出：`，S17）與 `## Outputs`（S18 的表），再寫 `## Verification`——寫不出可判是或否的項目，代表流程還沒說清楚「做完」長什麼樣 | 這三節 | — |
| 5 | 判斷需不需要子目錄；需要時建，並在 SKILL.md 裡明確指路 | 有內容的子目錄 | — |
| 6 | 跑稽核 | 稽核輸出，沒有 MUST | — |

Ask user: 若新 skill 與既有 skill 的職責明顯重疊，先問使用者要合併還是劃界，不要自己決定——重疊的兩個
skill 會互搶觸發，而使用者無從得知模型挑了哪一個。

## Outputs

| 檔 | 哪一步寫 | 格式在哪 |
| --- | --- | --- |
| `skills/<name>/SKILL.md` 與有內容的子目錄（寫新 skill 時） | 寫新 skill 第 2–5 步 | 〈Rules〉、`rules/structure.md`、`rules/frontmatter.md` |

稽核不寫檔，交一份報告，格式照 `rules/quality-checklist.md`（必須修正／建議／通過）。

## Examples

- `examples/minimal-skill.md` — 合格的最小範本，可以直接複製改；寫新 skill 時先讀
- `examples/anti-patterns.md` — 反面教材，每一項都是實際會導致 skill 失效的寫法；人工判斷時對照

## Rules

寫或改任何 skill 都照這裡；稽核時逐條對照。細則按需讀：

| 檔 | 管什麼 | 什麼時候讀 |
| --- | --- | --- |
| `rules/structure.md` | 目錄、章節 S1–S19、章節順序、範本 | 寫新 skill；稽核結構類問題 |
| `rules/frontmatter.md` | `name`、`description`、觸發詞 | 寫或改 description；觸發不準時 |
| `rules/keywords.md` | 強度關鍵字（`MUST`／`SHOULD`…）與 `Ask user:` 等輔助標記 | 寫規則時 |
| `rules/quality-checklist.md` | 人工判斷清單、稽核報告格式 | Step 2 |

不讀細則也必須知道的三條：

- **目錄名就是 skill 的識別名**，必須與 frontmatter 的 `name` 一致（kebab-case）
- **`description` 是觸發的唯一依據**，也是唯一每個 session 都付費的部分——寫準比寫長重要
- **強度必須稀有才有意義**。一份 skill 通常只有一兩條真正的 `MUST` 與 `NEVER`，其餘都是 `SHOULD`；
  整份都是 `MUST` 時模型分不出哪條真的不能違反，等同全部沒標

## References

- `references/runtime-facts.md` — 執行期行為的證據（巢狀目錄、命名空間）；判 S11、S12 時讀
- `references/design-principles.md` — 信任倒金字塔、漸進式揭露；寫新 skill 前讀，稽核時判斷「這段該不該留在 SKILL.md」時讀
- `scripts/audit_skill.py` — 機械檢查（Step 1）；改它之後跑 `scripts/test_audit_skill.py`

## Verification

交回前逐項確認；任何一項答「否」就不交——修好，或在回報裡明說哪一項沒過：

- [ ] 跑了 `scripts/audit_skill.py`，輸出貼在回報裡；人工判斷是在它之後做的
- [ ] skill 屬於 plugin 時，也跑了 `claude plugin validate`，結果貼出
- [ ] 稽核報告用 `rules/quality-checklist.md` 的格式：必須修正／建議／通過，通過項沒有逐條列出
- [ ] 每一條「必須修正」都指到一條規則編號或清單項，並寫了怎麼改
- [ ] 新 skill 與既有 skill 職責重疊時，問過使用者要合併還是劃界，沒有自己決定
