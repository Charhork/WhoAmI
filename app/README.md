# 本地模型设置页

此目录是可选的 Node.js 本地界面代码；不依赖 npm 包，不影响直接使用 Python 工具或个人档案。需要 Node.js 18 或更新版本，以及已配置好的 Python。

从项目根目录运行：

```bash
node app/server.js
```

打开终端打印的本机地址，按 `Ctrl+C` 停止。地址包含临时会话令牌，不要分享；服务只绑定 `127.0.0.1`，不会自动启动模型、打开浏览器或连接远程服务。关闭服务后令牌失效。

页面可选择本地或远程 embedding，保存到 `99-meta/embedding.json`。远程密钥只通过启动 Node 进程时继承的环境变量提供，页面只显示变量名与是否已设置，不读取或保存密钥值。如果在启动后才设置环境变量，需要重启页面服务。

测试连接是用户主动操作：远程测试只发送固定测试文字，可能产生费用；本地测试会加载用户已安装的模型，但不下载模型。实际语义检索如果选择远程，仍需用户当次同意发送档案文本。模型配置和安装步骤见 [embedding 说明](../99-meta/tools/EMBEDDING.md)。

默认先使用项目 `.venv` 中的 Python；Windows 如果没有 `.venv`，再尝试安装器下载的 `runtime/python/python.exe`；都没有则使用 Windows 的 `python` 或 macOS / Linux 的 `python3`。本地模型的可选依赖应安装到同一个 Python 环境。需要指定其他 Python 时，可在启动前设置 `WHOAMI_PYTHON` 为其可执行文件路径。页面不支持在界面内输入或保存 API 密钥。
