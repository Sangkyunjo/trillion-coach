# 수업 제작

저장소를 읽는 에이전트가 설명과 문제를 쓴다. 스크립트는 Git 조회, 실행 확인, 코드 발췌와 HTML 생성을 담당한다. 한국어 인터페이스이며 수업 본문 언어는 선택할 수 있다.

## 파일과 실행

대상 저장소 루트에서 실행한다. SKILL은 로드한 스킬 위치로 지정한다. 출력은 소스와 분리한 새 폴더에 둔다.

```sh
mkdir -p "$HOME/.local/share/trillion-coach"
D=$(mktemp -d "$HOME/.local/share/trillion-coach/lesson.XXXXXX")
python3 -IB "$SKILL/scripts/coach.py" inspect --path src/example.py
```

관련 테스트를 먼저 읽는다. 외부 작업이 격리된 Python unittest 메서드 하나는 해당 프로젝트 인터프리터로 추적할 수 있다.

```sh
python3 -IB "$SKILL/scripts/trace_test.py" tests.test_example.Case.test_retry src/example.py tests/test_example.py --out "$D/retry.json"
```

- --test-dir 경로를 주면 별도 폴더의 테스트 모듈도 읽는다. 테스트 코드를 실행하므로 신뢰할 수 있는 테스트만 선택한다. 현재 스레드의 지정 파일에서 실행된 행 순서를 수집한다. 병렬 작업·자식 프로세스와 실제 변수 값은 수집 범위 밖이다. fixtures와 assert에서 알 수 있는 값, 모의 객체, 실제 처리 범위를 setup에 밝힌다. 테스트가 통과하고 실행 기록이 있어야 파일을 새로 쓴다.
- JSON의 events는 [경로, 행 번호, 함수명] 순서다. 대표 행을 실행 순으로 골라 steps를 만든다. 추적할 수 없는 경우, 다른 언어와 pytest 전용 환경에서는 trace를 생략하고 코드 기반 예상으로 제공한다. 별도의 실행 결과는 setup에 적는다.
- 스킬이 외부로 코드를 전송하는 절차는 없다. 에이전트가 직접 읽은 안전한 소스와 공개 가능한 예제 값만 포함한다. 출력에는 코드와 커밋 제목이 들어가므로 공유 범위에 주의한다. 개발 이력과 레퍼런스는 클릭할 때만 외부 페이지를 연다.

## lesson.json

아래는 형태를 보여주는 축약 예다. 경로와 SHA, 교육 내용은 저장소에 맞게 바꾼다. 소스는 저장소 루트 기준 UTF-8 파일의 1부터 시작하는 행 또는 연속 16행 이내 범위다. 추적 단계는 **범위 첫 행**이 해당 시점에 실행되어야 한다.

```json
{
  "title":"요청은 언제 저장될까?",
  "summary":"요청을 검증하고 통과한 값만 저장하는 과정을 살펴본다.",
  "context":"이 기능이 전체 시스템에서 맡는 역할과 확인한 범위, 문서와 코드의 차이를 적는다.",
  "map":[
    {"title":"입력 검증","unit":"validate()","detail":"호출자, 조건, 전달값을 설명한다.","source":"src/example.py:10-13","branch":"빈 값은 종료","icon":"filter"},
    {"title":"저장","unit":"save()","detail":"저장 결과가 호출자에게 돌아간다.","source":"src/example.py:18-20","icon":"store"}
  ],
  "history":[
    {"rev":"a1b2c3d","title":"검증 단계 추가","kind":"change","why":"이전 동작과 바뀐 동작, 근거를 적는다.","source":"src/example.py:10-13"}
  ],
  "flows":[
    {"name":"정상 입력","setup":"격리한 대상과 입력을 설명한다.","trace":"retry.json","steps":[
      {"title":"검사","input":"name = Ada","output":"True","detail":"조건이 참이므로 다음 줄로 이동한다.","source":"src/example.py:10-11"},
      {"title":"저장","input":"Ada","output":"id = 1","detail":"테스트 저장소가 식별자를 반환한다.","source":"src/example.py:18"}
    ]}
  ],
  "tracks":[
    {"name":"조기 반환","explain":"조건을 반대로 바꾸면 어떤 값이 저장될까?","levels":[
      {"name":"조건식","source":"src/example.py:10","lesson":"비어 있는 문자열은 조건식에서 거짓으로 평가된다. 따라서 빈 이름은 검증에서 빠진다.",
       "read":["Python 진릿값 검사","https://docs.python.org/ko/3/library/stdtypes.html#truth-value-testing"],
       "check":["빈 문자열의 진릿값은?","거짓","참","예외"],"retry":["공백 한 글자의 진릿값은?","참","거짓","예외"]},
      {"name":"반환과 저장","source":"src/example.py:10-13","lesson":"빈 이름이면 return으로 함수를 끝낸다. 그 아래 저장 호출도 건너뛴다.",
       "read":["Python return","https://docs.python.org/ko/3/reference/simple_stmts.html#the-return-statement"],
       "check":["빈 이름을 주면?","즉시 반환","저장 후 반환","두 번 저장"],"retry":["빈 이름 2개와 유효한 이름 1개를 각각 처리하면 저장 횟수는?","1회","2회","3회"]}
    ]}
  ]
}
```

