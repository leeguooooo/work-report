#!/usr/bin/env python3
"""一次取齐写日报要的素材。只读；只有 --mark 会写截止点。

  daily_collect.py                 从上次定稿的采集时刻起（没有就用最近一次发日报的时刻）
  daily_collect.py --since 2026-12-21T18:48:00+09:00
  daily_collect.py --mark          日报定稿后跑：截止点挪到「上次采集」看到的位置，采集之后新合的留给下一份

配置在 ~/.config/work-report/config.json（字段见 README）；没有 lark_open_id 时跳过飞书各节。

输出六节：已发日报、主仓库合并、生产发版、其他仓库提交（标已合 / 未合）、非代码产出（文档、资料目录）、我发的飞书消息。
任何一节读取失败都会在末尾列出来，不会悄悄当成「没有内容」。
"""
import argparse, collections, datetime as dt, json, os, pathlib, re, subprocess, sys

HOME = pathlib.Path.home()
STATE = HOME / ".config/work-report"
CUT, PENDING, LAST = STATE / "cutoffs", STATE / "pending.json", STATE / "last-collected"
CONF = json.loads((STATE / "config.json").read_text()) if (STATE / "config.json").exists() else {}
ME = CONF.get("lark_open_id", "")
DEPLOY, RELEASE = CONF.get("deploy_branch", "main"), CONF.get("release_branch", "")
IGNORE_CHATS = set(CONF.get("ignore_chats", []))
SKIP = {"node_modules", ".venv", "Library", "Pods", "dist", "build"}
JST = dt.timezone(dt.timedelta(hours=9))
problems = []

def run(cmd, what=None, cwd=None, timeout=180):
    try:
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        if what: problems.append(f"{what}：{e}")
        return ""
    if r.returncode and what:
        problems.append(f"{what}：{(r.stderr or r.stdout).strip()[:200]}")
    return r.stdout if r.returncode == 0 else ""

def lark(args, what):
    if not ME: return {}
    out = run(["lark-cli", *args, "--as", "user", "--format", "json"], what)
    try:
        return json.loads(out)["data"] if out else {}
    except Exception as e:
        problems.append(f"{what}：返回读不懂 {e}")
        return {}

def messages(what, *args):
    d = lark(["im", "+messages-search", "--sender", ME, "--page-all", "--no-reactions", *args], what)
    if d.get("has_more"): problems.append(f"{what}：没翻完页，有遗漏")
    return sorted(d.get("messages") or [], key=lambda m: m["create_time"])

def mask(s):
    """消息里可能有口令：网址去掉参数，网址以外的长随机串只留前 4 位。"""
    def one(m):
        t = m.group(0)
        if t.startswith("http"): return re.sub(r"[?#].*", "?…", t)
        return t[:4] + "…（已打码）" if re.search(r"\d", t) and re.search(r"[A-Za-z]", t) else t
    return re.sub(r"https?://\S+|[A-Za-z0-9_\-+/=.]{20,}", one, s)

def section(t): print(f"\n######## {t}")

