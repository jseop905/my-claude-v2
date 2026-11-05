#!/usr/bin/env python3
"""Claude Code 메모리 도구 — review(요약표) · export(전체 내보내기) · import(가져오기).

메모리 위치: ~/.claude/projects/<프로젝트 절대 경로의 영숫자 외 글자를 '-'로 바꾼 이름>/memory/
  예) /home/me/proj       → ~/.claude/projects/-home-me-proj/memory/
      C:\\workspace\\proj   → ~/.claude/projects/C--workspace-proj/memory/
"""
import argparse, datetime, os, re, sys

BEGIN = '<!-- memory-export:begin name="%s" -->'
END = '<!-- memory-export:end name="%s" -->'
INDEX_BEGIN = "<!-- memory-export:index -->"
INDEX_END = "<!-- memory-export:/index -->"
TYPES = ["feedback", "project", "user", "reference"]
NAME_OK = re.compile(r"[\w.-]+")  # 경로 구분자가 없는 파일 이름만 받는다


def encode_project(path):
    """Claude Code 규칙: 절대 경로의 영숫자 외 글자를 전부 '-'로 바꾼다. Windows 드라이브 글자는 대문자."""
    if len(path) > 1 and path[1] == ":":
        path = path[0].upper() + path[1:]
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def memory_dir(project):
    return os.path.expanduser(f"~/.claude/projects/{encode_project(os.path.abspath(project))}/memory")


def read(path):
    """UTF-8 로 읽는다. BOM 제거, CRLF→LF. UTF-8 이 아니면 경고하고 깨진 글자를 �로 둔다."""
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        print(f"경고: UTF-8 이 아님, 깨진 글자는 �로 둠: {path}", file=sys.stderr)
        text = raw.decode("utf-8", errors="replace")
    return text.lstrip("\ufeff").replace("\r\n", "\n")


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def parse(text):
    fm, body = {}, text
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip("\"'")
        body = m.group(2)
    return fm, body


def index_map(text):
    """MEMORY.md 본문에서 메모리 이름 → 색인 줄. `](name.md)` 와 `](./name.md)` 둘 다 받는다."""
    out = {}
    for line in text.splitlines():
        m = re.search(r"\]\((?:\./)?([^)/]+)\.md\)", line)
        if m:
            out[m.group(1)] = line
    return out


def index_lines(mdir):
    p = os.path.join(mdir, "MEMORY.md")
    return index_map(read(p)) if os.path.exists(p) else {}


def load(mdir):
    items = []
    for fn in sorted(os.listdir(mdir)):
        if not fn.endswith(".md") or fn == "MEMORY.md":
            continue
        p = os.path.join(mdir, fn)
        text = read(p)
        fm, body = parse(text)
        date = fm.get("modified", "")[:10] or datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
        items.append(dict(name=fn[:-3], text=text, fm=fm, body=body, type=fm.get("type", "project"), date=date))
    return items


def stale_refs(body, project):
    """본문이 가리키는 docs/·apps/·packages/ 경로 중 지금 없는 것의 수."""
    missing = set()
    for tok in re.findall(r"(?<![\w/])(?:\./)?(?:docs|apps|packages)/[\w./가-힣-]+", body):
        tok = tok.removeprefix("./").rstrip(".,)")
        if not os.path.exists(os.path.join(project, tok)):
            missing.add(tok)
    return len(missing)


def group_order(items):
    seen = {i["type"] for i in items}
    return [t for t in TYPES if t in seen] + sorted(seen - set(TYPES))


def summary_table(items, project):
    out = []
    for g in group_order(items):
        sub = [i for i in items if i["type"] == g]
        out += [f"### {g} ({len(sub)})", "", "| 이름 | 갱신 | 낡은 참조 | 한 줄 요약 |", "|---|---|---|---|"]
        for i in sub:
            n = stale_refs(i["body"], project)
            out.append(f"| `{i['name']}` | {i['date']} | {('⚠' + str(n)) if n else ''} | {i['fm'].get('description', '').replace('|', '／')} |")
        out.append("")
    return out


def cmd_review(a):
    items = load(a.memory_dir)
    today = datetime.date.today().isoformat()
    lines = ["# 메모리 검토표", "", f"생성 {today} · 메모리 {len(items)}개 · 원본 `{a.memory_dir}`", "",
             "지울 것은 **이름**으로 지정한다. '낡은 참조'는 본문이 가리키는 docs/·apps/·packages/ 경로 중 지금 없는 것의 수다.", ""]
    lines += summary_table(items, a.project)
    write(a.out, "\n".join(lines))
    print(f"review: {len(items)}개 → {a.out}")


