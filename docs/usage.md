# 使用与维护
进入项目根目录，激活虚拟环境。下文的命令使用 python skillhub.py，也可以 pip install -e . 后在根目录使用 skillhub。

|命令参数|用途|
|---|---|
|doctor / stats / config|检查环境、报告、种子仓库|
|init|从已有索引重建本地 SQLite FTS5 数据库|
|discover --limit 10|搜索 GitHub topic，候选留在 data/candidates。--resume 继续下一页|
|add owner/repo|下载指定公开仓库，加入本地来源并构建|
|sync|检查各来源 HEAD，变更时下载 ZIP，失败时保留旧缓存|
|build|从本地缓存重建，保留缺少缓存的既有来源|
|search PDF --json|输出匹配记录|
|list --category 学术研究|按准确分类筛选|
|recommend 论文写作|按关键词匹配，排除命中扫描规则的记录|
|info ID / compare ID1 ID2|查看记录与并列对比|
|audit --json|查看可疑命中位置，使用 --limit 控制条数|
|install b6d1a4791d87b89a --dest ./preview --dry-run|预览归档技能，明确审核后去掉 --dry-run 可复制到指定目录|
|installed / uninstall ID --dest ./preview|管理本工具安装且未修改的副本|
|serve|本机网页，JSON 路由 /api/skills|
|mcp|只读 stdio 服务，客户端设置工作目录为项目根目录，使用虚拟环境 Python 和参数 skillhub.py mcp|
|validate / export|校验索引或输出 JSON|

认证可通过环境变量 GITHUB_TOKEN 提供。离线使用无需令牌。备份 config、catalog、skills、reports 与 data/installed。恢复后运行 init 与 validate。缓存默认不进 Git，重新下载可能获得不同提交。禁止并行写同一工作目录。

开发检查使用 python -m pytest -q 和 ruff check --isolated registry.py services.py skillhub.py tests。
