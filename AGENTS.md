# AGENTS.md

## 기준 문서
- 현재 동작의 기준은 README.md와 코드다. PRD.md, TASKS.md, CODEX_PROMPT.md는 초기 계획이니 참고만 한다.
- 덱 데이터는 LoLCHESS 수동 스냅샷(data/*.tsv)이다. Riot API 수집, 배치, 스케줄러 코드(riot.py, batch.py, scheduler.py)는 지금 쓰지 않는다. 지우지도 다시 켜지도 않는다.

## 완료 확인
- 백엔드는 `python -m pytest backend -q`, 프론트는 `cd frontend && npm run build`가 둘 다 통과해야 완료다.

## 세트 교체
- UI는 그대로 두고 데이터만 바꾼다. `.env`의 CURRENT_SET_NUMBER를 바꾸고, `load-cdragon`을 다시 실행하고, 새 스냅샷을 `import-lolchess`로 넣는다.

## 금지
- LoLCHESS, OP.GG 같은 사이트를 자동으로 스크래핑하지 않는다.
- 게임 클라이언트 오버레이, LCU·메모리 읽기, 자동 플레이 기능을 넣지 않는다.
- Legend 승률을 표시하지 않는다.
- API 키와 .env를 커밋하지 않는다. README의 Riot 고지문을 지우지 않는다.

## 확인 받을 일
- push, 서비스 재시작, 새 의존성 추가는 사용자 확인 후에만 한다.
- 작업이 끝나면 바뀐 파일과 확인 결과를 짧게 요약한다.