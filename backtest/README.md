# CNPYUSDT.P (OKX, 4h) 백테스트

Pine 전략 `../stars_in_universe_okx.pine`을 1분봉 체결로 재생하는 시뮬레이터입니다.

1. 엔진 패키지(`engine/`)를 이 폴더에 복사하고 `pip install numba pandas`
2. `python fetch_okx.py` (CNPY 4h/1m), `python fetch_peers.py` (비교용 코인)
3. `python optimize.py` (파라미터 탐색), `python validate.py` (엔진 교차검증 및 최종 KPI)

- `sim.py`: 스톱 진입, 트레일링, OCA 체결 / `families.py`: 전략군 탐색용 함수
- 비용 기준: 수수료 0.07% + 슬리피지 0.05% (편도)
4. `python optimize_streak.py`(연속 손절 억제 탐색), `python sensitivity.py`(주변값 검증), `python report.py`(현재 스크립트 설정의 보고서)
5. `python kernel_regression.py` (`../multi_kernel_regression_strategy.pine` 신호 검증)
