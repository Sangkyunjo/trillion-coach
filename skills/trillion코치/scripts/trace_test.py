#!/usr/bin/env python3
"""Follow one reviewed unittest in the current checkout. Record line numbers only."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unittest
from pathlib import Path


def record(test, files, test_dir=None):
    root = Path.cwd().resolve()
    targets = {}
    hashes = {}
    for file in files:
        path = Path(file).resolve(strict=True)
        name = path.relative_to(root).as_posix()
        targets[str(path)] = name
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    events = []

    def follow(frame, event, arg):
        name = targets.get(frame.f_code.co_filename)
        if name is None:
            return None
        if event == "line" and len(events) < 50000:
            events.append((name, frame.f_lineno, frame.f_code.co_name))
        return follow

    sys.path.insert(0, str(root))
    if test_dir:
        sys.path.insert(0, str(test_dir.resolve()))
    suite = unittest.defaultTestLoader.loadTestsFromName(test)
    if suite.countTestCases() != 1:
        raise ValueError("테스트 메서드 하나를 지정해 주세요.")
    previous = sys.gettrace()
    try:
        sys.settrace(follow)
        result = unittest.TextTestRunner().run(suite)
    finally:
        sys.settrace(previous)
        del sys.path[:2 if test_dir else 1]
    if not result.wasSuccessful() or result.skipped or result.expectedFailures:
        raise ValueError("통과한 테스트의 실행 기록만 저장합니다.")
    if not events or len(events) >= 50000:
        raise ValueError("추적한 행이 없거나 너무 많습니다. 대상 파일과 테스트 범위를 확인하세요.")
    return dict(test=test, files=hashes, events=events)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("test", help="package.module.Class.test_method")
    parser.add_argument("files", nargs="+", help="Python files under the current repository root")
    parser.add_argument("--test-dir", type=Path, help="Optional directory with an isolated unittest fixture")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = record(args.test, args.files, args.test_dir)
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False)
        print(f"{len(data['events'])} events → {args.out}")
    except (ValueError, OSError) as error:
        parser.error(str(error))
