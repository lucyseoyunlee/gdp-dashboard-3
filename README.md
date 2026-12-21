# :earth_americas: GDP dashboard template

A simple Streamlit app showing the GDP of different countries in the world.

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://gdp-dashboard-template.streamlit.app/)

### How to run it on your own machine

1. Install the requirements

   ```
   $ python -m pip install -r requirements.txt
   ```

2. Run the app

   ```
   $ python -m streamlit run streamlit_app.py
   ```

### 계단 오르기 수학 게임

초등학교 4학년 2학기 수학 5단원(다각형) 학습용 계단 오르기 게임은 `app.py`에서 실행할 수 있습니다. Python과 Streamlit만으로 동작하며, 게임 화면은 HTML5 Canvas와 `requestAnimationFrame`으로 그립니다. 캐릭터와 괴물은 외부 이미지 없이 벡터로 렌더링하고, 게임 기록은 실행 폴더의 `leaderboard.json`에 저장됩니다.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

`app.py` 게임에는 Pillow나 matplotlib가 필요하지 않습니다. `pandas`는 기존 GDP 예제 앱에서 사용합니다.

점수 0~5는 학교(초급), 6~13은 하늘(중급), 14 이상은 우주(고급) 구간입니다. 괴물은 단계별로 빨라지며, 우주 구간 속도는 중급 대비 약 1.75~1.95배 범위로 제한됩니다. 문제는 정다각형, 정다각형이 아닌 다각형, 다각형이 아닌 도형을 모눈 위에 표시하며 최근 10문제와 겹치는 변형은 피합니다. 화면에는 괴물과의 거리나 속도를 숫자로 표시하지 않습니다. 하단 답 버튼과 키보드 숫자 `1`, `2`, `3`으로 답을 제출할 수 있습니다.
