#!/usr/bin/env python3
"""Read a Git checkout, then compile a grounded lesson to an offline HTML file."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(root, *args, optional=False):
    result = subprocess.run(["git", "--no-optional-locks", "--literal-pathspecs", "-C", str(root),
                             *args], capture_output=True, timeout=30)
    if result.returncode:
        if optional:
            return ""
        raise ValueError(result.stderr.decode(errors="replace").strip() or "Git 명령 실패")
    return result.stdout.decode(errors="replace").rstrip("\n")


def commit(root, rev):
    require(isinstance(rev, str) and bool(rev), "커밋을 지정하세요.")
    return git(root, "rev-parse", "--verify", "--end-of-options", rev + "^{commit}")


def github(root):
    url = git(root, "remote", "get-url", "origin", optional=True)
    match = re.fullmatch(r"(?:https://|(?:ssh://)?git@)github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?/?", url)
    return "https://github.com/" + match[1] if match else ""


def metadata(root):
    return dict(repo=root.name, head=git(root, "rev-parse", "--verify", "HEAD", optional=True),
                branch=git(root, "branch", "--show-current"), github=github(root))


@lru_cache(maxsize=256)
def origin_revision(root, path, revision):
    """Only link code known to be on an origin tracking ref in this checkout."""
    if revision:
        refs = git(root, "for-each-ref", "--format=%(refname)", "--count=1",
                   "--contains", revision, "refs/remotes/origin/")
        return revision if refs else ""
    ref = git(root, "rev-parse", "--verify", "refs/remotes/origin/HEAD", optional=True)
    if not ref:
        ref = git(root, "rev-parse", "--verify", "@{u}", optional=True)
        if not git(root, "rev-parse", "--symbolic-full-name", "@{u}", optional=True).startswith("refs/remotes/origin/"):
            return ""
    if ref and git(root, "rev-parse", "--verify", ref + ":" + path, optional=True) == git(
            root, "rev-parse", "--verify", "HEAD:" + path, optional=True):
        return ref
    return origin_revision(root, path, git(root, "rev-parse", "--verify", "HEAD"))


def inspect(root, paths, limit, base):
    summary = metadata(root)
    names = git(root, "status", "--porcelain=v1", "--untracked-files=normal", "--", *paths).splitlines()
    summary.update(worktree=names[:80], status_count=len(names), commits=[], paired_files=[])
    if not summary["head"]:
        return summary
    scope = commit(root, base) + "..HEAD" if base else "HEAD"
    history = git(root, "log", "--no-merges", "--format=%H%x00%as%x00%s", "-n", str(limit),
                  scope, "--", *paths)
    together = Counter()
    for line in history.split("\n"):
        if not line:
            continue
        sha, date, subject = line.split("\x00", 2)
        files = git(root, "diff-tree", "--root", "-r", "--no-commit-id", "--name-only", "-z", sha)
        files = list(filter(None, files.split("\x00")))
        focused = [f for f in files if any(f == p or f.startswith(p.rstrip("/") + "/") for p in paths)]
        if 1 < len(files) <= 30:
            together.update(set(files) - set(focused))
        summary["commits"].append(dict(rev=sha[:12], date=date, subject=subject[:220],
                                       count=len(files), files=(focused + [f for f in files if f not in focused])[:12]))
    if paths:
        summary["paired_files"] = together.most_common(10)
    return summary


def safe_file(name):
    require(isinstance(name, str) and name and not Path(name).is_absolute() and
            not any(part in ("..", ".git", ".ssh", ".aws") or part.startswith(".env")
                    for part in Path(name).parts) and
            not re.search(r"(?i)(?:^|/)(?:id_rsa|credentials(?:\.\w+)?|secrets?(?:\.\w+)?)$|\.(pem|key|p12)$", name),
            f"코드 파일의 저장소 상대 경로가 필요합니다. {name}")


def local_bytes(root, name):
    safe_file(name)
    path = root / name
    require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= 4_000_000,
            f"링크 또는 대용량 파일을 제외하세요. {name}")
    return path.read_bytes()


@lru_cache(maxsize=256)
def working_file(root, path):
    body = local_bytes(root, path).decode()
    changed = bool(git(root, "status", "--porcelain", "--untracked-files=all", "--", path))
    return body, changed or not git(root, "ls-files", "--", path)


def excerpt(root, source, revision=""):
    match = re.fullmatch(r"(.+):(\d+)(?:-(\d+))?", source)
    require(match, f"경로:시작행-끝행 형식이 필요합니다. {source}")
    path, start, end = match.groups()
    first, last = int(start), int(end or start)
    safe_file(path)
    if revision:
        body = git(root, "show", f"{revision}:{path}")
        changed = False
    else:
        body, changed = working_file(root, path)
    lines = body.splitlines()
    require(1 <= first <= last <= len(lines) and last - first < 16, f"1~16행 안에서 다시 지정하세요. {source}")
    block = lines[first - 1:last]
    require(all(len(line) <= 700 for line in block) and "\0" not in body, f"텍스트 코드를 지정하세요. {path}")
    return dict(path=path, line=first, lines=block, changed=changed,
                rev="" if changed else origin_revision(root, path, revision))


def text_fields(item, *names):
    for key in names:
        require(isinstance(item.get(key), str) and item[key].strip(), f"문자열 필드 필요 → {key}")


def group(item, key, minimum=1):
    values = item.get(key)
    require(isinstance(values, list) and len(values) >= minimum and all(isinstance(v, dict) for v in values),
            f"{key} 배열에 항목이 {minimum}개 이상 필요합니다.")
    return values


def attach_flow(root, directory, flow):
    text_fields(flow, "name", "setup")
    trace = flow.pop("trace", None)
    flow.pop("test", None)
    if trace:
        require(Path(trace).name == trace and trace.endswith(".json"), "실행 기록은 수업과 같은 폴더에 두세요.")
        data = json.loads(local_bytes(directory, trace))
        text_fields(data, "test")
        for path, digest in data["files"].items():
            require(hashlib.sha256(local_bytes(root, path)).hexdigest() == digest,
                    f"추적한 파일이 바뀌었습니다. 다시 실행하세요. {path}")
        flow["test"] = data["test"]
        events = enumerate(data["events"], 1)
    for step in group(flow, "steps", 2):
        text_fields(step, "title", "input", "output", "detail", "source")
        step["code"] = code = excerpt(root, step["source"])
        step.pop("event", None)
        if trace:
            require(code["path"] in data["files"], f"추적 대상이 아닙니다. {step['source']}")
            index = next((i for i, (p, n, _) in events if (p, n) == (code["path"], code["line"])), None)
            require(index, f"테스트에서 이 순서로 실행된 행을 찾을 수 없습니다. {trace} → {step['source']}")
            step["event"] = index


def attach_atlas(root, content):
    a = content["atlas"]
    text_fields(a, "caption", "before", "after", "screenNote")
    def labels(row, size):
        return isinstance(row, list) and len(row) == size and all(
            isinstance(value, str) and value.strip() for value in row)

    require("system" in content and labels(a["columns"], 5), "system과 다섯 개의 열 이름이 필요합니다.")
    ids = set()
    for part in group(a, "components", 2):
        text_fields(part, "id", "name", "group", "location", "purpose", "input", "output", "note")
        require(part["id"] not in ids, "구성 요소 ID가 중복됩니다.")
        ids.add(part["id"])
        for proof in group(part, "proofs"):
            text_fields(proof, "title", "source")
            proof["code"] = excerpt(root, proof["source"])
    if "gateway" in a:
        require(a["gateway"] in ids, "게이트웨이 ID를 확인하세요.")
    if "layers" in a:
        layers = group(a, "layers", 5)
        require(len(layers) == 5, "역할별 구조는 다섯 묶음으로 구성하세요.")
        seen = set()
        for layer in layers:
            text_fields(layer, "title")
            require(isinstance(layer["items"], list) and layer["items"], "역할별 항목을 지정하세요.")
            for row in layer["items"]:
                require(labels(row, 3) and row[0] in ids - seen, "역할별 구성 요소와 중복을 확인하세요.")
                seen.add(row[0])
        require(seen == ids, "역할별 구조에 누락된 구성 요소가 있습니다.")
    for edge in a["links"]:
        require(labels(edge, 3) and edge[0] in ids and edge[1] in ids, f"연결을 확인하세요. {edge}")
    for shortcut in a["shortcuts"]:
        require(labels(shortcut, 2) and shortcut[0] in ids, f"바로가기를 확인하세요. {shortcut}")
    for route in group(a, "routes"):
        text_fields(route, "name", "point", "detail", "icon")
        require(isinstance(route["cells"], list) and len(route["cells"]) == 5 and
                all(labels(c, 2) for c in route["cells"]), "경로마다 5개 단계를 지정하세요.")
        require(isinstance(route["related"], list) and route["related"] and
                set(route["related"]) <= ids and type(route["flow"]) is int and
                0 <= route["flow"] < len(content["flows"]), f"경로의 구성 요소와 실행 추적을 확인하세요. {route['name']}")
    for screen in group(a, "screens"):
        text_fields(screen, "title", "path", "owner", "dest", "note", "source")
        require(screen["owner"] in ids, f"등록되지 않은 담당 서비스입니다. {screen['owner']}")
        screen["code"] = excerpt(root, screen["source"])


def prepare(root, lesson):
    origin_revision.cache_clear()
    working_file.cache_clear()
    content = json.loads(lesson.read_text(encoding="utf-8"))
    text_fields(content, "title", "summary", "context")
    content["meta"] = metadata(root)
    for section in (["system", "map"] if "system" in content else ["map"]):
        for node in group(content, section, 2):
            text_fields(node, "title", "unit", "detail", "source")
            node["code"] = excerpt(root, node["source"])
    for change in group(content, "history", 0):
        text_fields(change, "rev", "title", "why", "kind", "source")
        require(change["kind"] in ("record", "inference", "change"), "이력 근거는 record, change, inference 중 하나입니다.")
        sha = commit(root, change["rev"])
        date, subject = git(root, "show", "-s", "--format=%as%x00%s", sha).split("\x00", 1)
        change.update(rev=sha, date=date, subject=subject, code=excerpt(root, change["source"], sha))
    for flow in group(content, "flows"):
        attach_flow(root, lesson.parent, flow)
    if "atlas" in content:
        attach_atlas(root, content)
    for track in group(content, "tracks"):
        text_fields(track, "name", "explain")
        for level in group(track, "levels", 2):
            text_fields(level, "name", "lesson", "source")
            level["code"] = excerpt(root, level["source"])
            ref = level["read"]
            require(isinstance(ref, list) and len(ref) == 2 and all(isinstance(s, str) and s for s in ref),
                    "read에 자료 제목과 URL을 적으세요.")
            link = urlsplit(ref[1])
            require(link.scheme == "https" and link.hostname and not link.username, "HTTPS 참고자료가 필요합니다.")
            for key in ("check", "retry"):
                q = level[key]
                require(isinstance(q, list) and 4 <= len(q) <= 6 and len(set(q)) == len(q)
                        and all(isinstance(s, str) and s.strip() for s in q),
                        f"{level['name']} → {key}에 질문과 서로 다른 선택지 3~5개가 필요합니다.")
            require(level["check"][0] != level["retry"][0], "재도전에는 다른 상황을 제시하세요.")
    raw = json.dumps(content, ensure_ascii=False, sort_keys=True)
    content["id"] = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return content


def render(data):
    template = (ASSETS / "lesson.html").read_text(encoding="utf-8")
    style = (ASSETS / "lesson.css").read_text(encoding="utf-8")
    script = (ASSETS / "lesson.js").read_text(encoding="utf-8")
    if "atlas" in data:
        style += (ASSETS / "atlas.css").read_text(encoding="utf-8")
        script = script.replace("/*ATLAS*/", (ASSETS / "atlas.js").read_text(encoding="utf-8"))
    template = template.replace("/*STYLE*/", style).replace("/*SCRIPT*/", script)
    return template.replace("__LESSON__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=Path.cwd())
    actions = cli.add_subparsers(dest="action", required=True)
    scan = actions.add_parser("inspect", help="Show commits and local changes")
    scan.add_argument("--path", action="append", default=[], help="Repository-relative path, repeatable")
    scan.add_argument("--base", help="Inspect commits in BASE..HEAD")
    scan.add_argument("--limit", type=int, default=12)
    build = actions.add_parser("build", help="Validate sources and render a lesson")
    build.add_argument("lesson", type=Path)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--replace", action="store_true")
    args = cli.parse_args()
    try:
        root = Path(git(args.repo, "rev-parse", "--show-toplevel")).resolve()
        if args.action == "inspect":
            require(1 <= args.limit <= 100, "limit 범위는 1~100입니다.")
            print(json.dumps(inspect(root, args.path, args.limit, args.base), ensure_ascii=False, indent=2))
        else:
            data = prepare(root, args.lesson.resolve())
            require(args.out.suffix == ".html" and not args.out.is_symlink(), "로컬 .html 출력 경로를 지정하세요.")
            page = render(data)
            with args.out.open("w" if args.replace else "x", encoding="utf-8") as out:
                out.write(page)
            print(args.out.resolve())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.TimeoutExpired) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