def git_dirs(root, depth=4):
    root = str(root)
    for d, subs, files in os.walk(root):
        if ".git" in subs or ".git" in files: yield d
        subs[:] = [] if d.count("/") - root.count("/") >= depth else [s for s in subs if s not in SKIP and s != ".git"]

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--since"); p.add_argument("--mark", action="store_true")
    p.add_argument("--root", default=CONF.get("root") or os.environ.get("WORK_REPORT_ROOT") or os.environ.get("CODEX_WORK_ROOT"))
    p.add_argument("--main-repo", default=CONF.get("main_repo", ""), help="代码只经合并进部署分支的主仓库，相对 root 的路径；没有就不填")
    a = p.parse_args()
    if not a.root: sys.exit("没有根目录：在 config.json 配 root，或传 --root")
    a.root = pathlib.Path(a.root).expanduser()
    authors = CONF.get("authors") or [run(["git", "config", "--global", "user.name"], "git user.name").strip()]
    if not all(authors): sys.exit("没有作者：在 config.json 配 authors，或设置 git user.name")
    if not ME: problems.append("没配 lark_open_id，飞书日报、文档、消息都没取")
    CUT.mkdir(parents=True, exist_ok=True)

    if a.mark:
        if not PENDING.exists(): sys.exit("没有采集记录，先跑一遍 daily_collect.py")
        s = json.loads(PENDING.read_text())
        if s["main_tip"]: (CUT / f"{pathlib.Path(a.main_repo).name}.{DEPLOY}").write_text(s["main_tip"] + "\n")
        LAST.write_text(s["at"] + "\n"); PENDING.unlink()
        print(f"✓ 截止点：{s['at']}，{a.main_repo or "主仓库"} {s['main_tip'][:8] or '（不变）'}")
        return

    now = dt.datetime.now(JST)
    week = (now - dt.timedelta(days=7)).strftime("%Y-%m-%dT00:00:00+09:00")
    reports = [m for m in messages("已发日报", "--query", "今日工作总结", "--start", week)
               if re.match(r"\W*\d+[.\-]\d+ 今日工作总结", m["content"])]
    if a.since: since = a.since
    elif LAST.exists(): since = LAST.read_text().strip()
    elif reports: since = reports[-1]["create_time"].replace(" ", "T") + ":00+09:00"
    else: sys.exit("找不到起点，用 --since 指定")
    start = dt.datetime.fromisoformat(since)
    print(f"范围：{since} → {now.isoformat(timespec='seconds')}")

    section("已发日报（最近两天，用来查重；群名就是要发的群）")
    days = sorted({m["create_time"][:10] for m in reports})[-2:]
    for m in reports:
        if m["create_time"][:10] in days: print(f"\n-- {m['create_time']} [{m.get('chat_name')}]\n{m['content']}")

    tip, main_url = "", ""
    if a.main_repo:
        repo = a.root / a.main_repo
        main_url = run(["git", "-C", repo, "remote", "get-url", "origin"], "主仓库地址").strip()
        section(f"{a.main_repo}：合进 {DEPLOY} 的")
        cmd = [pathlib.Path(__file__).with_name("merged_since_cutoff.sh"), "--repo", repo, "--branch", DEPLOY]
        if CONF.get("merge_author"): cmd += ["--author", CONF["merge_author"]]
        out = run(cmd, "主仓库合并")
        print(out)
        shas = re.findall(r"^== ([0-9a-f]+)", out, re.M)
        tip = run(["git", "-C", repo, "rev-parse", shas[-1]], "主仓库截止点").strip() if shas else ""
        if RELEASE and RELEASE != DEPLOY:
            section(f"{a.main_repo}：发到 {RELEASE} 的")
            run(["git", "-C", repo, "fetch", "-q", "origin", RELEASE], f"拉 {RELEASE}")
            print(run(["git", "-C", repo, "log", f"origin/{RELEASE}", "--first-parent", f"--since={since}", "--format=%h %cd %s", "--date=iso-local"], "发版记录") or "（没有）")

    section("其他仓库的提交（未合的写成「PR 已提 / 待上线」，不能写成已上线）")
    base = lambda u: u.rstrip("/").removesuffix(".git").rsplit("/", 1)[-1]
    seen, found = set(), collections.defaultdict(list)
    broken = []
    for d in git_dirs(a.root):
        if not run(["git", "-C", d, "rev-parse", "--git-dir"]):
            broken.append(os.path.relpath(d, a.root)); continue
        url = run(["git", "-C", d, "remote", "get-url", "origin"]).strip()
        if url and main_url and base(url) == base(main_url): continue
        log = run(["git", "-C", d, "log", "--all", "--no-merges", *[f"--author={x}" for x in authors], f"--since={since}", "--format=%H%x09%cI%x09%s"], f"读提交 {d}")
        rows = [r.split("\t", 2) for r in log.splitlines()]
        rows = [r for r in rows if (url or d, r[0]) not in seen]
        if not rows: continue
        if url: run(["git", "-C", d, "fetch", "-q", "origin"], f"拉取 {d}（已合 / 未合可能不准）", timeout=60)
        for sha, when, subj in rows:
            seen.add((url or d, sha))
            if url:
                inb = run(["git", "-C", d, "branch", "-r", "--contains", sha, "--format=%(refname:short)"]).split()
                on = [b for b in inb if b in ("origin/main", "origin/master", "origin/test", "origin/dev")]
                state = "已合 " + ",".join(on) if on else "未合"
            else: state = "本地仓库，无远端"
            found[f"{base(url) if url else pathlib.Path(d).name}  {d}"].append((when, state, sha[:8], subj))
    for k, rows in found.items():
        print(f"\n== {k}")
        for when, state, sha, subj in sorted(rows): print(f"   {when[5:16]} [{state}] {sha} {subj}")
    if not found: print("（没有）")
    if broken: print(f"\n（.git 已损坏、读不了提交的目录：{'、'.join(broken)}）")

    section("非代码产出：我名下改过的飞书文档")
    d = lark(["drive", "+search", "--query", "", "--mine", "--sort", "edit_time", "--page-size", "20"], "飞书文档")
    n = 0
    for r in d.get("results") or []:
        meta = r.get("result_meta") or {}
        t = int(meta.get("update_time") or 0)
        if t >= start.timestamp():
            n += 1
            print(f"   {dt.datetime.fromtimestamp(t, JST):%m-%d %H:%M} {re.sub('<[^>]+>', '', r.get('title_highlighted') or '')}  {meta.get('url', '')}")
    if n == 20: problems.append("飞书文档：满 20 篇，可能还有更早的没列")
    if not n: print("（没有）")

    section("非代码产出：不是 git 仓库、但有改动的资料目录（排查、方案常在这里）")
    for sub in sorted(a.root.iterdir()):
        if not sub.is_dir() or sub.name in SKIP or sub.name.startswith(".") or next(git_dirs(sub, 2), None): continue
        fs = [f for g in ("*.md", "*/*.md") for f in sub.glob(g) if f.is_file() and f.stat().st_mtime >= start.timestamp()]
        if fs:
            print(f"\n== {sub}")
            for f in fs:
                head = next((l.strip("# \n") for l in f.read_text(errors="replace").splitlines() if l.strip()), "")
                print(f"   {f.name}：{head[:100]}")

    section("我发的飞书消息（按群；找没留下提交的工作和别人提的需求）")
    chats = collections.defaultdict(list)
    for m in messages("飞书消息", "--start", since):
        if "今日工作总结" not in m["content"] and m["chat_id"] not in IGNORE_CHATS: chats[m.get("chat_name") or m["chat_id"]].append(m)
    for c, ms in sorted(chats.items(), key=lambda x: -len(x[1])):
        print(f"\n== {c}（{len(ms)} 条）")
        for m in ms: print(f"   {m['create_time'][5:]} {mask(' '.join(m['content'].split()))[:160]}")

    PENDING.write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "main_tip": tip}))
    section("读取问题")
    print("\n".join("✗ " + x for x in problems) or "没有")

main()
