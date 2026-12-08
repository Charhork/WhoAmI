# 可选语义检索

默认不安装、下载或启动 embedding 模型，也不连接远程服务。关键词检索不依赖下面的可选功能。用户可以选择本地模型，或配置兼容 OpenAI embeddings 请求和响应格式的远程服务；并非所有厂商接口都兼容。

## 选项一：用户自行下载本地模型

1. 旧版 Python 工具可直接加载 Sentence Transformers；用户决定使用后，才自行安装可选依赖：`python -m pip install -r system/requirements-embedding-local.txt`。依赖可能包含较大的 PyTorch；安装会联网。Node 版可连接本机 OpenAI 兼容 embedding 服务。
2. 用户自行选择可信的 Sentence Transformers 兼容模型，并主动下载。例如，把下面的仓库名和目录换成自己选定的值：

   ```bash
   python system/tools/embedding.py download-model --repo 组织名/模型名 --destination runtime/models/模型目录
   ```

   该命令会联网从 Hugging Face 下载，大小取决于所选模型；不覆盖现有目录。下载失败时保留可能不完整的目录，请用户检查。也可以通过其他方式自行下载到本地目录。项目内的模型请放在被 Git 忽略的 `runtime/models/`，也可选择项目外的目录。
3. 将 `system/embedding.local.example.json` 复制为 `system/embedding.json`，将 `model` 改为本地目录；可配置 `device` 为 `cpu`、`mps`、`cuda` 或 `cuda:序号`。
4. 需要时运行 `python system/tools/retrieve.py 关键词 --question "用户的问题" --semantic`。只有运行该选项才加载模型；加载要求本地文件、禁用远程代码，且不自动下载。`--allow-remote` 不用于本地模型。

## 选项二：用户配置远程服务

1. 将 `system/embedding.example.json` 复制为 `system/embedding.json`。
2. 填写完整 `endpoint`（例如服务商提供的 `/v1/embeddings` 地址）和 `model`。远程服务必须使用 HTTPS；本机回环地址可使用 HTTP。当前不支持需要 URL 查询参数的接口。
3. 设置 `api_key_env` 指向的环境变量，值为你的密钥。Pi 界面也可通过 `/embedding` 设置本机密钥；它以明文保存在 Git 忽略的 `system/embedding-secret.json`，不要分享该文件。环境变量优先于本机密钥，密钥只用于对应的接口地址。服务无需密钥时可将 `api_key_env` 留空。
4. 用户当次明确同意后，才运行：

   ```bash
   python system/tools/retrieve.py 跳槽 --question "我换工作时考虑过什么？" --semantic --allow-remote
   ```

`--allow-remote` 代表用户**本次**同意把问题和选中层级、来源与日期范围内的新增或变更文本段落发送给配置的服务。首次运行可能发送多个段落并产生费用；后续只发送未缓存的段落及每次的新问题。命令会在发送前显示段落数量。配置本身不会触发上传。

Windows PowerShell 可使用 `Copy-Item` 复制配置示例，macOS / Linux 可使用 `cp`。`system/embedding.json` 已被 Git 忽略，但已跟踪文件不受忽略规则保护。默认不读取健康、身份和演示目录；其他目录仍可能包含敏感信息。

## 结果与缓存

两种方式均可按模型调整 `batch_size`（1–64）、`max_chunk_chars`（100–8000）和 `min_score`（-1 到 1）。相似度阈值因模型而异；更换同一路径或同名模型的内容时，修改 `revision` 以隔离旧缓存。

Node 版使用 `node bin/whoami.js semantic status` 查看索引，`semantic index` 建立或增量更新索引，`semantic search <问题>` 查询已建立的索引。远程服务须在每次命令中加 `--allow-remote` 才能发送新增段落或查询；默认排除健康、身份和演示目录。Pi 对话中可用 `/embedding` 配置、查看和增量更新索引，用 `/semantic 问题` 查询；远程 embedding 的每次索引或查询仍需单独确认。

仅支持 Markdown 和 TXT。段落作为相似度候选，返回原文件路径与行号；必须回查上下文、确认状态、日期和冲突，相似度不是事实置信度。服务或模型错误不会悄悄切换到其他服务。

每次启用语义检索时，按当前选择的范围扫描文件，按段落内容哈希复用向量；新增或修改的段落重新编码，删除的文件不会再出现在结果中。查询期间若检测到文件发生变化，该文件的结果会被跳过并提示重试。缓存位于 `system/cache/embedding.sqlite3`，保存向量及内容哈希，不保存段落原文；向量和哈希仍可能泄露信息，应视为私人数据。该目录已被 Git 忽略，备份工具不包含它。

旧向量可能仍留在缓存中，但不会作为已删除内容的检索结果。运行 `node bin/whoami.js semantic clear` 可清除所有模型的缓存向量；不会修改原文件，下次需重新编码（远程服务可能再次产生费用）。此操作不能保证擦除操作系统备份或存储介质中的历史副本。

目录清单与向量缓存是两回事：`python system/tools/directory_index.py --json` 每次实时列出可访问的目录（包括空目录）和文件，不写缓存，也不修改 `INDEX.md`。手工索引中真正的待办和重要导航仍需按内容变化维护。
