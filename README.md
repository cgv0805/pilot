# 파일럿 투자판

나스닥 레버리지 룰 **파일럿 1.0.1**의 판정을 매일 자동으로 계산해 보여 주는 화면입니다. 연구와 기록용이며 투자 권유가 아닙니다.

## 자동으로 하는 일

- 평일 하루 여섯 번과 주말 한 번, GitHub Actions가 `update.py`를 실행합니다. 이미 받은 날은 다시 계산만 하고 넘어갑니다.
- 미국 정규장 **종가가 확정된 날짜만** 씁니다. 서머타임, 휴장일, 조기 마감은 `pilot/cal.py`가 뉴욕 시각으로 처리합니다.
- 배율이 바뀌면 Issue를 만들어 저장소 주인에게 알립니다. 마감 후 12시간이 지나도 판정이 없으면 실행이 실패로 표시됩니다.
- 화면도 스스로 날짜를 확인해, 새 판정이 늦으면 위쪽에 노란 안내를 띄웁니다.

## 자료와 예비 경로

| 자료 | 1순위 | 예비 |
|---|---|---|
| 나스닥100 | Yahoo Finance | 네이버, FRED |
| VIX | Cboe | Yahoo Finance, 네이버, FRED |
| QQQ·QLD·TQQQ | Yahoo Finance | Stock Analysis, 네이버 |
| 국채 금리 | 미 재무부 | FRED |
| 연준 대차대조표 | FRED | 연준 H.4.1 원문 |
| Baa·물가·대출·M2·기업어음·중국 신용 | FRED | FRED API (키를 넣은 경우) |
| 미국 밖 달러 신용 | BIS | 저장값 |
| S&P 500·SOXX·금·달러 | Yahoo Finance | 저장값 |

자료가 하나라도 부족하면 0으로 채우지 않고 직전 판정을 유지하며 무엇을 기다리는지 알립니다.

## 처음 한 번만 하는 설정

1. 저장소 Settings → Pages → Source를 **GitHub Actions**로 바꿉니다.
2. Actions 탭에서 "매일 자동 갱신"을 한 번 실행합니다.
3. (선택) FRED 무료 API 키를 Settings → Secrets and variables → Actions에 `FRED_API_KEY`로 넣습니다.

## 파일

`pilot/engine.py` 판정 룰 · `pilot/fetch.py` 수집 · `pilot/liquidity.py` 유동성 · `pilot/build.py` 화면 자료 · `data/` 저장된 자료와 판정 기록 · `site/` 화면 · `tests/` 시험

시험: `python3 -m unittest discover -s tests -t .`

이 저장소에는 계좌 금액, 비밀번호, API 키를 넣지 않습니다.
