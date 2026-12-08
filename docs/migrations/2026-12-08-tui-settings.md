# 终端显示名称与 embedding 设置

适用范围：从包含 `251aa10` 的旧版更新到引入终端 `/name` 和 `/embedding` 的版本。此变更不要求重写或移动个人档案。

- `system/config.json` 可选新增 `project_name`，仅作为终端显示名称；缺省使用 `WhoAmI`。保留文件中已有的其他字段，不重命名项目目录。
- 原有 `system/embedding.json` 保持兼容，未配置时语义检索仍关闭。Node 工具新增可选的 `system/embedding-secret.json`，密钥按完整接口地址匹配，配置中的环境变量有值时优先使用环境变量。旧版 Python embedding 工具仍使用环境变量，不读取此密钥文件。
- 无需自动修改用户配置或重建现有索引。改变接口或模型会使用独立缓存；同名模型内容更新时可由用户选择重建索引。索引和查询使用远程 embedding 服务前仍需本次授权。
- 保留已有 `system/config.json`、`system/embedding.json`、密钥和缓存；不要用公开示例覆盖它们。新密钥文件含明文密钥，被 Git 忽略，不包含在项目 ZIP 备份中。更新检查应核对旧设置仍可读取，冲突时保留双方并询问用户。