- 여러 구성 요소를 거치는 기능은 map과 같은 형식으로 최상위 system 배열도 작성한다. 시스템 전체 탭에는 상위 호출자, 대상 기능, 데이터가 전달되는 구성 요소와 검증 지점을 담고, 구현 단계 탭의 map에는 해당 기능 내부를 펼친다.
- map은 보통 3~5개 핵심 역할을 주 경로 순서로 연결한다. branch는 분기 결과나 인계 조건이다. icon은 clock, filter, file, lock, run, store, code 중 선택한다.
- history는 오래된 것부터 작성한다. source는 해당 커밋 시점의 행이다. kind는 기록에 명시된 목적 record, 동작 변화 change, 해석 inference 중 하나다. 근거가 약하면 추정 수준을 표현한다. 이력이 없으면 빈 배열을 쓴다. map, flows, tracks는 현재 작업 트리 기준이다.
- tracks는 설계 의도, 실제 사용 기술, 실행 예측을 나눠 구성한다. 각 levels는 기초부터 적용까지 2~4단계다. check와 retry는 [질문, 정답, 오답, 오답] 순서로 작성한다. 보기는 화면에서 섞인다. 적용부터 진단하고 틀리거나 모르면 한 단계씩 내려간다. 기초를 확인한 뒤 첫 공백부터 lesson을 읽고 retry로 복귀한다. 오답은 실제 오개념을 반영하고 재도전은 새로운 입력으로 만든다. read는 직접 확인한 공식 참고자료와 읽을 지점을 적는다. 근거가 있는 실제 코드와 문제 조건을 일치시킨다.
- 명령 실행 후 출력 HTML을 열어 핵심 상호작용과 줄바꿈을 확인한다. 소스를 고쳐야 할 때는 수업 JSON을 바로잡는다. --replace는 같은 수업을 다시 빌드할 때만 사용한다.

```sh
python3 -IB "$SKILL/scripts/coach.py" build "$D/lesson.json" --out "$D/index.html"
```

## 서비스 지도

웹 서비스가 여럿인 저장소는 수업에 `system`과 `atlas`를 함께 넣으면 자료별 경로, 서비스 연결, 화면 찾기가 추가된다. 하나의 요청만 다룰 때는 기존 형식만 써도 된다. 소스 디렉터리, 웹 백엔드 등록, 사용자 메뉴를 각각 세고 포털의 별칭과 탭별 예외를 조회 코드로 확인한다. 스케줄 등록, 실제 실행, 결과 검증과 사용자 화면 반영을 구분한다.

`atlas` 객체의 항목은 다음과 같다. ID는 구성 요소마다 하나만 쓴다.

- `components`는 구성 요소 2개 이상의 배열이다. 각 객체에 `id`, `name`, `group`, `location`, `purpose`, `input`, `output`, `note` 문자열과 `proofs` 배열을 넣는다. `proofs`에는 `{"title":"요청을 받는 위치","source":"src/api.py:6-12"}`처럼 각 설명의 근거를 한 개 이상 둔다.
- `links`는 `[보내는 ID, 받는 ID, 전달하는 자료나 실행 명령]`의 배열이다. 두 서비스가 같은 표를 쓰는 경우 실제 저장소를 중간에 표시한다. 양방향이면 방향별로 무엇을 보내는지 적는다. `shortcuts`에는 `[ID, 사용자가 할 만한 질문]`을 적는다. 두 항목 모두 빈 배열을 쓸 수 있다.
- `routes`는 한 개 이상의 대표 경로다. 각 객체에는 `name`, `icon`, `point`(핵심 관찰), `detail`(설명), `related`(관련 ID 배열), `flow`(연결할 flows의 0부터 시작하는 순번), `cells`(다섯 쌍의 [표시명, 설명])를 넣는다. 첫 경로는 구현 단계인 map의 사례로 쓴다. 아래는 한 항목의 예다.

```json
{"name":"검색","icon":"store","point":"검색할 때 이미 만들어 둔 색인을 읽는다.",
 "detail":"배치가 색인을 만든 뒤 API가 검색어에 맞는 항목만 고른다.",
 "related":["worker","index","api"],"flow":0,
 "cells":[["문서","입력"],["worker","단어 추출"],["색인","저장"],["api","일치 검사"],["검색 결과","/search"]]}
```

- `columns`에는 다섯 열의 제목을 나열한다. 앞 세 열의 묶음 이름은 `before`, 마지막 두 열은 `after`다. `caption`은 경로를 읽는 방법이다. `systemLabel`과 `mapLabel`로 두 하위 탭 이름을 바꿀 수 있다.
- `screens`는 `title`, `path`, `owner`(담당 ID), `dest`(실제 페이지나 API), `note`, `source`를 포함하는 객체의 배열이다. `screenNote`에 등록 범위와 접근 조건을 쓴다. `gateway`에 게이트웨이 ID를 넣으면 바로가기가 생긴다.
- 선택 항목인 `layers`를 넣으면 역할별 구조가 첫 화면에 나온다. 다섯 묶음으로 구분하기 좋은 경우 사용한다. 앞 세 묶음은 자료 준비 과정, 네 번째는 조회 서비스, 다섯 번째는 사용자 화면이다. 각 묶음은 `{"title":"저장","items":[["index","검색 색인","검색어로 문서 찾기"]]}`처럼 [ID, 표시명, 짧은 역할]을 나열한다. 모든 ID를 정확히 한 번씩 넣는다. 마우스와 키보드로 이웃 관계를 확인하고 각 항목을 눌러 근거 코드까지 확인한다.
