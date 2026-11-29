# AGENTS.md — DBA Playbook 协作指南

本仓库维护 MySQL 和 Redis 的个人 DBA 知识库。GitBook 通过 Git Sync 读取和编辑同一份 Markdown。

## 全局红线

1. **脱敏**。真实密码、密钥、内网 IP、主机名、公司和客户名、表名与业务数据必须替换。IP 可用 `10.0.0.x`，密码用 `***`，截图需检查和打码。
2. **不编造**。只写真实发生的事件和实际验证过的实验。不确定的细节写 `（待确认）`。禁止虚构时间、数值和日志输出。
3. **版本标注**。命令、参数和有差异的行为都需标注适用版本，写清影响范围。
4. **保护敏感资料**。数据导出、备份、密钥和大文件禁止入库。
5. **来源可溯**。结论链接官方文档或注明个人实验验证。禁止搬运第三方文章全文。

## 目录与工作流

- `docs/mysql/` 和 `docs/redis/` 分别存放对应的 Markdown 知识文章。
- `docs/README.md` 是 GitBook 首页。新增、删除或移动页面时同步维护 `docs/SUMMARY.md` 和相关章节导读。移动已发布页面时在 `docs/.gitbook.yaml` 评估是否需配置旧路径。
- 本地添加的图片存放在 `docs/assets/`，使用标准 Markdown 图片语法和相对路径。GitBook 网页上传的附件由 Git Sync 管理。文章链接使用相对的 `.md` 路径和稳定锚点。
- 参考 [文档规范](docs/AGENTS.md) 和就近的 MySQL 或 Redis 专项规则。改完运行 `python3 .github/scripts/check-content.py`，提交信息使用 Conventional Commits。
