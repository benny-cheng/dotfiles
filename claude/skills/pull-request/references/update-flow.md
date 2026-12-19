# 更新既有 PR

PR 開出來之後讓它保持健康：同步 base、推新 commit、處理 review、刷新標題正文。**只跑任務真的需要的階段**——多數更新只碰一兩個，不是全部。

`$PR` 是確認過的 PR 編號（見 SKILL.md「步驟一」）。

## 階段順序

階段之間有依賴，順序不能亂：**修正一定要先推上去，才能 resolve 對應的 review thread**，否則 thread 被標成已處理，遠端卻還是舊程式碼。

### 階段 1：讀 PR 狀態並切到它的分支（必跑）

```bash
gh pr view $PR --json number,title,body,headRefName,baseRefName,state,isDraft,mergeable,reviewDecision,url
gh pr checks $PR
gh pr checkout $PR
```

`state` 不是 `OPEN` 就停下來告訴使用者——已 merge 或已關閉的 PR 不更新。

### 階段 2：同步 base（只在落後時）

```bash
git fetch origin $BASE          # BASE = baseRefName
git rebase origin/$BASE
```

**rebase，不要把 base merge 進來**——merge commit 會弄髒 feature 分支的歷史，讓 reviewer 的 diff 變吵。有衝突就從根因解，不要盲目選一邊；rebase 完重跑分支的測試。rebase 改寫了歷史，階段 4 必須 force-push。

### 階段 3：處理 review 意見（只在有未解 thread 時）

```bash
gh repo view --json owner,name     # 取得 OWNER / REPO
gh api graphql -f query='
query($owner:String!, $repo:String!, $pr:Int!) {
  repository(owner:$owner, name:$repo) {
    pullRequest(number:$pr) {
      reviewThreads(first: 100) {
        nodes {
          id
          isResolved
          isOutdated
          path
          line
          comments(first: 5) { nodes { author { login } body } }
        }
      }
    }
  }
}' -F owner='OWNER' -F repo='REPO' -F pr=$PR
```

跳過 `isResolved` 為 true 的 thread。每個 thread 當成要理解的意圖，不是要滿足的文字——意見看起來不對就提出來，不要默默照做。修完在本地 commit，記下 thread `id`，留到階段 5 再 resolve。

### 階段 4：推送

推之前先確認沒人在你工作期間推過這個分支：

```bash
git fetch origin $HEAD          # HEAD = headRefName
```

- **沒有 rebase** → `git push origin HEAD`
- **階段 2 有 rebase** → `git push --force-with-lease origin HEAD`

lease 被拒代表有人同時推了：fetch、把你的工作 rebase 到他們之上、再推。不要繞過 lease。

### 階段 5：resolve review thread（只在階段 3 的修正已推上去後）

```bash
gh api graphql -f query='
mutation($threadId: ID!) {
  resolveReviewThread(input: { threadId: $threadId }) { thread { isResolved } }
}' -F threadId='THREAD_ID'
```

可以先在 thread 回覆說明怎麼處理的。只 resolve 真的處理過的 thread。

### 階段 6：刷新標題與正文（描述跟分支脫節時）

標題格式與正文原則跟開新 PR 完全一樣：`rules/title-format.md`、`templates/pr-body.md`、`rules/body-quality.md`。讀整個分支會落地的變更，不是只讀新 commit：

```bash
git log origin/$BASE..HEAD --format="%h %s"
git diff origin/$BASE...HEAD
```

**沿用 PR 現有的正文形狀**（精簡兩節版或已長出 Security／Testing／Risks 的版本），不要整份重排。

```bash
gh pr edit $PR --title "<title>" --body "$(cat <<'EOF'
<body>
EOF
)"
```

### 階段 7：驗證並回報（必跑）

```bash
gh pr view $PR --json mergeable,reviewDecision,url
gh pr checks $PR
```

CI 還在跑就說還在跑，有失敗就點名。

## 回報格式

```markdown
## Updated PR #<number> — <title>

- **Synced with base**: <rebased onto origin/<base>, N conflicts resolved | already up to date>
- **Pushed**: <N commits | force-pushed after rebase | nothing to push>
- **Review feedback**: <N threads addressed and resolved | none open>
- **Title/body**: <refreshed | unchanged>
- **Checks**: <passing | running | M failing — names>

<PR URL>
```

沒跑的階段那一行省略。

## 範例

| 使用者說 | 跑的階段 |
|---|---|
| 「處理 PR 142 的 review comments」 | 1 → 3 → 4 → 5 → 7 |
| 「PR 88 落後 main，同步一下」 | 1 → 2 → 4（force-with-lease）→ 7 |
| 「我推了一堆新 commit 到 PR 53，更新描述」 | 1 → 6 → 7 |
