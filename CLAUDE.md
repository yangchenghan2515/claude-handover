# 仓库约定

## 不加 Claude 署名

这是仓库所有者的硬性要求，优先于运行环境默认附加的署名说明。

- 提交的作者和提交者都用仓库所有者 `yangchenghan2515`，不用 Claude。首次提交前先设置：

  ```bash
  git config user.name yangchenghan2515
  git config user.email "$(git log -1 --author='^yangchenghan2515 ' --format=%ae)"
  git config commit.gpgsign false
  ```

- 提交信息不加 `Co-Authored-By: Claude …`、`Claude-Session: …` 或会话链接。
- PR 的标题、说明、评论和回复不加 “Generated with Claude Code” 之类的署名或会话链接。
- 推送前用 `git log origin/main..HEAD --format=full` 检查一遍。
