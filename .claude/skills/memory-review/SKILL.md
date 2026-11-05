---
name: memory-review
description: Claude 메모리를 검토용 요약표(docs/memory-review.md)로 추출한다. 사용자가 "메모리 검토", "메모리 목록 뽑아줘", "메모리 정리하자"라고 할 때, 또는 메모리에서 항목을 지운 뒤 표를 다시 만들 때 쓴다. 지우는 건 사용자가 이름으로 지정할 때만 한다.
argument-hint: [없음 — 선택: 지울 메모리 이름 목록]
---

# Memory review

스크립트는 `memory-export` 와 함께 쓰는 `.claude/scripts/memory_tool.py` 다. kit 을 프로젝트에 설치했으면
`.claude/scripts/memory_tool.py`, 사용자 폴더에 설치했으면 `~/.claude/scripts/memory_tool.py` 로 부른다.
아래 명령의 `python3` 는 WSL·Linux·macOS 기준이고, Windows 에서는 `python` 으로 바꿔 부른다.

현재 프로젝트의 메모리 전체를 한 줄 요약표로 뽑아 `docs/memory-review.md` 에 쓴다. 사용자는 표를 보고
지울 항목을 이름으로 지정하고, 지운 뒤 표를 다시 만든다.

## 절차

1. 표 생성:
   ```bash
   # Windows 에서는 python3 대신 python. 옵션은 review 뒤에 둔다
   python3 .claude/scripts/memory_tool.py review
   python3 .claude/scripts/memory_tool.py review --project <경로>      # 다른 프로젝트의 메모리
   python3 .claude/scripts/memory_tool.py review --memory-dir <폴더>   # 메모리 폴더를 직접 지정
   ```
   메모리 위치는 `--project`(기본: 현재 폴더)의 절대 경로에서 계산한다. 사용자가 메모리 폴더를 직접
   알려 줬거나 계산이 맞지 않으면(예: WSL 세션의 메모리) `--memory-dir`. 폴더가 없으면 스크립트가
   오류로 멈추니 옵션을 다시 확인한다.
   표를 만들었으면 표 경로와 메모리 개수를 보고한다.
2. 사용자가 이름을 지정해 삭제를 요청하면(스킬 인자로 받은 이름도 같다): 그 파일을 열어 본문에 결정·금지·미결 항목이 있으면 그 내용을
   들어 한 번 되묻고, 상태 기록뿐이면 바로 지운다. 지우는 것은 표 머리의 '원본' 폴더 안 `<이름>.md` 와
   `MEMORY.md` 에서 `](<이름>.md)` 를 담은 줄이다. 다른 메모리 본문의 `[[이름]]` 링크는 그대로 둔다.
   끝나면 1을 **같은 옵션으로** 다시 실행한다.
3. 지웠으면 지운 이름과 남은 개수만 보고한다. 되물은 뒤 보류 중이면 보류한 이름과 그 이유를 보고한다.

## 표의 '낡은 참조' 열

본문이 가리키는 `docs/`·`apps/`·`packages/` 경로 중 지금 없는 것의 수다. 숫자가 있으면 그 메모리가
사라진 문서나 코드를 전제로 하고 있다는 신호이므로 삭제·갱신 후보로 본다.

⚠ 기준은 `--project`(기본: 현재 폴더)의 파일이다. 두 경우에 오탐이 난다.

- `--memory-dir` 로 다른 프로젝트의 메모리를 보면서 `--project` 를 안 주면 현재 폴더 기준이라 열 전체가
  의미 없다. 그 프로젝트를 `--project` 로 함께 주거나 열을 무시한다.
- 다른 브랜치에만 있는 앱(예: `apps/admin` 은 dev-admin 에만)을 가리키는 메모리는 본체에서 돌리면 낡은
  것으로 잘못 잡힌다. 그런 메모리는 해당 워크트리에서 다시 확인한다.

## 하지 않는 것

- 사용자 지정 없이 메모리를 지우거나 고치지 않는다.
- 원문 전체 내보내기는 `memory-export` 스킬이 맡는다.
