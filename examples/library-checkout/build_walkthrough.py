#!/usr/bin/env python3
"""Build the Pages entry point from the public sample and fresh unittest traces."""
from __future__ import annotations

import argparse
import ast
from itertools import groupby
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

SAMPLE = Path(__file__).resolve().parent
REPO = SAMPLE.parents[1]
SKILL = REPO / "skills" / "trillion코치" / "scripts"
sys.path[:0] = [str(SKILL), str(SAMPLE)]
import coach
import trace_test
from demo import EXAMPLE_COPIES, run_request
from inventory import Inventory
from test_checkout import CASES


def sample_path(path: Path) -> str:
    if path.resolve() != path or not path.is_file() or not path.is_relative_to(SAMPLE):
        raise ValueError(f"Example source must be a regular file under {SAMPLE.name}: {path.name}")
    return path.relative_to(REPO).as_posix()


def source_range(selector: str) -> str:
    filename, symbol = selector.split(":", 1)
    path = SAMPLE / filename
    relative = sample_path(path)
    scope = ast.parse(path.read_text(encoding="utf-8"))
    for part in symbol.split("."):
        scopes = [node for node in scope.body
                  if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                  and node.name == part]
        if len(scopes) != 1:
            raise ValueError(f"Expected one definition for {selector}")
        scope = scopes[0]
    if isinstance(scope, ast.ClassDef):
        scope = next((node for node in scope.body if isinstance(node, ast.FunctionDef)), scope)
    return f"{relative}:{scope.lineno}-{min(scope.end_lineno, scope.lineno + 15)}"


def case_steps(method: str, events: list) -> list:
    case = CASES[method]
    request = case.request
    stock = EXAMPLE_COPIES.get(request.book_id)
    request_label = f"{request.member_id} · {request.book_id}"
    stock_label = "없음 (None)" if stock is None else f"{stock}권"
    inventory = Inventory(EXAMPLE_COPIES)
    decision, message = run_request(request, inventory)
    result = decision.status if decision.position is None else f"{decision.status} · {decision.position}번"

    # Only the request itself. Fixture initialization and later assertions are
    # useful to validate results and don't belong on the request path.
    start = next(i for i, (file, _, func) in enumerate(events)
                 if Path(file).name == "demo.py" and func == "run_request")
    end = next(i for i, (file, _, _) in enumerate(events[start:], start)
               if Path(file).name == "test_checkout.py")
    groups = [(file, func, [line for _, line, _ in rows])
              for (file, func), rows in groupby(events[start:end], key=lambda event: (event[0], event[2]))]

    steps = []
    for index, (file, func, lines) in enumerate(groups):
        first = lines[0]
        last = min(max(lines), first + 8)
        following = groups[index + 1][1] if index + 1 < len(groups) else ""
        if func == "run_request":
            title, input_, output, detail = (
                ("요청 전달", request_label, "checkout() 호출", "터미널에서 받은 도서와 회원 번호를 넘깁니다.")
                if index == 0 else
                ("출력 함수 호출", result, "show() 호출", "대출 결과를 출력 함수에 넘깁니다.")
            )
        elif func == "available":
            title, input_, output, detail = "재고 조회", request.book_id, stock_label, "도서 번호로 남은 수량을 읽습니다."
        elif func == "checkout" and following in {"reserve", "lend"}:
            waiting = following == "reserve"
            title = "대기 분기" if waiting else "대출 분기"
            input_, output = stock_label, f"{following}() 호출"
            detail = "재고가 0권이라 대기 등록으로 갑니다." if waiting else "대출할 책이 있어 재고를 차감합니다."
            source_lines = (REPO / file).read_text(encoding="utf-8").splitlines()
            guards = [line for line in lines if source_lines[line - 1].lstrip().startswith("if ")]
            if guards:
                first = guards[-1]
        elif func == "checkout" and following == "available":
            title, input_, output, detail = "재고 조회 요청", request_label, "available() 호출", "저장소에 도서 번호를 넘깁니다."
        elif func == "checkout" and following == "run_request":
            title, input_, output, detail = ("처리 결과 반환", request.book_id, result,
                                            "요청에 해당하는 상태를 돌려줍니다.")
        elif func == "reserve":
            title, input_, output, detail = ("대기열 등록", request_label, f"{decision.position}번",
                                            "회원이 대기열에 없으면 추가한 뒤 순번을 구합니다.")
        elif func == "lend":
            title, input_, output, detail = "재고 차감", stock_label, f"{inventory.available(request.book_id)}권", "대출한 한 권을 재고에서 뺍니다."
        elif func == "show":
            title, input_, output, detail = "출력 문구", result, message, "테스트가 이 문구를 확인했습니다."
        else:
            title, input_, output, detail = f"{func}()", request_label, result, "이 요청에서 실행된 코드입니다."
        steps.append(dict(title=title, input=input_, output=output, detail=detail,
                          source=f"{file}:{first}-{max(first, last)}"))
    return steps


