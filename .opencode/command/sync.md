---
description: 同步某个网页平台的对话（豆包等）
---

加载 `web-sync` skill。

先告诉用户会看到什么，再运行：

> 「我现在连接 <浏览器>，会弹『允许远程调试』请点允许；如果页面显示未登录，就在那个窗口登录，我会自动继续。」

然后运行 `python 99-meta/tools/chatexport/websync.py <平台>`，按退出码处理（见 skill）。

附加说明：$ARGUMENTS
