---
name: memory-export
description: Claude 메모리 전체를 한 파일(docs/memory-export-<날짜>.md)로 내보내고, 그 파일에서 다른 프로젝트나 다른 PC의 메모리로 되돌린다. 사용자가 "메모리 내보내기", "메모리 백업", "메모리 가져오기", "메모리 복원", "다른 프로젝트로 메모리 옮겨줘"라고 할 때 쓴다. 요약표만 보고 정리할 때는 memory-review.
argument-hint: [export | import <내보내기 파일> [--names 이름,…] [--project 대상 | --memory-dir 폴더]]
---

# Memory export / import

스크립트는 `memory-review` 와 함께 쓰는 `.claude/scripts/memory_tool.py` 다. kit 을 프로젝트에 설치했으면
`.claude/scripts/memory_tool.py`, 사용자 폴더에 설치했으면 `~/.claude/scripts/memory_tool.py` 로 부른다.
아래 명령의 `python3` 는 WSL·Linux·macOS 기준이고, Windows 에서는 `python` 으로 바꿔 부른다.

메모리 위치는 `--project`(기본: 현재 폴더)의 절대 경로에서 계산한다
(`~/.claude/projects/<경로의 영숫자 외 글자를 -로 바꾼 이름>/memory/`). Claude Code 를 돌린 OS 기준이므로
WSL 세션의 메모리는 WSL 홈에, Windows 세션의 메모리는 Windows 홈에 있다. 사용자가 메모리 폴더를 직접
알려 줬거나 계산이 맞지 않으면 `--memory-dir <폴더>` 로 지정한다. export·import 모두 같은 옵션이다.
내보낼 때 폴더가 없으면 스크립트가 오류로 멈추니 옵션을 다시 확인한다.

## 내보내기

```bash
# Windows 에서는 python3 대신 python
python3 .claude/scripts/memory_tool.py export          # → docs/memory-export-<날짜>.md
```

- 1부는 memory-review 와 같은 요약표, 2부는 `MEMORY.md` 색인과 메모리 파일 원문(줄바꿈은 LF 로 통일)을
  블록 단위로 담는다. 요약표의 '낡은 참조' 열은 `--project` 의 파일 기준이라, `--memory-dir` 로 다른
  프로젝트의 메모리를 내보낼 때는 의미가 없다.
- 다른 프로젝트의 메모리를 내보내려면 `--project <경로>`, 파일 위치를 바꾸려면 `--out <파일>`.
- 파일에 메모리 원문이 들어가므로 저장소에 커밋할지는 사용자가 정한다. 옮기는 용도로만 쓰면
  `--out` 으로 저장소 밖에 둔다.
- 끝나면 스크립트가 찍는 개수·경로·크기를 그대로 보고한다.

## 가져오기

```bash
# Windows 에서는 python3 대신 python
python3 .claude/scripts/memory_tool.py import <내보내기 파일>                      # 현재 프로젝트 메모리로
python3 .claude/scripts/memory_tool.py import <내보내기 파일> --project <대상>     # 다른 프로젝트 메모리로
python3 .claude/scripts/memory_tool.py import <내보내기 파일> --memory-dir <폴더>  # 메모리 폴더를 직접 지정
```

- `--project <대상>` 은 대상 프로젝트의 메모리 폴더를 계산해 없으면 만든다. 폴더를 직접 받았으면 `--memory-dir`.
- 이미 있는 이름은 건너뛴다. 덮어쓰기는 사용자가 명시할 때만 `--force` 를 붙인다.
- 일부만 가져오려면 `--names 이름,이름`. 정확한 이름의 쉼표 목록만 받으므로, 사용자가 기준만 말했으면
  (예: `feedback-` 로 시작하는 것) 1부 표에서 맞는 이름을 골라 넣고, 기준이 없으면 1부 표를 보여 주고
  사용자가 고른다.
- `MEMORY.md` 에는 원본 색인의 줄을 원본 순서대로 더하고, 원본 색인에 없던 메모리는 description 으로 줄을 만든다.
- 끝나면 스크립트가 찍는 결과(기록·건너뜀 개수, 있으면 건너뜀·파일에 없음 이름)를 그대로 보고한다.

## 하지 않는 것

- 메모리 원본을 지우거나 고치지 않는다. 삭제는 `memory-review` 절차를 따른다.
- 사용자 요청 없이 `--force` 를 붙이지 않는다.
