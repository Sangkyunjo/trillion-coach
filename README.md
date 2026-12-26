# trillion코치

Git 이력, 현재 코드, 테스트를 함께 읽고 프로젝트를 이해하도록 돕는 코딩 에이전트 스킬입니다. Codex, Claude Code, OpenCode에서 같은 스킬 폴더를 사용합니다.

- **구조와 의도**를 서비스 역할, 연결, 변경 커밋과 함께 봅니다.
- **실행 흐름**을 입력, 분기, 결과 순서로 따라갑니다. 격리된 Python 테스트에서 실행한 행과 코드를 읽어 예상한 단계를 구별합니다.
- **이해 점검**에서 답하기 어려운 지점의 선행 개념을 확인하고, 다른 예제로 다시 풀어 봅니다.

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