def cmd_export(a):
    items = load(a.memory_dir)
    idx = index_lines(a.memory_dir)
    today = datetime.date.today().isoformat()
    lines = ["# 메모리 내보내기", "", f"생성 {today} · 메모리 {len(items)}개 · 원본 `{a.memory_dir}`", "",
             "1부 요약표 · 2부 원문(블록 단위, `memory_tool.py import` 로 되돌림).", "", "## 1부 — 요약표", ""]
    lines += summary_table(items, a.project)
    lines += ["---", "", "## 2부 — 원문", "", "### MEMORY.md 색인", "", INDEX_BEGIN]
    names = {i["name"] for i in items}
    lines += [line for n, line in idx.items() if n in names]  # MEMORY.md 원본 순서 유지
    lines += [INDEX_END, "", "### 메모리 파일", ""]
    for i in items:
        lines += [BEGIN % i["name"], i["text"].rstrip("\n"), END % i["name"], ""]
    write(a.out, "\n".join(lines))
    print(f"export: {len(items)}개 → {a.out} ({os.path.getsize(a.out) // 1024} KB)")


def cmd_import(a):
    text = read(a.file)
    blocks = re.findall(r'<!-- memory-export:begin name="([^"]+)" -->\n(.*?)\n<!-- memory-export:end name="\1" -->', text, re.S)
    m = re.search(re.escape(INDEX_BEGIN) + r"\n(.*?)" + re.escape(INDEX_END), text, re.S)
    src_idx = index_map(m.group(1)) if m else {}
    order = {n: k for k, n in enumerate(src_idx)}
    blocks.sort(key=lambda b: order.get(b[0], len(order)))  # MEMORY.md 원본 순서, 색인에 없던 것은 뒤에
    want = {n.strip() for n in a.names.split(",")} if a.names else None
    idx_path = os.path.join(a.memory_dir, "MEMORY.md")
    idx = orig_idx = read(idx_path) if os.path.exists(idx_path) else ""
    done, skipped, bad = [], [], []
    for name, content in blocks:
        if want is not None and name not in want:
            continue
        if not NAME_OK.fullmatch(name):
            bad.append(name)
            continue
        p = os.path.join(a.memory_dir, f"{name}.md")
        if os.path.exists(p) and not a.force:
            skipped.append(name)
        else:
            write(p, content + "\n")
            done.append(name)
        if name not in index_map(idx):  # 건너뛴 파일도 색인 줄이 없으면 더한다
            fm, _ = parse(content)
            line = src_idx.get(name) or f"- [{name}]({name}.md) — {fm.get('description', '')}"
            idx = (idx.rstrip("\n") + "\n" if idx.strip() else "") + line + "\n"
    if idx != orig_idx:
        write(idx_path, idx)
    print(f"import: {len(done)}개 기록, {len(skipped)}개 건너뜀(이미 있음) → {a.memory_dir}")
    if skipped:
        print("  건너뜀:", ", ".join(skipped))
    if bad:
        print("  이름이 올바르지 않아 건너뜀:", ", ".join(bad))
    if want:
        miss = want - {n for n, _ in blocks}
        if miss:
            print("  파일에 없음:", ", ".join(sorted(miss)))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", default=os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd(), help="프로젝트 루트(기본: CLAUDE_PROJECT_DIR 또는 cwd)")
    common.add_argument("--memory-dir", help="메모리 폴더 직접 지정(기본: 프로젝트 경로로 계산)")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("review", parents=[common], help="요약표만 → docs/memory-review.md")
    r.add_argument("--out")
    e = sub.add_parser("export", parents=[common], help="요약표 + 원문 전체 → docs/memory-export-<날짜>.md")
    e.add_argument("--out")
    i = sub.add_parser("import", parents=[common], help="내보내기 파일에서 메모리 되돌리기")
    i.add_argument("file")
    i.add_argument("--names", help="쉼표로 구분한 이름 목록(없으면 전부)")
    i.add_argument("--force", action="store_true", help="이미 있는 파일도 덮어씀")
    a = ap.parse_args()
    a.project = os.path.abspath(a.project)
    a.memory_dir = a.memory_dir or memory_dir(a.project)
    if a.cmd != "import" and not os.path.isdir(a.memory_dir):
        sys.exit(f"오류: 메모리 폴더가 없음: {a.memory_dir}")
    if a.cmd == "review":
        a.out = a.out or os.path.join(a.project, "docs", "memory-review.md")
        cmd_review(a)
    elif a.cmd == "export":
        a.out = a.out or os.path.join(a.project, "docs", f"memory-export-{datetime.date.today().isoformat()}.md")
        cmd_export(a)
    else:
        cmd_import(a)


if __name__ == "__main__":
    main()
