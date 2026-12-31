# Work Report Skill

基于 git 活动生成日报/周报，支持多仓库与项目分组。

<p align="center">
  <a href="#安装">安装</a> · <a href="#配置">配置</a> · <a href="#使用">使用</a> · <a href="#输出格式">输出格式</a>
</p>

**第一次生成日报**

安装后，在技能目录运行 `scripts/git_today_commits.sh --root /path/to/repos --period daily --group-by-repo`，把路径换成存放各仓库的父目录。只看一个项目时，用 `--repo` 指定它。

如果使用 `daily_collect.py` 按提交划分日报范围，先核对各仓库的起点和本次覆盖的提交。定稿后再加 `--mark`，否则下次收集可能跳过还没写进日报的内容。

## 安装

### Codex CLI

方式一：直接克隆到 Codex 技能目录：

```
git clone https://github.com/leeguooooo/work-report.git ~/.codex/skills/work-report
```

方式二：下载 release 的 `.skill` 并解压到 `~/.codex/skills`：

```
unzip work-report.skill -d ~/.codex/skills
```

安装完成后重启 Codex。

### Claude Code

Claude Code 当前不支持 `.skill` 格式的原生安装。建议：

1. 克隆此仓库到本地任意目录。
2. 在 Claude Code 的自定义提示/规则中粘贴 `SKILL.md` 的内容。
3. 需要时手动运行 `scripts/git_today_commits.sh`，再把输出粘贴给 Claude Code 生成日报/周报。

### Cursor

Cursor 不支持 `.skill` 直接安装。建议：

1. 克隆此仓库到本地任意目录。
2. 在 Cursor 的项目规则/聊天规则中粘贴 `SKILL.md` 的内容。
3. 需要时手动运行 `scripts/git_today_commits.sh`，再把输出粘贴给 Cursor 生成日报/周报。

## 配置

重要提示：支持显式 `--root`（或使用 `--repo` 指定单仓库），也支持隐式设置 `WORK_REPORT_ROOT`/`CODEX_WORK_ROOT`；未提供任何根目录会报错。

示例：

```
scripts/git_today_commits.sh --root /path/to/your/workspace
```

也可设置默认根目录（可减少交互）：

```
export WORK_REPORT_ROOT=/path/to/your/workspace
```

### Codex 的权限

不用开 Full Access，默认权限就行：

- 只扫描提交（`git_today_commits.sh`）：只读本机仓库，不联网，沙箱里能直接跑。
- 采集脚本（`daily_collect.py`、`merged_since_cutoff.sh`）：要联网 `git fetch`，配了飞书还会用 `lark-cli` 读你的日报、文档和消息，并在 `~/.config/work-report` 记下采集到哪里。Codex 会问你是否允许这条命令，同意这一次就行。
- 发日报：先看内容和要发的群，再同意发送那条命令。

### 日报采集脚本

`scripts/daily_collect.py` 一次取齐写日报的素材：已发日报、合并、发版、其他仓库提交、改过的飞书文档、资料目录和发出的飞书消息。需要 Python 3.9+；飞书部分需要已登录的 `lark-cli`，不配就跳过。

配置写在 `~/.config/work-report/config.json`，都可以省略：

| 字段 | 含义 |
|---|---|
| `root` | 扫描的根目录 |
| `main_repo` | 代码只经合并进部署分支的主仓库，相对 `root` 的路径 |
| `deploy_branch` / `release_branch` | 主仓库的部署分支（默认 `main`）、生产分支 |
| `authors` | 算作自己的 git 作者名，默认取 `git config --global user.name` |
| `merge_author` | 合并提交的作者或 fork 所有者的名字，模糊匹配 |
| `lark_open_id` | 自己的飞书 open_id |
| `ignore_chats` | 不看的会话 ID |

主仓库第一次用，先把起点的提交 sha 写进 `~/.config/work-report/cutoffs/<仓库名>.<部署分支>`。日报定稿后跑 `scripts/daily_collect.py --mark`。

自己的写法、分组和发送位置写在 `~/.config/work-report/rules.md`，更新技能不会覆盖它。

采集结果含聊天内容。长随机串会打码，但不保证认出所有口令，别把输出发出去。

## 使用

在 Codex 中可直接说：

- 日报：`日报` 或 `发日报`
- 周报：`周报` 或 `发周报`

输出时应使用中文条目；若提交信息为英文，请改写/翻译为中文后再生成日报/周报。
默认会对提交信息做“业务化”归一化（例如“解决冲突”会转成“代码集成与稳定性维护”）；如需保留原始提交信息，可用 `--no-normalize`。

脚本用法：

```
scripts/git_today_commits.sh --root /path/to/repos --period daily --group-by-repo
```

说明：

- 只会统计包含 `.git` 目录或文件的项目，非 git 目录会被忽略
- 默认使用 `git log --all`，跨分支收集提交（可用 `--no-all` 限制为当前分支）
- `--period weekly` 使用自然周（周一开始）作为时间范围

## 输出格式

日报：

```
MM.DD 今日工作总结
<项目A>
1.<item>
2.<item>
```

周报：

```
MM.DD-MM.DD 本周工作总结
<项目A>
1.<item>
2.<item>
```

## License

MIT
