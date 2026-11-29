# 贡献指南

## 在 GitBook 写作

打开 DBA Playbook 的知识空间，从目录选择文章并进入 **Edit**。新增文章时在相应章节的操作菜单选择新建子页面，填写适用版本和来源。通过 **Preview** 看读者视图，再合并变更请求。

站点已接入双向 Git Sync 时，合并的页面修改和导航变更也会写回同步分支。首次迁移使用 GitHub → GitBook，把 `gitbook-docs.yaml` 指向的 `docs/` 导入站点。具体设置见 [GitBook Git Sync](https://gitbook.com/docs/docs-as-code/git-sync/content-configuration)。

## 在 Git 中写作

1. 在 [MySQL](docs/mysql/README.md) 或 [Redis](docs/redis/README.md) 下选择对应章节。
2. 新建 Markdown 文件，使用中文一级标题。写清版本、部署前提、正文和可核对的来源。
3. 把页面加入 [目录](docs/SUMMARY.md) 对应位置。文章新增、移动或改名时更新相关导读与相对链接。
4. 在仓库根目录运行 `python3 .github/scripts/check-content.py`，确认目录与链接通过后提交。

代码块标注语言，Mermaid 图使用 `mermaid` 围栏。上传图片时补替代文字和来源。真实业务数据、密钥、截图和诊断日志须按 [仓库规则](AGENTS.md) 脱敏。
