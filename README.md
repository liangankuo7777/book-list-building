# 安装与交接

这个包来自 Hermes 归档中的 book-list-building，包含原有 5 个 Python 脚本、3 份参考资料和书单模板。原始技能说明另存 references/original-hermes-skill.md。未包含账号凭据、浏览器状态或书单封面素材。

## 给其他 agent

将 book-list-building 整个目录交给目标 agent，让它先读 SKILL.md；不要只复制脚本。支持技能目录的宿主，将此目录放进该宿主的 skills 目录，再刷新技能发现或重启会话。不支持自动发现的 agent，直接把 SKILL.md 作为任务指导，并保留相对目录。

可直接复制的调用语：

“请读取 book-list-building/SKILL.md，按其中流程处理这个豆列：<链接>。主题：<主题>；首推：<书名或无>；输出目录：<允许写入的目录>。交付 Markdown、UTF-8 BOM CSV、全部封面，并将发布文案附在 Markdown 末尾。不要直接发布。”

## 运行环境

Python 3.10+。基础网络抓取仅使用标准库；YAML 检查需要 PyYAML：

    python -m pip install -r requirements.txt

只有用户明确需要并且宿主允许程序化封面处理时，cover_remove_text.py 才额外需要 numpy 和 Pillow：

    python -m pip install numpy Pillow

从技能目录运行：

    python scripts/fetch_book_metadata.py "书名"
    python scripts/fetch_book_full_intro.py "书名"
    python scripts/check_obsidian_frontmatter.py "输出目录"

fetch_doulist.py 原版是可导入模块，没有命令行入口。在 Python 中使用：

    import sys
    sys.path.insert(0, "scripts")
    from fetch_doulist import fetch_doulist
    books = fetch_doulist("https://www.douban.com/doulist/编号/", cover_dir="输出目录")

books 是待核验原始资料，不是最终书单。agent 需要完成选题、补齐信息、编辑简介和组装交付文件。

## 移植说明

- 输出目录由当前任务指定。原文中的 Windows 盘符、Obsidian 路径、Hermes 脚本目录属于原用户环境，不应在其他机器照搬。
- 鲜读书吧账号、选题赛道、活动标签是原用户偏好；其他用户使用时按其需求替换。
- 宿主的工具、权限、版权和图片处理要求优先于历史经验。没有某个原工具时用等效可用工具。
- 原脚本没有完整的分页、重试和断点续传机制。必须核对豆列总数；分页豆列需读取后续页面并去重。抓取失败应明确报告，不能当作空书单成功交付。
- 原脚本可能漏掉 ISBN、联合作者，可能把作者简介误判为书介，并把图片统一命名为 .jpg。必须逐项补核 ISBN/作者、审核简介、识别图片真实格式，按实际扩展名保存。
- 自动清洗可能硬截或超过 300 字。最终简介必须重新审核，150–300 字，完整句收尾；优先基于资料改写，不默认复制长段原文。
- CSV intro 即内容简介、tagline 即一句话推荐；使用既有英文表头，避免同时创建意思相同的重复列。
- 本包不包含可画自动排版或自动发布能力。上传、排版、导出按当前任务及宿主能力另行执行。

## 本次检查范围

核对原始资源完整性，排除 Python 缓存；增加移植入口、依赖说明，修正模板与主说明冲突。历史抓取接口及封面去字效果不因本次打包而视为重新验证。
