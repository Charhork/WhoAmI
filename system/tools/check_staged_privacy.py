"""辅助检查 Git 暂存区是否包含个人档案；不读取文件内容。"""
import os
import subprocess
import sys

PRIVATE_DIRS = ("data/00-inbox/", "data/10-journal/", "data/20-health/", "data/30-life/", "data/35-plans/",
                "data/40-projects/", "data/45-learning/", "data/50-knowledge/", "data/55-media/",
                "data/60-wiki/", "data/90-archive/",
                "00-inbox/", "10-journal/", "20-health/", "30-life/", "35-plans/",
                "40-projects/", "45-learning/", "50-knowledge/", "55-media/", "60-wiki/", "90-archive/")
PRIVATE_FILES = {"INDEX.md", "system/config.json", "system/tools/chatexport/state.json",
                 "system/tools/chatexport/core/watch-state.json", "system/embedding.json", "system/embedding-secret.json",
                 "system/chat-model.json", "system/chat-secret.json", "system/.cli-auth.json", "99-meta/config.json",
                 "99-meta/embedding.json", "99-meta/chat-model.json", "99-meta/chat-secret.json",
                 "99-meta/tools/chatexport/state.json", "99-meta/tools/chatexport/core/watch-state.json",
                 "system/tools/doubao/state.json", "99-meta/tools/doubao/state.json"}


def main():
    if os.environ.get("WHOAMI_ALLOW_PERSONAL_STAGED") == "1":
        print("已按 WHOAMI_ALLOW_PERSONAL_STAGED=1 跳过个人数据检查，请人工审阅暂存内容。")
        return 0
    result = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
                            stdout=subprocess.PIPE, check=True)
    paths = [p.decode("utf-8", "replace") for p in result.stdout.split(b"\0") if p]
    flagged = [p for p in paths if p in PRIVATE_FILES or p.startswith(PRIVATE_DIRS)
               or p.startswith(("system/tools/.browser/", "99-meta/tools/.browser/"))]
    if flagged:
        print("提交已停止：暂存区含可能是个人数据的文件，请检查：")
        for path in flagged:
            print("  " + path)
        print("如确认仅为空模板等可公开内容，可设置 WHOAMI_ALLOW_PERSONAL_STAGED=1 后提交。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
