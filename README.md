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

초등학교 3학년 다각형 단원 연습용 게임은 `app.py`에서 실행할 수 있습니다. 처음 실행하면 캐릭터와 괴물 이미지가 `assets/characters/`에 자동으로 만들어지고, 게임 기록은 `leaderboard.json`에 저장됩니다.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

정답 버튼 외에도 키보드 숫자 `1`, `2`, `3`으로 답을 제출할 수 있습니다. 게임에는 제한 시간이 없으며, 오답을 고르면 체력이 줄고 괴물이 더 가까이 다가옵니다.
