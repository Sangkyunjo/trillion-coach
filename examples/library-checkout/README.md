# 도서관 대출 요청

회원 번호와 도서 번호를 받는 Python 예제입니다. 터미널은 입력을 받고, 대출 함수는 재고에 따라 분기하고, 메모리 저장소는 수량과 대기열을 관리합니다.

| 파일 | 역할 |
| --- | --- |
| [demo.py](demo.py) | 요청을 받고 결과 문장을 출력합니다. |
| [checkout.py](checkout.py) | 도서 등록 여부와 남은 수량으로 처리 결과를 정합니다. |
| [inventory.py](inventory.py) | 재고를 차감하고, 도서별 대기열에 회원을 추가합니다. |
| [test_checkout.py](test_checkout.py) | 대출·대기·재신청·미등록 경로의 결과와 상태를 검사합니다. |

## 실행

저장소 루트에서 실행합니다. 예제는 실행할 때마다 재고와 대기열을 새로 만듭니다.

```sh
python3 examples/library-checkout/demo.py M-01 B-02
python3 -B -m unittest discover -s examples/library-checkout
```

첫 명령은 `B-02 대기 1번`을 출력합니다.

## 구조 지도와 실행 추적

[공개 구조 지도](https://sangkyunjo.github.io/trillion-coach/#architecture)와 [데이터 흐름](https://sangkyunjo.github.io/trillion-coach/#data-flow)을 브라우저에서 바로 체험할 수 있습니다. 대출·대기·미등록 세 경로의 실행 순서를 확인할 수 있습니다. 테스트는 `checkout()`과 출력 함수를 호출합니다. 터미널 인자 처리는 구조 지도에서 코드로 확인합니다.

오프라인에서는 저장소의 [walkthrough/index.html](walkthrough/index.html)을 브라우저에서 엽니다. 같은 버전을 다시 만들려면 [수업 JSON](walkthrough/lesson.json)과 같은 폴더에 있는 실행 기록을 사용합니다.

```sh
output_dir=$(mktemp -d)
python3 -IB skills/trillion코치/scripts/coach.py build \
  examples/library-checkout/walkthrough/lesson.json \
  --out "$output_dir/index.html"
```