def render() -> str:
    os.chdir(REPO)
    template = SAMPLE / "walkthrough" / "lesson-template.json"
    lesson = json.loads(template.read_text(encoding="utf-8"))
    relative_sample = SAMPLE.relative_to(REPO)
    for change in lesson["history"]:
        path = Path(change["source"].rsplit(":", 1)[0])
        if not path.is_relative_to(relative_sample) or ".." in path.parts:
            raise ValueError("History examples must cite the public sample.")
    for block in (lesson["system"], lesson["map"], *(track["levels"] for track in lesson["tracks"])):
        for row in block:
            row["source"] = source_range(row["source"])

    # Read only sample source files. Pages receives the generated HTML.
    targets = [sample_path(path) for path in sorted(SAMPLE.glob("*.py")) if path.name != Path(__file__).name]
    with TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        lesson["flows"] = []
        for method, case in CASES.items():
            test = f"test_checkout.CheckoutTest.{method}"
            trace = trace_test.record(test, targets, SAMPLE)
            trace_file = method + ".json"
            (work / trace_file).write_text(json.dumps(trace), encoding="utf-8")
            stock = EXAMPLE_COPIES.get(case.request.book_id)
            name = case.label if stock is None else f"{stock}권 · {case.label}"
            lesson["flows"].append(dict(
                name=name,
                setup=f"{case.request.member_id}의 {case.request.book_id} 요청",
                trace=trace_file,
                steps=case_steps(method, trace["events"]),
            ))

        config = work / "lesson.json"
        config.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
        page = coach.render(coach.prepare(REPO, config))

    # Keep both existing README fragment links. Find the target step in each
    # build because its position can change when checkout gains a new call.
    flow_index = next(i for i, case in enumerate(CASES.values()) if case.decision.status == "waitlisted")
    steps = lesson["flows"][flow_index]["steps"]
    step_index = next((i for i, step in enumerate(steps) if step["title"] == "대기 분기"), 0)
    links = f"""
<script>
(() => {{
  function openExample() {{
    if (location.hash === "#data-flow") {{
      document.querySelector('nav [data-do="tab:2"]').click();
      document.querySelector('#page [data-do="flow:{flow_index}"]').click();
      document.querySelector('#page .steps [data-do="step:{step_index}"]').click();
    }} else if (location.hash === "#architecture") {{
      document.querySelector('nav [data-do="tab:0"]').click();
    }}
  }}
  window.addEventListener("hashchange", openExample);
  openExample();
}})();
</script>
"""
    page = page.replace("</body>", links + "</body>", 1)
    for marker in ("/Users/", "/Volumes/", "/home/runner/"):
        if marker.casefold() in page.casefold():
            raise ValueError("Non-demo content in the Pages artifact")
    return page


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="New or empty directory for index.html")
    args = cli.parse_args()
    out = args.out.absolute()
    out.mkdir(parents=True, exist_ok=True)
    if out.is_symlink() or any(out.iterdir()):
        cli.error("Output directory must be empty and use a regular path.")
    (out / "index.html").write_text(render(), encoding="utf-8")
    print(out / "index.html")


if __name__ == "__main__":
    main()
