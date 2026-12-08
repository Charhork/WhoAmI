# 示例数据（全部虚构）

这里是一份**虚构人物**的聊天记录，用来让你先体验完整流程，不用一上来就导自己的数据。

- 人物：林小满，26 岁，杭州，产品设计师，养了一只猫叫团子
- 平台：ChatGPT（官方导出格式）、Claude（官方导出格式）、豆包（Markdown）

## 怎么体验

下面的命令会将示例复制到 `data/00-inbox/demo/`，遇到内容不同的同名文件会保留并提示。

```bash
python system/tools/demo.py        # 把示例复制进 data/00-inbox/demo
```

然后在 Codex、OpenCode 或其他能访问本地文件的 AI 软件中打开这个文件夹，说：

> 请阅读 AGENTS.md 和 system/rules/first-run.md，按演示模式导入演示数据。

演示模式要求 AI 处理虚构资料并生成一份 **DEMO 画像**（`data/60-wiki/self/DEMO-profile.md`），不写真实台账。

看完之后：

```bash
python system/tools/demo.py --clean   # 只删除未修改的已知示例
```

该命令不会删除演示画像或其他文件。之后可按 `README.md` 接入自己的聊天记录。

## 说明

示例里的姓名、城市、工作、猫、病史、消费记录全部是编的，只用于演示抽取和建档的效果。
