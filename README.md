# trillion코치

Git 이력, 현재 코드, 테스트를 함께 읽고 프로젝트를 이해하도록 돕는 코딩 에이전트 스킬입니다. Codex, Claude Code, OpenCode에서 같은 스킬 폴더를 사용합니다.

- **구조와 의도**를 서비스 역할, 연결, 변경 커밋과 함께 봅니다.
- **실행 흐름**을 입력, 분기, 결과 순서로 따라갑니다. 격리된 Python 테스트에서 실행한 행과 코드를 읽어 예상한 단계를 구별합니다.
- **이해 점검**에서 답하기 어려운 지점의 선행 개념을 확인하고, 다른 예제로 다시 풀어 봅니다.

## 예제로 보는 도서관 대출

작은 Python 도서관에서 회원 `M-01`이 재고가 0권인 `B-02`를 신청합니다. trillion코치는 **어느 코드가 재고를 확인하는지, 왜 대기열로 가는지, 화면에 어떤 결과가 나오는지** 한 요청을 따라 보여 줍니다.

**[구조 지도 체험](https://sangkyunjo.github.io/trillion-coach/#architecture) · [데이터 흐름 체험](https://sangkyunjo.github.io/trillion-coach/#data-flow)** · [샘플 코드와 실행 방법](examples/library-checkout/README.md)

### 구조 지도

터미널 입력 → 대출 판단 → 재고·대기열 → 결과 표시. 단계마다 담당 함수와 근거 코드를 열 수 있습니다.

![도서관 대출 구조 지도. 요청 입력, 대출 판단, 재고·대기열, 결과 표시가 순서대로 연결된다.](examples/library-checkout/walkthrough/architecture.png)

### 데이터 흐름

| 입력 | 실행된 분기 | 사용자에게 표시 |
| --- | --- | --- |
| `B-01` · 재고 1권 | 재고를 1권 차감 | `B-01 대출 완료` |
| `B-02` · 재고 0권 | `M-01`을 대기열에 등록하고 순번 1 반환 | `B-02 대기 1번` |
| `B-99` · 미등록 | 조회 결과가 `None`이므로 즉시 반환 | `B-99 등록된 책 없음` |

아래는 재고가 0권인 경우입니다. 강조된 줄은 예제 테스트에서 실제로 실행됐습니다.

![재고 0권인 도서의 실행 추적. copies == 0 조건에서 reserve를 호출하는 줄이 강조되어 있다.](examples/library-checkout/walkthrough/data-flow.png)

체험 페이지에서는 변경 이력과 문제도 볼 수 있습니다. 샘플을 수정하면 테스트를 거쳐 체험 페이지가 갱신됩니다. [배포 기록](https://github.com/Sangkyunjo/trillion-coach/actions/workflows/demo-pages.yml) [대기 기능을 추가한 커밋](https://github.com/Sangkyunjo/trillion-coach/commit/d5433c6c1f0183856c0bb550bcb111a7ae13b283)

## 설치

Git과 Python 3.9 이상이 필요합니다. 아래 명령으로 저장소를 받은 뒤 사용하는 도구의 스킬 폴더에 `skills/trillion코치`를 복사하거나 연결합니다.

```sh
git clone https://github.com/Sangkyunjo/trillion-coach.git
cd trillion-coach
```

| 도구 | 스킬 폴더 | 요청 예시 |
| --- | --- | --- |
| Codex | `~/.codex/skills/` | `$trillion코치 이 프로젝트의 구조와 대표 요청 하나를 따라가 줘.` |
| Claude Code | `~/.claude/skills/` | `/trillion코치 최근 두 커밋에서 바뀐 흐름을 그림으로 보여 줘.` |
| OpenCode | `~/.config/opencode/skills/` | `trillion코치 스킬로 이 기능을 이해할 수 있게 도와줘.` |

각 도구의 스킬 폴더 안에서 `trillion코치/SKILL.md`가 보이면 됩니다. 설치한 이름은 세 도구에서 확인했습니다. ASCII 이름만 허용하는 스킬 검사기는 이 이름을 거부할 수 있습니다.

## 작동 방식

에이전트가 저장소를 읽고 수업 설명과 문제를 작성합니다. 스크립트는 Git 근거, 선택한 Python 테스트의 실행 기록, 코드 발췌를 검증해 브라우저에서 단독으로 열리는 HTML을 만듭니다. 테스트는 신뢰할 수 있는 격리 환경에서 실행합니다. 생성물에 코드나 커밋 제목이 포함되므로 공유 전에 내용을 확인하세요.

[스킬 지침](skills/trillion코치/SKILL.md) · [수업 데이터 형식과 실행 방법](skills/trillion코치/references/lesson.md)

## Tests

```sh
python3 -IB -m unittest discover -s tests
```

trillion코치 (Trillion Coach) is a shared skill for Codex, Claude Code, and OpenCode. It connects architecture, Git history, test traces, and adaptive exercises in a local interactive walkthrough. The bundled interface is Korean.
