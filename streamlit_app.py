import streamlit as st
import pandas as pd
import math
from pathlib import Path

# Set the title and favicon that appear in the Browser's tab bar.
st.set_page_config(
    page_title='GDP dashboard',
    page_icon=':earth_americas:', # This is an emoji shortcode. Could be a URL too.
)

# -----------------------------------------------------------------------------
# Declare some useful functions.

@st.cache_data
def get_gdp_data():
    """Grab GDP data from a CSV file.

    This uses caching to avoid having to read the file every time. If we were
    reading from an HTTP endpoint instead of a file, it's a good idea to set
    a maximum age to the cache with the TTL argument: @st.cache_data(ttl='1d')
    """

    # Instead of a CSV on disk, you could read from an HTTP endpoint here too.
    DATA_FILENAME = Path(__file__).parent/'data/gdp_data.csv'
    raw_gdp_df = pd.read_csv(DATA_FILENAME)

    MIN_YEAR = 1960
    MAX_YEAR = 2022

    # The data above has columns like:
    # - Country Name
    # - Country Code
    # - [Stuff I don't care about]
    # - GDP for 1960
    # - GDP for 1961
    # - GDP for 1962
    # - ...
    # - GDP for 2022
    #
    # ...but I want this instead:
    # - Country Name
    # - Country Code
    # - Year
    # - GDP
    #
    # So let's pivot all those year-columns into two: Year and GDP
    gdp_df = raw_gdp_df.melt(
        ['Country Code'],
        [str(x) for x in range(MIN_YEAR, MAX_YEAR + 1)],
        'Year',
        'GDP',
    )

    # Convert years from string to integers
    gdp_df['Year'] = pd.to_numeric(gdp_df['Year'])

    return gdp_df

gdp_df = get_gdp_data()

# -----------------------------------------------------------------------------
# Draw the actual page

# Set the title that appears at the top of the page.
'''
# :earth_americas: GDP dashboard

Browse GDP data from the [World Bank Open Data](https://data.worldbank.org/) website. As you'll
notice, the data only goes to 2022 right now, and datapoints for certain years are often missing.
But it's otherwise a great (and did I mention _free_?) source of data.
'''

# Add some spacing
''
''

min_value = gdp_df['Year'].min()
max_value = gdp_df['Year'].max()

from_year, to_year = st.slider(
    'Which years are you interested in?',
    min_value=min_value,
    max_value=max_value,
    value=[min_value, max_value])

countries = gdp_df['Country Code'].unique()

if not len(countries):
    st.warning("Select at least one country")

selected_countries = st.multiselect(
    'Which countries would you like to view?',
    countries,
    ['DEU', 'FRA', 'GBR', 'BRA', 'MEX', 'JPN'])

''
''
''

# Filter the data
filtered_gdp_df = gdp_df[
    (gdp_df['Country Code'].isin(selected_countries))
    & (gdp_df['Year'] <= to_year)
    & (from_year <= gdp_df['Year'])
]

st.header('GDP over time', divider='gray')

''

st.line_chart(
    filtered_gdp_df,
    x='Year',
    y='GDP',
    color='Country Code',
)

''
''


first_year = gdp_df[gdp_df['Year'] == from_year]
last_year = gdp_df[gdp_df['Year'] == to_year]

st.header(f'GDP in {to_year}', divider='gray')

''

cols = st.columns(4)

for i, country in enumerate(selected_countries):
    col = cols[i % len(cols)]

    with col:
        first_gdp = first_year[first_year['Country Code'] == country]['GDP'].iat[0] / 1000000000
        last_gdp = last_year[last_year['Country Code'] == country]['GDP'].iat[0] / 1000000000

        if math.isnan(first_gdp):
            growth = 'n/a'
            delta_color = 'off'
        else:
            growth = f'{last_gdp / first_gdp:,.2f}x'
            delta_color = 'normal'

        st.metric(
            label=f'{country} GDP',
            value=f'{last_gdp:,.0f}B',
            delta=growth,
            delta_color=delta_color
        )
import base64
import html as html_lib
import json
import math
import random
import time
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).parent
LEADERBOARD_FILE = ROOT / "leaderboard.json"
SCENE_TICK_SECONDS = 0.2
INITIAL_HP = 3
STAGE_THRESHOLDS = {"초급": 0, "중급": 6, "고급": 14}
CHASE_SPEEDS = {"초급": 0.12, "중급": 0.15, "고급": 0.28}
MAX_MONSTER_SPEED = 0.2925
ROTATIONS = (0, math.pi / 12, math.pi / 6, math.pi / 4)
SHAPE_SCALES = (0.84, 0.92, 1.0, 1.08)

CHARACTERS = {
    "노란 후드 탐험가": "explorer",
    "민트 로봇": "robot",
    "주황 고양이 러너": "cat",
    "보라 우주소년": "spaceboy",
}

STAGES = [
    {"name": "초급", "place": "학교", "minimum": STAGE_THRESHOLDS["초급"]},
    {"name": "중급", "place": "하늘", "minimum": STAGE_THRESHOLDS["중급"]},
    {"name": "고급", "place": "우주", "minimum": STAGE_THRESHOLDS["고급"]},
]


def regular_polygon(sides, rotation=0.0, radius=0.34):
    """정다각형의 꼭짓점을 모눈 도형용 0~1 좌표로 만듭니다."""
    return [
        (
            0.5 + radius * math.cos(-math.pi / 2 + rotation + 2 * math.pi * index / sides),
            0.5 + radius * math.sin(-math.pi / 2 + rotation + 2 * math.pi * index / sides),
        )
        for index in range(sides)
    ]


ANSWER_LABELS = [
    "1. 정다각형",
    "2. 정다각형이 아닌 다각형",
    "3. 다각형이 아닌 것",
]


def validate_shape(shape):
    """도형의 좌표가 모눈 범위 안에 있는지 확인합니다."""
    points = shape.get("points", [])
    if points and len(points) < (2 if shape["kind"] in {"open", "curved"} else 3):
        raise ValueError(f"{shape['id']} 도형의 꼭짓점이 부족합니다.")
    for x, y in points:
        if not (math.isfinite(x) and math.isfinite(y) and 0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError(f"{shape['id']} 도형의 좌표가 모눈 범위를 벗어났습니다.")
    if any(not math.isfinite(shape[key]) or shape[key] <= 0 for key in ("radius", "rx", "ry") if key in shape):
        raise ValueError(f"{shape['id']} 도형의 크기가 올바르지 않습니다.")


def _rotate_and_scale(points, rotation, scale):
    cosine, sine = math.cos(rotation), math.sin(rotation)
    transformed = []
    for x, y in points:
        x, y = (x - 0.5) * scale, (y - 0.5) * scale
        transformed.append((0.5 + x * cosine - y * sine, 0.5 + x * sine + y * cosine))
    return transformed


def _shape(family, detail, answer, kind, rotation_index, scale_index, points=None, **geometry):
    rotation = ROTATIONS[rotation_index]
    scale = SHAPE_SCALES[scale_index]
    signature = json.dumps(
        [family, detail, rotation_index, scale_index],
        ensure_ascii=True,
        separators=(",", ":"),
    )
    shape = {
        "id": signature,
        "signature": signature,
        "kind": kind,
        "answer": answer,
        "rotation": rotation,
        "scale": scale,
        **geometry,
    }
    if points is not None:
        shape["points"] = _rotate_and_scale(points, rotation, scale)
    validate_shape(shape)
    return shape


def generate_question():
    """유형과 변형 파라미터를 조합해 새 모눈 도형 문제를 만듭니다."""
    rotation_index = random.randrange(len(ROTATIONS))
    scale_index = random.randrange(len(SHAPE_SCALES))

    answer = random.randrange(3)
    if answer == 0:
        family = random.choice(("square", "regular"))
        if family == "square":
            side_cells = random.choice((2, 3, 4, 5))
            half_side = side_cells / 20
            points = [
                (0.5 - half_side, 0.5 - half_side),
                (0.5 + half_side, 0.5 - half_side),
                (0.5 + half_side, 0.5 + half_side),
                (0.5 - half_side, 0.5 + half_side),
            ]
            return _shape("square", side_cells, 0, "polygon", 0, 2, points=points)
        sides = random.choice((3, 5, 6, 8))
        radius = random.choice((0.29, 0.32, 0.35, 0.37))
        points = regular_polygon(sides, radius=radius)
        return _shape(
            "regular",
            sides,
            0,
            "polygon",
            rotation_index,
            scale_index,
            points=points,
        )

    if answer == 1:
        family = random.choice(("rectangle", "parallelogram", "rhombus", "trapezoid", "concave", "irregular"))
        if family == "rectangle":
            width, height = random.choice((0.48, 0.56, 0.64)), random.choice((0.26, 0.34, 0.42))
            detail = f"{width:.2f}x{height:.2f}"
            points = [
                (0.5 - width / 2, 0.5 - height / 2),
                (0.5 + width / 2, 0.5 - height / 2),
                (0.5 + width / 2, 0.5 + height / 2),
                (0.5 - width / 2, 0.5 + height / 2),
            ]
        elif family == "parallelogram":
            width, height, shear = random.choice((0.5, 0.58)), random.choice((0.32, 0.42)), random.choice((0.04, 0.07, 0.1))
            detail = f"{width:.2f}:{height:.2f}:{shear:.2f}"
            points = [
                (0.5 - width / 2 + shear, 0.5 - height / 2),
                (0.5 + width / 2 + shear, 0.5 - height / 2),
                (0.5 + width / 2 - shear, 0.5 + height / 2),
                (0.5 - width / 2 - shear, 0.5 + height / 2),
            ]
        elif family == "rhombus":
            half_width, half_height = random.choice((0.18, 0.23, 0.28)), random.choice((0.25, 0.31, 0.37))
            detail = f"{half_width:.2f}:{half_height:.2f}"
            points = [
                (0.5, 0.5 - half_height),
                (0.5 + half_width, 0.5),
                (0.5, 0.5 + half_height),
                (0.5 - half_width, 0.5),
            ]
        elif family == "trapezoid":
            top_width, bottom_width = random.choice((0.24, 0.32, 0.4)), random.choice((0.56, 0.64, 0.72))
            height, shift = random.choice((0.3, 0.38, 0.46)), random.choice((-0.06, 0.0, 0.06))
            detail = f"{top_width:.2f}:{bottom_width:.2f}:{height:.2f}:{shift:.2f}"
            points = [
                (0.5 - top_width / 2 + shift, 0.5 - height / 2),
                (0.5 + top_width / 2 + shift, 0.5 - height / 2),
                (0.5 + bottom_width / 2, 0.5 + height / 2),
                (0.5 - bottom_width / 2, 0.5 + height / 2),
            ]
        elif family == "concave":
            detail, points = random.choice(
                (
                    ("arrow", [(0.2, 0.3), (0.55, 0.3), (0.55, 0.18), (0.82, 0.5), (0.55, 0.82), (0.55, 0.7), (0.2, 0.7)]),
                    ("dart", [(0.2, 0.25), (0.8, 0.25), (0.52, 0.48), (0.8, 0.75), (0.2, 0.75)]),
                    ("L", [(0.2, 0.2), (0.48, 0.2), (0.48, 0.52), (0.8, 0.52), (0.8, 0.8), (0.2, 0.8)]),
                    ("notch", [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.62, 0.8), (0.5, 0.52), (0.38, 0.8), (0.2, 0.8)]),
                )
            )
        else:
            seed = random.randrange(16)
            sides = random.choice((5, 6, 7))
            detail = f"{sides}:{seed}"
            rng = random.Random(seed + sides * 100)
            angles = sorted(2 * math.pi * index / sides + rng.uniform(-0.15, 0.15) for index in range(sides))
            points = []
            for angle in angles:
                radius = rng.uniform(0.23, 0.36)
                points.append((0.5 + radius * math.cos(angle), 0.5 + radius * math.sin(angle)))
        return _shape(
            family,
            detail,
            1,
            "polygon",
            rotation_index,
            scale_index,
            points=points,
        )

    family = random.choice(("circle", "ellipse", "semicircle", "sector", "crescent", "open", "crossed", "curved", "line_arc"))
    if family == "circle":
        radius = random.choice((0.24, 0.28, 0.32, 0.36))
        return _shape("circle", radius, 2, "circle", 0, scale_index, radius=radius)
    if family == "ellipse":
        rx, ry = random.choice((0.28, 0.32, 0.36)), random.choice((0.16, 0.2, 0.24))
        return _shape("ellipse", f"{rx:.2f}:{ry:.2f}", 2, "ellipse", rotation_index, scale_index, rx=rx, ry=ry)
    if family == "semicircle":
        return _shape("semicircle", "half", 2, "semicircle", rotation_index, scale_index, radius=0.34)
    if family == "sector":
        sweep = random.choice((math.pi / 3, math.pi / 2, 2 * math.pi / 3, math.pi))
        return _shape("sector", round(sweep, 3), 2, "sector", rotation_index, scale_index, radius=0.34, sweep=sweep)
    if family == "crescent":
        offset = random.choice((0.08, 0.12, 0.16, 0.2))
        return _shape("crescent", offset, 2, "crescent", rotation_index, scale_index, offset=offset)
    if family == "open":
        detail, points = random.choice(
            (
                ("zigzag", [(0.2, 0.68), (0.38, 0.3), (0.58, 0.68), (0.8, 0.3)]),
                ("steps", [(0.2, 0.7), (0.2, 0.48), (0.5, 0.48), (0.5, 0.25), (0.8, 0.25)]),
                ("wave", [(0.18, 0.55), (0.35, 0.3), (0.52, 0.55), (0.68, 0.3), (0.82, 0.55)]),
            )
        )
    elif family == "crossed":
        detail, points = random.choice(
            (
                ("bowtie", [(0.2, 0.25), (0.8, 0.75), (0.2, 0.75), (0.8, 0.25), (0.2, 0.25)]),
                ("star-cross", [(0.5, 0.18), (0.72, 0.8), (0.18, 0.42), (0.82, 0.42), (0.28, 0.8), (0.5, 0.18)]),
            )
        )
    elif family == "curved":
        detail = random.choice(("arch", "shallow", "deep", "reverse"))
        control_y = {"arch": 0.2, "shallow": 0.32, "deep": 0.45, "reverse": 0.82}[detail]
        points = [(0.2, 0.7), (0.5, control_y), (0.8, 0.7)]
    elif family == "line_arc":
        detail = random.choice(("arch", "wide", "narrow"))
        return _shape("line_arc", detail, 2, "line_arc", rotation_index, scale_index, radius=0.3)
    else:
        raise RuntimeError(f"지원하지 않는 도형 유형입니다: {family}")
    return _shape(family, detail, 2, family, rotation_index, scale_index, points=points)


def next_question(history):
    recent = set(history[-10:])
    for _ in range(500):
        question = generate_question()
        if question["signature"] not in recent:
            return question, (history + [question["signature"]])[-10:]
    raise RuntimeError("최근 문제와 겹치지 않는 새 도형 문제를 만들지 못했습니다.")


def character_svg_data_uri(style):
    """외부 파일 없이 팔다리가 있는 캐릭터 미리보기 SVG를 만듭니다."""
    colors = {
        "explorer": ("#f6c94a", "#e87543", "#345078", "#f0b47c", "#e7a835"),
        "robot": ("#8fe0c6", "#36a58e", "#44617c", "#ddfff5", "#f5c64c"),
        "cat": ("#ee984b", "#4d89c7", "#315a83", "#f8c99e", "#f5cf54"),
        "spaceboy": ("#b995e8", "#7054b8", "#3b4d88", "#f0c8a9", "#8fe4ff"),
    }
    fur, shirt, pants, skin, accent = colors[style]
    headwear = {
        "explorer": (
            '<path d="M48 113Q45 30 120 30t72 83l-21 25H69z" fill="#f6c94a" stroke="#1E293B" stroke-width="7"/>'
            '<path d="M57 83h126v25H57z" fill="#e7a835" stroke="#1E293B" stroke-width="6"/>'
        ),
        "robot": (
            '<path d="M120 43V24m-12 0h24" stroke="#1E293B" stroke-width="7" stroke-linecap="round"/>'
            '<circle cx="120" cy="18" r="10" fill="#f5c64c" stroke="#1E293B" stroke-width="5"/>'
            '<rect x="45" y="58" width="150" height="112" rx="30" fill="' + fur + '" stroke="#1E293B" stroke-width="7"/>'
        ),
        "cat": (
            '<path d="M51 92 59 32l48 42m26 0 48-42 8 60" fill="' + fur + '" stroke="#1E293B" stroke-width="7" stroke-linejoin="round"/>'
        ),
        "spaceboy": (
            '<ellipse cx="120" cy="103" rx="83" ry="73" fill="#8fe4ff" fill-opacity=".72" stroke="#1E293B" stroke-width="8"/>'
            '<path d="M77 67q39-46 83 0l-9 22H85z" fill="#7054b8" stroke="#1E293B" stroke-width="6"/>'
            '<path d="M43 112h18m118 0h18" stroke="#1E293B" stroke-width="8" stroke-linecap="round"/>'
        ),
    }[style]
    head = (
        '<rect x="67" y="69" width="106" height="82" rx="23" fill="' + "#d9fff3"
        + '" stroke="#1E293B" stroke-width="7"/>'
        if style == "robot"
        else '<ellipse cx="120" cy="108" rx="59" ry="49" fill="' + skin + '" stroke="#1E293B" stroke-width="7"/>'
    )
    face = (
        '<rect x="86" y="94" width="16" height="22" rx="7" fill="#1E293B"/>'
        '<rect x="138" y="94" width="16" height="22" rx="7" fill="#1E293B"/>'
        '<path d="M101 129h38" stroke="' + accent + '" stroke-width="8" stroke-linecap="round"/>'
        if style == "robot"
        else '<ellipse cx="102" cy="105" rx="8" ry="11" fill="white"/><ellipse cx="139" cy="105" rx="8" ry="11" fill="white"/>'
        '<circle cx="104" cy="108" r="4" fill="#1E293B"/><circle cx="140" cy="108" r="4" fill="#1E293B"/>'
        '<path d="M108 128q12 11 24 0" fill="none" stroke="#1E293B" stroke-width="4" stroke-linecap="round"/>'
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 300">'
        '<g fill="none" stroke="#1E293B" stroke-width="17" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m101 196-20 39-8 39m66-78 20 39 8 39"/>'
        '<path d="m82 132-28 25 12 34m92-59 28 25-12 34"/></g>'
        '<circle cx="82" cy="157" r="8" fill="' + accent + '" stroke="#1E293B" stroke-width="4"/>'
        '<circle cx="158" cy="157" r="8" fill="' + accent + '" stroke="#1E293B" stroke-width="4"/>'
        '<path d="M65 269h26q9 0 11 10v7H61zM149 269h26q9 0 11 10v7h-41z" fill="#34445a" stroke="#1E293B" stroke-width="5" stroke-linejoin="round"/>'
        '<rect x="77" y="151" width="86" height="70" rx="18" fill="' + shirt + '" stroke="#1E293B" stroke-width="7"/>'
        '<path d="M98 220h44v18H98z" fill="' + pants + '" stroke="#1E293B" stroke-width="5"/>'
        + headwear + head + face
        + '<path d="M111 170h18" stroke="' + accent + '" stroke-width="7" stroke-linecap="round"/>'
        + '</svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def inject_arcade_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Jua&display=swap');
        :root { --ink:#1E293B; --sun:#FFD166; --mint:#8FE0C6; --paper:#FFFDF5; }
        html, body, [class*="css"] {
            font-family:"Jua","Fredoka","Black Han Sans","Trebuchet MS",sans-serif;
            font-variant-numeric:tabular-nums;
        }
        .stApp {
            background-color:#9bdff0;
            background-image:
                radial-gradient(ellipse at 10% 12%,rgba(255,255,255,.82) 0 5%,transparent 5.5%),
                radial-gradient(ellipse at 18% 18%,rgba(255,255,255,.72) 0 4%,transparent 4.5%),
                radial-gradient(circle at 88% 14%,rgba(255,239,160,.8) 0 3%,transparent 3.5%),
                radial-gradient(circle at 83% 19%,rgba(255,255,255,.9) 0 1px,transparent 2px),
                radial-gradient(circle at 91% 27%,rgba(255,255,255,.8) 0 1px,transparent 2px),
                linear-gradient(128deg,#FFE9B0 0 25%,#9BDFF0 25% 63%,#767BC5 63% 100%);
            background-attachment:fixed;
        }
        [data-testid="stHeader"] { background:rgba(255,255,255,.12); }
        [data-testid="stAppViewContainer"] { background:transparent; }
        .main .block-container { max-width:1100px; padding-top:1.6rem; padding-bottom:3rem; }
        h1,h2,h3,p,label,button { font-family:"Jua","Fredoka","Trebuchet MS",sans-serif !important; }
        h1,h2,h3 { color:var(--ink); }
        [data-testid="stTextInput"] input {
            border:3px solid var(--ink); border-radius:14px; background:var(--paper);
            box-shadow:0 4px 0 var(--ink); font-size:1.08rem;
        }
        .stButton>button {
            min-height:46px; border:3px solid var(--ink); border-radius:14px;
            background:#FFD166; color:var(--ink); font-weight:700;
            box-shadow:0 6px 0 var(--ink); transition:transform .12s,box-shadow .12s,filter .12s;
        }
        .stButton>button:hover { border-color:var(--ink); color:var(--ink); filter:brightness(1.04); transform:translateY(-2px); }
        .stButton>button:active { transform:translateY(4px); box-shadow:0 2px 0 var(--ink); }
        .stButton>button[kind="primary"] { background:#A8E6A1; }
        .stButton>button:disabled { opacity:1; background:#F8D56A; color:var(--ink); }
        [data-testid="stAlert"] {
            border:3px solid var(--ink); border-radius:16px; background:var(--paper);
            color:var(--ink); box-shadow:0 5px 0 var(--ink);
        }
        [data-testid="stMetricValue"] { font-variant-numeric:tabular-nums; }
        .arcade-hero {
            position:relative; isolation:isolate; overflow:hidden; min-height:260px; margin:0 0 1.2rem;
            display:flex; flex-direction:column; justify-content:center; align-items:center;
            border:4px solid var(--ink); border-radius:28px; text-align:center;
            background:linear-gradient(128deg,#FFE39A 0 34%,#9DE5EE 34% 68%,#7479C5 68%);
            box-shadow:0 8px 0 var(--ink);
        }
        .arcade-hero:before {
            content:""; position:absolute; z-index:-1; width:150px; height:150px; right:8%; top:12%;
            border:5px solid var(--ink); border-radius:50%; background:#FFD166;
            box-shadow:inset -12px -10px 0 rgba(230,151,49,.24);
        }
        .arcade-hero:after {
            content:""; position:absolute; z-index:-1; left:-3%; bottom:-43px; width:106%; height:104px;
            background:linear-gradient(90deg,#78b66c 0 34%,#6ac7d2 34% 68%,#4f528e 68%);
            border-top:4px solid var(--ink); transform:rotate(-2deg);
        }
        .hero-copy { padding:24px 18px 34px; }
        .hero-kicker { margin:0; color:#34445a; font:700 14px "Fredoka","Trebuchet MS",sans-serif; letter-spacing:.18em; }
        .hero-title {
            margin:3px 0 0; color:#fff; font:700 clamp(38px,7vw,72px)/.98 "Fredoka","Jua",sans-serif;
            letter-spacing:.02em; -webkit-text-stroke:2px var(--ink);
            text-shadow:4px 5px 0 var(--ink),7px 8px 0 rgba(30,41,59,.12);
        }
        .hero-subtitle { margin:10px 0 14px; color:var(--ink); font-size:22px; }
        .stage-ribbon { display:flex; justify-content:center; align-items:center; gap:9px; flex-wrap:wrap; }
        .stage-badge {
            min-width:118px; padding:7px 12px; border:3px solid var(--ink); border-radius:999px;
            background:var(--paper); box-shadow:0 4px 0 var(--ink); color:var(--ink); font-size:15px;
        }
        .stage-badge.school { background:#FFE6A5; }
        .stage-badge.sky { background:#D5F6FF; }
        .stage-badge.space { background:#E2D9FF; }
        .stage-arrow { color:var(--ink); font-size:22px; font-weight:bold; }
        .guide-panel {
            margin:14px 0 20px; padding:16px; border:3px solid var(--ink); border-radius:20px;
            background:var(--paper); box-shadow:0 6px 0 var(--ink);
        }
        .guide-title { margin:0 0 10px; color:var(--ink); font-size:20px; }
        .guide-row {
            display:grid; grid-template-columns: minmax(128px, .34fr) 1fr; gap:8px;
            padding:10px 12px; border-top:2px dashed #D6DEE8; color:var(--ink);
        }
        .guide-row:first-of-type { border-top:0; }
        .guide-label { font-weight:700; }
        .guide-copy { line-height:1.55; }
        .guide-copy strong { color:#334E86; }
        @media(max-width:600px) {
            .guide-row { grid-template-columns:1fr; gap:2px; padding:9px 4px; }
        }
        .section-kicker { margin:.6rem 0 .4rem; color:var(--ink); font-size:1.2rem; }
        .character-card {
            min-height:205px; padding:12px 8px 8px; border:3px solid var(--ink); border-radius:20px;
            background:var(--paper); text-align:center; box-shadow:0 6px 0 var(--ink);
            transition:transform .18s,box-shadow .18s;
        }
        .character-card img { width:100px; height:120px; object-fit:contain; }
        .character-card .runner-tag { display:block; color:#617087; font:700 11px "Fredoka",sans-serif; letter-spacing:.12em; }
        .character-card .runner-name { display:block; margin-top:3px; color:var(--ink); font-size:16px; }
        .character-card.is-selected {
            border-color:#D99A00; box-shadow:0 6px 0 var(--ink),0 0 0 4px #FFD166,0 0 22px rgba(255,209,102,.9);
            animation:runner-bounce .72s ease-in-out infinite alternate;
        }
        @keyframes runner-bounce { from { transform:translateY(0) } to { transform:translateY(-5px) } }
        .arcade-scoreboard {
            --stage:#FFD166; padding:20px; border:4px solid var(--ink); border-radius:26px;
            background:linear-gradient(145deg,var(--paper),var(--stage)); box-shadow:0 8px 0 var(--ink);
        }
        .arcade-scoreboard.sky { --stage:#9DE5EE; }
        .arcade-scoreboard.space { --stage:#C9B9F4; }
        .scoreboard-top { display:flex; align-items:center; justify-content:space-between; gap:12px; }
        .reason-ribbon,.zone-ribbon,.rank-medal {
            display:inline-block; padding:8px 14px; border:3px solid var(--ink); border-radius:999px;
            background:#fff; box-shadow:0 4px 0 var(--ink); color:var(--ink); font-weight:700;
        }
        .reason-ribbon { background:#FF9B79; }
        .zone-ribbon { background:#D5F6FF; }
        .score-layout { display:flex; align-items:center; justify-content:center; gap:22px; padding:10px; text-align:center; }
        .score-avatar { width:100px; height:125px; object-fit:contain; }
        .score-label { display:block; color:#475569; font:700 14px "Fredoka",sans-serif; letter-spacing:.14em; }
        .score-number { color:var(--ink); font:700 clamp(58px,10vw,92px)/1 "Fredoka","Jua",sans-serif; font-variant-numeric:tabular-nums; text-shadow:3px 4px 0 #fff; }
        .score-unit { color:var(--ink); font-size:22px; }
        .rank-medal { margin:8px; background:#FFE17D; font-size:20px; }
        .personal-message { margin:12px 4px 0; color:var(--ink); font-size:20px; text-align:center; }
        .hall-title { margin:22px 0 8px; color:var(--ink); font-size:25px; }
        .leaderboard { overflow:hidden; border:3px solid var(--ink); border-radius:18px; background:#FFFDF5; box-shadow:0 6px 0 var(--ink); }
        .leaderboard-scroll { max-height:480px; overflow:auto; }
        .leader-row,.leader-head {
                    display:grid; grid-template-columns:58px 1.05fr 1.1fr 64px 1fr 1.1fr 1.35fr;
            align-items:center; gap:8px; padding:10px 12px; color:var(--ink);
        }
        .leader-head { background:#CBEFF2; font-weight:700; border-bottom:3px solid var(--ink); }
        .leader-row { border-bottom:1px solid #D9DFE8; }
        .leader-row:last-child { border-bottom:0; }
        .leader-row.top-one { background:#FFF0B8; font-weight:700; }
        .leader-row.top-two { background:#EEF2F7; }
        .leader-row.top-three { background:#F9E2D4; }
        .leader-rank { font-size:18px; font-variant-numeric:tabular-nums; }
        @media(max-width:700px) {
            .main .block-container { padding:1rem .7rem 2rem; }
            .arcade-hero { min-height:235px; }
            .arcade-hero:before { width:90px; height:90px; right:4%; }
            .leader-row,.leader-head { grid-template-columns:42px 1fr 54px 1fr 1fr; font-size:12px; }
            .leader-row>*:nth-child(6),.leader-row>*:nth-child(7),.leader-head>*:nth-child(6),.leader-head>*:nth-child(7) { display:none; }
            .score-layout { gap:8px; }
            .score-avatar { width:76px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_launcher_hero():
    st.markdown(
        """
        <section class="arcade-hero">
          <div class="hero-copy">
            <p class="hero-kicker">ARCADE MATH RUNNER</p>
            <h1 class="hero-title">POLYGON STAIRS</h1>
            <p class="hero-subtitle">다각형 계단런</p>
            <div class="stage-ribbon">
              <span class="stage-badge school">▤ 학교 옥상</span>
              <span class="stage-arrow">➜</span>
              <span class="stage-badge sky">☁ 하늘 구름</span>
              <span class="stage-arrow">➜</span>
              <span class="stage-badge space">✦ 별빛 우주</span>
            </div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def current_stage(score):
    return max((stage for stage in STAGES if score >= stage["minimum"]), key=lambda item: item["minimum"])


def build_canvas_game_html(game_state):
    """게임 화면을 외부 이미지 없이 Canvas와 requestAnimationFrame으로 렌더링합니다."""
    config = json.dumps(game_state, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    template = r"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Jua&display=swap');
*{box-sizing:border-box}html,body{margin:0;padding:0;background:transparent;font-family:'Jua','Fredoka','Trebuchet MS',sans-serif}
canvas{display:block;width:100%;height:auto;border:3px solid #1E293B;border-radius:20px;box-shadow:0 6px 0 #1E293B;outline:none;background:#fff}
</style></head>
<body><canvas id="game" width="1080" height="620" tabindex="0" aria-label="계단 오르기 Canvas 게임"></canvas>
<script>
const GAME=__GAME_DATA__;
const canvas=document.getElementById("game");
const ctx=canvas.getContext("2d",{alpha:false});
canvas.addEventListener("pointerdown",()=>canvas.focus());
const W=canvas.width,H=canvas.height;
const styles={
  explorer:{fur:"#f6c94a",shirt:"#e87543",pants:"#345078",skin:"#f0b47c",shoe:"#34445a"},
  robot:{fur:"#8fe0c6",shirt:"#36a58e",pants:"#44617c",skin:"#ddfff5",shoe:"#34445a"},
  cat:{fur:"#ee984b",shirt:"#4d89c7",pants:"#315a83",skin:"#f8c99e",shoe:"#34445a"},
  spaceboy:{fur:"#b995e8",shirt:"#7054b8",pants:"#3b4d88",skin:"#f0c8a9",shoe:"#34445a"},
  monster:{fur:"#8f4bc1",shirt:"#71369e",pants:"#572c78",skin:"#8f4bc1",shoe:"#4d2868"}
};
const answerLabels=[
  "1. 정다각형",
  "2. 정다각형이 아닌 다각형",
  "3. 다각형이 아닌 것"
];
let playerStep=GAME.playerStep;
let monsterStep=GAME.monsterStep;
let cameraStep=GAME.cameraStep;
let monsterTravel=0;
let gameElapsed=GAME.elapsedSeconds;
let lastFrame=performance.now();
let transitionStart=lastFrame;
const jumpOnLoad=GAME.visualFromPlayer<GAME.playerStep;
let lastZone=zoneFor(cameraStep);
let bannerUntil=0;

function clamp(v,min,max){return Math.max(min,Math.min(max,v))}
function lerp(a,b,t){return a+(b-a)*t}
function ease(a,b,t){const p=clamp((t-a)/(b-a),0,1);return p*p*(3-2*p)}
function zoneFor(step){
  return step<GAME.thresholds.intermediate?"학교":step<GAME.thresholds.advanced?"하늘":"우주";
}
function speedAt(step,elapsed){
  const intermediate=GAME.thresholds.intermediate,advanced=GAME.thresholds.advanced;
  let base;
  if(step<intermediate){
    return GAME.speeds.beginner;
  }
  if(step<advanced){
    const progress=(step-intermediate)/(advanced-intermediate-1);
    base=GAME.speeds.intermediate+.01*Math.pow(progress,1.25);
    return base*(elapsed%5.2<.28?1.005:1);
  }
  base=GAME.speeds.advanced+Math.min(step-advanced,12)*.001;
  return Math.min(base*(elapsed%4.5<.3?1.02:1),GAME.speedCap);
}
function weights(step){
  const school=1-ease(5,7,step),space=ease(13,15,step);
  return {school:school,sky:1-school-space,space:space};
}
function mixHex(a,b,t){
  const aa=parseInt(a.slice(1),16),bb=parseInt(b.slice(1),16);
  const r=Math.round(lerp((aa>>16)&255,(bb>>16)&255,t));
  const g=Math.round(lerp((aa>>8)&255,(bb>>8)&255,t));
  const bl=Math.round(lerp(aa&255,bb&255,t));
  return "rgb("+r+","+g+","+bl+")";
}
function trackY(worldStep,cameraStep){return 430-(worldStep-cameraStep)*46}
function drawZoneBand(cameraStep,startStep,endStep,drawProps){
  const y1=trackY(startStep,cameraStep),y2=trackY(endStep,cameraStep);
  const top=Math.max(0,Math.min(y1,y2)),bottom=Math.min(H,Math.max(y1,y2));
  if(bottom<=top)return;
  ctx.save();ctx.beginPath();ctx.rect(0,top,W,bottom-top);ctx.clip();
  drawProps(top,bottom);
  ctx.restore();
}
function drawSchoolProps(cameraStep){
  drawZoneBand(cameraStep,-5,GAME.thresholds.intermediate,(top,bottom)=>{
    const wallY=top+24;
    ctx.fillStyle="#a5ce82";ctx.fillRect(0,Math.max(top,bottom-82),W,82);
    ctx.fillStyle="#8b6045";ctx.fillRect(50,wallY,300,150);
    ctx.fillStyle="#b6e3ed";ctx.fillRect(63,wallY+13,274,124);
    ctx.fillStyle="#f8f2d9";ctx.fillRect(193,wallY+13,10,124);ctx.fillRect(63,wallY+70,274,10);
    const boardY=wallY+25;
    ctx.fillStyle="#8b6045";ctx.fillRect(745,boardY,230,130);
    ctx.fillStyle="#385a42";ctx.fillRect(758,boardY+12,204,106);
    ctx.strokeStyle="#fff";ctx.lineWidth=4;ctx.strokeRect(758,boardY+12,204,106);
    ctx.fillStyle="#6ca454";
    for(let i=0;i<10;i++){const x=(i*111+25)%W;ctx.beginPath();ctx.ellipse(x,bottom-36+(i%3)*5,12,6,0,0,Math.PI*2);ctx.fill()}
  });
}
function drawSkyProps(cameraStep,now){
  drawZoneBand(cameraStep,GAME.thresholds.intermediate,GAME.thresholds.advanced,(top,bottom)=>{
    const height=bottom-top,drift=(now*.018+cameraStep*13)%1300;
    ctx.fillStyle="#ffd96d";ctx.beginPath();ctx.arc(870,top+height*.27,42,0,Math.PI*2);ctx.fill();
    function cloud(x,y,s){
      ctx.fillStyle="rgba(255,255,255,.94)";ctx.beginPath();
      ctx.ellipse(x,y+12,42*s,20*s,0,0,Math.PI*2);
      ctx.ellipse(x-22*s,y+5,23*s,20*s,0,0,Math.PI*2);
      ctx.ellipse(x+20*s,y,28*s,28*s,0,0,Math.PI*2);ctx.fill();
    }
    cloud((130+drift)%1200,top+height*.34,1);
    cloud((510+drift*.7)%1200,top+height*.62,.8);
    cloud((890+drift*.45)%1200,top+height*.77,1.1);
    const px=(620+now*.04)%1250,py=top+height*.53;
    ctx.fillStyle="#f7fbff";ctx.strokeStyle="#3979a1";ctx.lineWidth=2;
    ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(px+75,py);ctx.lineTo(px+112,py+12);ctx.lineTo(px+75,py+23);ctx.lineTo(px,py+23);ctx.closePath();ctx.fill();ctx.stroke();
    ctx.beginPath();ctx.moveTo(px+26,py);ctx.lineTo(px+43,py-22);ctx.lineTo(px+58,py);ctx.fillStyle="#3979a1";ctx.fill();
  });
}
function drawSpaceProps(cameraStep,now){
  drawZoneBand(cameraStep,GAME.thresholds.advanced,GAME.thresholds.advanced+12,(top,bottom)=>{
    const height=bottom-top;
    for(let i=0;i<100;i++){
      const x=(i*197+31)%W,y=top+((i*113+Math.floor(now*.012))%Math.max(1,height));
      const r=1+(i%3)*.65;ctx.fillStyle=i%7===0?"#ffe990":"#ffffff";
      ctx.globalAlpha=.45+(i%5)*.11;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
    }
    ctx.globalAlpha=1;
    const planetY=top+height*.47;
    ctx.fillStyle="#493e91";ctx.beginPath();ctx.arc(860,planetY,118,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#e9a1ad";ctx.beginPath();ctx.arc(860,planetY,78,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#f3c1a8";ctx.beginPath();ctx.arc(842,planetY-18,46,0,Math.PI*2);ctx.fill();
    ctx.strokeStyle="rgba(219,202,255,.75)";ctx.lineWidth=12;ctx.beginPath();ctx.ellipse(255,top+height*.58,90,25,-.35,0,Math.PI*2);ctx.stroke();
    ctx.fillStyle="#8877c8";ctx.beginPath();ctx.arc(255,top+height*.58,48,0,Math.PI*2);ctx.fill();
  });
}
function paintBackground(step,now){
  const w=weights(step);
  ctx.clearRect(0,0,W,H);
  let base=mixHex("#fff0cf","#79c6ef",w.sky/(w.school+w.sky||1));
  base=mixHex(base,"#393567",w.space);
  const gradient=ctx.createLinearGradient(0,0,0,H);
  gradient.addColorStop(0,base);
  gradient.addColorStop(1,mixHex(base,"#ffffff",w.school*.24+w.sky*.2));
  ctx.fillStyle=gradient;ctx.fillRect(0,0,W,H);
  drawSchoolProps(step);
  drawSkyProps(step,now);
  drawSpaceProps(step,now);
}
function drawSpeedLines(amount,now){
  if(amount<=.01)return;
  ctx.save();ctx.globalAlpha=amount*.28;ctx.strokeStyle="#fff";ctx.lineWidth=1+amount*.5;
  const count=3+Math.round(amount*5);
  for(let i=0;i<count;i++){
    const x=(i*151+now*(.22+amount*.25))%(W+80)-40;
    const y=(i*83+now*(.14+amount*.2))%H;
    ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x-36-amount*34,y+18+amount*20);ctx.stroke();
  }
  ctx.restore();
}
function drawWarningVignette(amount){
  if(amount<=.01)return;
  const gradient=ctx.createRadialGradient(W/2,H/2,Math.min(W,H)*.22,W/2,H/2,Math.max(W,H)*.72);
  gradient.addColorStop(0,"rgba(150,0,20,0)");
  gradient.addColorStop(1,"rgba(170,0,24,"+(amount*.2)+")");
  ctx.fillStyle=gradient;ctx.fillRect(0,0,W,H);
}
function drawGridShape(shape,x,y,w,h){
  const side=Math.min(w,h),gx=x+(w-side)/2,gy=y+(h-side)/2,cell=side/10;
  ctx.save();ctx.beginPath();ctx.rect(gx,gy,side,side);ctx.clip();
  ctx.fillStyle="#fff";ctx.fillRect(gx,gy,side,side);
  for(let i=0;i<=10;i++){
    ctx.strokeStyle=i%5===0?"#aebfd0":"#dce6ef";
    ctx.lineWidth=i%5===0?1.8:1;
    ctx.beginPath();ctx.moveTo(gx+i*cell,gy);ctx.lineTo(gx+i*cell,gy+side);ctx.stroke();
    ctx.beginPath();ctx.moveTo(gx,gy+i*cell);ctx.lineTo(gx+side,gy+i*cell);ctx.stroke();
  }
  const left=gx,top=gy,sw=side,sh=side;
  const centerX=gx+side/2,centerY=gy+side/2;
  const curvedKinds=["circle","ellipse","semicircle","sector","crescent","line_arc"];
  ctx.beginPath();
  if(curvedKinds.includes(shape.kind)){
    const scale=shape.scale||1,radius=(shape.radius||.3)*side;
    ctx.save();ctx.translate(centerX,centerY);ctx.rotate(shape.rotation||0);ctx.scale(scale,scale);
    if(shape.kind==="circle")ctx.arc(0,0,radius,0,Math.PI*2);
    else if(shape.kind==="ellipse")ctx.ellipse(0,0,shape.rx*side,shape.ry*side,0,0,Math.PI*2);
    else if(shape.kind==="semicircle"){
      ctx.arc(0,0,radius,Math.PI,0);ctx.lineTo(-radius,0);ctx.closePath();
    }else if(shape.kind==="sector"){
      const start=-(shape.sweep||Math.PI/2)/2,end=-start;
      ctx.moveTo(0,0);ctx.lineTo(radius*Math.cos(start),radius*Math.sin(start));
      ctx.arc(0,0,radius,start,end);ctx.closePath();
    }else if(shape.kind==="crescent"){
      const offset=shape.offset||.12;
      ctx.moveTo(-side*.2,-side*.27);ctx.arc(-side*.02,0,side*.32,-2.15,2.15);
      ctx.quadraticCurveTo(side*offset,side*.04,-side*.2,-side*.27);ctx.closePath();
    }else{
      ctx.moveTo(-radius,side*.18);ctx.lineTo(-radius,0);
      ctx.arc(0,0,radius,Math.PI,0);ctx.lineTo(radius,side*.18);
    }
    if(["circle","ellipse","semicircle","sector","crescent"].includes(shape.kind)){
      ctx.fillStyle="rgba(67,145,220,.2)";ctx.fill();
    }
    ctx.strokeStyle="#2563a6";ctx.lineWidth=Math.max(2,side/80);ctx.lineJoin="round";ctx.stroke();
    ctx.restore();
  }else{
    const p=shape.points||[];
    if(p.length){
      ctx.moveTo(left+p[0][0]*sw,top+p[0][1]*sh);
      if(shape.kind==="curved"&&p.length>=3){
        ctx.quadraticCurveTo(left+p[1][0]*sw,top+p[1][1]*sh,left+p[2][0]*sw,top+p[2][1]*sh);
      }else{
        for(let i=1;i<p.length;i++)ctx.lineTo(left+p[i][0]*sw,top+p[i][1]*sh);
      }
      if(shape.kind==="polygon")ctx.closePath();
      if(shape.kind==="polygon"){ctx.fillStyle="rgba(67,145,220,.2)";ctx.fill()}
      ctx.strokeStyle="#2563a6";ctx.lineWidth=Math.max(2,side/80);ctx.lineJoin="round";ctx.stroke();
    }
  }
  ctx.strokeStyle="#8296aa";ctx.lineWidth=1.5;ctx.strokeRect(gx,gy,side,side);
  ctx.restore();
}
function drawLimb(x,y,a1,a2,l1,l2,color,width){
  const ex=x+Math.cos(a1)*l1,ey=y+Math.sin(a1)*l1;
  const hx=ex+Math.cos(a2)*l2,hy=ey+Math.sin(a2)*l2;
  ctx.strokeStyle="#1E293B";ctx.lineWidth=width+4;ctx.lineCap="round";
  ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(ex,ey);ctx.lineTo(hx,hy);ctx.stroke();
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(ex,ey);ctx.lineTo(hx,hy);ctx.stroke();
  ctx.fillStyle=color;ctx.beginPath();ctx.arc(ex,ey,width*.42,0,Math.PI*2);ctx.fill();
  return {x:hx,y:hy};
}
function drawPerson(x,groundY,style,phase,scale,monster,squash){
  const c=styles[style];ctx.save();ctx.translate(x,groundY);ctx.scale(scale*(1+(1-squash)*.1),scale*squash);
  const swing=Math.sin(phase),stride=Math.cos(phase);
  const legColor=style==="robot"?c.pants:c.fur;
  drawLimb(-9,-42,Math.PI/2+stride*.7,Math.PI/2-swing*.7,24,22,legColor,11);
  drawLimb(9,-42,Math.PI/2-stride*.7,Math.PI/2+swing*.7,24,22,legColor,11);
  ctx.fillStyle="#1E293B";ctx.beginPath();ctx.ellipse(-22+stride*9,-1,14,7,-.12,0,Math.PI*2);ctx.fill();
  ctx.beginPath();ctx.ellipse(22-stride*9,-1,14,7,.12,0,Math.PI*2);ctx.fill();
  ctx.fillStyle=c.shoe;ctx.beginPath();ctx.ellipse(-22+stride*9,-2,10,4,-.12,0,Math.PI*2);ctx.fill();
  ctx.beginPath();ctx.ellipse(22-stride*9,-2,10,4,.12,0,Math.PI*2);ctx.fill();
  drawLimb(-17,-82,Math.PI/2-swing*.85,Math.PI/2+swing,22,19,c.fur,10);
  drawLimb(17,-82,Math.PI/2+swing*.85,Math.PI/2-swing,22,19,c.fur,10);
  ctx.fillStyle=c.shirt;ctx.strokeStyle="#1E293B";ctx.lineWidth=4;
  ctx.beginPath();ctx.roundRect(-22,-94,44,55,12);ctx.fill();ctx.stroke();
  ctx.fillStyle=c.pants;ctx.fillRect(-21,-47,42,12);
  ctx.fillStyle="#f4d36a";ctx.beginPath();ctx.arc(0,-75,3,0,Math.PI*2);ctx.fill();
  ctx.fillStyle=c.fur;ctx.strokeStyle="#1E293B";ctx.lineWidth=4;
  if(style==="robot"){
    ctx.strokeStyle="#1E293B";ctx.lineWidth=6;ctx.beginPath();ctx.moveTo(0,-145);ctx.lineTo(0,-155);ctx.stroke();
    ctx.fillStyle="#f5c64c";ctx.beginPath();ctx.arc(0,-158,6,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle=c.fur;ctx.beginPath();ctx.roundRect(-33,-146,66,58,15);ctx.fill();ctx.stroke();
    ctx.fillStyle="#ddfff5";ctx.beginPath();ctx.roundRect(-25,-136,50,36,9);ctx.fill();ctx.stroke();
  }else if(style==="explorer"){
    ctx.fillStyle="#f6c94a";ctx.beginPath();ctx.ellipse(0,-116,39,35,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle=c.skin;ctx.beginPath();ctx.ellipse(0,-115,29,26,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle="#e7a835";ctx.beginPath();ctx.roundRect(-35,-143,70,12,6);ctx.fill();ctx.stroke();
  }else if(style==="spaceboy"){
    ctx.fillStyle="rgba(143,228,255,.55)";ctx.beginPath();ctx.ellipse(0,-116,39,35,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle=c.skin;ctx.beginPath();ctx.ellipse(0,-115,28,25,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle="#7054b8";ctx.beginPath();ctx.moveTo(-26,-127);ctx.lineTo(-20,-146);ctx.lineTo(-5,-132);ctx.lineTo(8,-149);ctx.lineTo(27,-125);ctx.closePath();ctx.fill();ctx.stroke();
  }else if(monster){
    ctx.beginPath();ctx.moveTo(-31,-124);ctx.lineTo(-36,-145);ctx.lineTo(-17,-135);ctx.lineTo(-7,-153);ctx.lineTo(5,-136);ctx.lineTo(23,-151);ctx.lineTo(31,-122);ctx.closePath();ctx.fill();ctx.stroke();
    ctx.beginPath();ctx.ellipse(0,-115,34,29,0,0,Math.PI*2);ctx.fill();ctx.stroke();
  }else{
    ctx.beginPath();ctx.moveTo(-26,-119);ctx.lineTo(-23,-151);ctx.lineTo(-4,-134);ctx.closePath();ctx.fill();ctx.stroke();
    ctx.beginPath();ctx.moveTo(26,-119);ctx.lineTo(23,-151);ctx.lineTo(4,-134);ctx.closePath();ctx.fill();ctx.stroke();
    ctx.fillStyle=c.fur;ctx.beginPath();ctx.ellipse(0,-115,32,28,0,0,Math.PI*2);ctx.fill();ctx.stroke();
  }
  if(monster){
    ctx.fillStyle="#ffdf52";ctx.beginPath();ctx.ellipse(-11,-118,7,9,0,0,Math.PI*2);ctx.ellipse(11,-118,7,9,0,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#332144";ctx.beginPath();ctx.arc(-10,-117,3,0,Math.PI*2);ctx.arc(12,-117,3,0,Math.PI*2);ctx.fill();
    ctx.strokeStyle="#42214f";ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(-19,-131);ctx.lineTo(-6,-127);ctx.moveTo(19,-131);ctx.lineTo(6,-127);ctx.stroke();
    ctx.fillStyle="#fff";ctx.beginPath();ctx.moveTo(-7,-99);ctx.lineTo(-3,-92);ctx.lineTo(0,-99);ctx.lineTo(4,-92);ctx.lineTo(8,-99);ctx.fill();
  }else if(style==="robot"){
    ctx.fillStyle="#1E293B";ctx.beginPath();ctx.arc(-11,-119,4,0,Math.PI*2);ctx.arc(11,-119,4,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#f5c64c";ctx.beginPath();ctx.arc(-11,-120,1.5,0,Math.PI*2);ctx.arc(11,-120,1.5,0,Math.PI*2);ctx.fill();
    ctx.strokeStyle="#1E293B";ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(-8,-105);ctx.lineTo(8,-105);ctx.stroke();
  }else{
    ctx.fillStyle="#fff";ctx.beginPath();ctx.ellipse(-11,-118,6,8,0,0,Math.PI*2);ctx.ellipse(11,-118,6,8,0,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#242032";ctx.beginPath();ctx.arc(-10+stride*1.5,-117,2.6,0,Math.PI*2);ctx.arc(12+stride*1.5,-117,2.6,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#49343b";ctx.beginPath();ctx.arc(0,-105,3,0,Math.PI*2);ctx.fill();
    ctx.strokeStyle="#49343b";ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(0,-104,8,.2,Math.PI-.2);ctx.stroke();
  }
  ctx.restore();
}
function drawStairs(camera,now,monster,player,speed,stress){
  const w=weights(camera);
  const tread=mixHex(mixHex("#f4c38f","#b9e8fb",w.sky/(w.school+w.sky||1)),"#a69be2",w.space);
  const face=mixHex(mixHex("#c98653","#5489b0",w.sky/(w.school+w.sky||1)),"#6258a0",w.space);
  for(let step=Math.floor(camera)-4;step<=Math.ceil(camera)+4;step++){
    const x=520+(step-camera)*132,y=430-(step-camera)*46;
    if(x<-170||x>W+30||y<-80||y>H+40)continue;
    ctx.fillStyle=face;ctx.strokeStyle="#1E293B";ctx.lineWidth=2.5;
    ctx.beginPath();ctx.moveTo(x-12,y+15);ctx.lineTo(x+116,y+15);ctx.lineTo(x+116,y+62);ctx.lineTo(x-12,y+62);ctx.closePath();ctx.fill();ctx.stroke();
    ctx.fillStyle=tread;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+132,y);ctx.lineTo(x+116,y+15);ctx.lineTo(x-12,y+15);ctx.closePath();ctx.fill();ctx.stroke();
  }
  const monsterShake=Math.sin(now*(.035+stress*.02))*stress*4;
  const monsterX=520+(monster-camera)*132+49+monsterShake,monsterY=430-(monster-camera)*46;
  if(stress>.18){
    ctx.save();ctx.globalAlpha=stress*.18;ctx.fillStyle="#f15b5b";ctx.strokeStyle="#d83b4b";ctx.lineWidth=3;
    ctx.beginPath();ctx.ellipse(monsterX,monsterY-68,46,74,0,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.restore();
  }
  const trailCount=1+Math.round(stress);
  for(let trail=trailCount;trail>=1;trail--){
    ctx.save();ctx.globalAlpha=stress*.1*(trailCount-trail+1);
    drawPerson(monsterX-trail*(4+stress*4),monsterY,"monster",now*.012-trail*.2,.63,true,1);
    ctx.restore();
  }
  const jump=jumpOnLoad?Math.max(0,1-(now-transitionStart)/320):0;
  const playerY=430-(player-camera)*46-Math.sin(jump*Math.PI)*28;
  drawPerson(520+49,playerY,GAME.character,now*.012, .68,false,1-jump*.13);
  drawPerson(monsterX,monsterY,"monster",now*.012+1,.65,true,1);
  if(monster>=player){
    ctx.fillStyle="rgba(120,12,28,.32)";ctx.fillRect(0,0,W,H);
    ctx.fillStyle="#fff";ctx.textAlign="center";ctx.font="bold 34px 'Jua','Trebuchet MS',sans-serif";
    ctx.fillText("괴물이 따라잡았어요!",W/2,90);
  }
}
function drawQuestionPanel(now){
  const x=770,y=88,w=270,h=252;
  ctx.fillStyle="#1E293B";ctx.beginPath();ctx.roundRect(x+4,y+6,w,h,18);ctx.fill();
  ctx.fillStyle="rgba(255,255,255,.97)";ctx.strokeStyle="#1E293B";ctx.lineWidth=3;
  ctx.beginPath();ctx.roundRect(x,y,w,h,18);ctx.fill();ctx.stroke();
  ctx.fillStyle="#1E293B";ctx.textAlign="center";ctx.font="bold 21px 'Jua','Trebuchet MS',sans-serif";
  ctx.fillText("모눈 도형을 살펴보세요",x+w/2,y+32);
  drawGridShape(GAME.question,x+28,y+48,w-56,160);
  ctx.font="16px 'Jua','Trebuchet MS',sans-serif";ctx.fillText("어떤 도형일까요?",x+w/2,y+234);
}
function drawHud(now,camera){
  const stage=zoneFor(GAME.playerStep);
  ctx.fillStyle="#1E293B";ctx.beginPath();ctx.roundRect(28,24,520,58,14);ctx.fill();
  ctx.fillStyle="rgba(255,255,255,.94)";ctx.beginPath();ctx.roundRect(24,18,520,58,14);ctx.fill();ctx.strokeStyle="#1E293B";ctx.lineWidth=3;ctx.stroke();
  ctx.fillStyle="#1E293B";ctx.textAlign="left";ctx.font="bold 22px 'Jua','Trebuchet MS',sans-serif";
  ctx.fillText("계단 "+GAME.playerStep,42,53);
  ctx.fillText("체력 "+("♥".repeat(GAME.hp))+("♡".repeat(Math.max(0,3-GAME.hp))),205,53);
  ctx.fillText("구역 "+stage,390,53);
  const next=zoneFor(camera);
  if(next!==lastZone){lastZone=next;bannerUntil=now+1800}
  if(now<bannerUntil){
    ctx.fillStyle="#1E293B";ctx.beginPath();ctx.roundRect(364,96,300,54,15);ctx.fill();
    ctx.fillStyle="#fff";ctx.beginPath();ctx.roundRect(360,90,300,54,15);ctx.fill();ctx.strokeStyle="#1E293B";ctx.lineWidth=3;ctx.stroke();
    ctx.fillStyle="#1E293B";ctx.textAlign="center";ctx.font="bold 22px 'Jua','Trebuchet MS',sans-serif";
    ctx.fillText("새로운 구역 · "+next,510,124);
  }
}
function render(now){
  const dt=Math.min(.06,(now-lastFrame)/1000);lastFrame=now;
  gameElapsed+=dt;
  cameraStep+=(GAME.playerStep-cameraStep)*(1-Math.exp(-7*dt));
  const speed=speedAt(GAME.playerStep,gameElapsed);
  monsterTravel+=speed*dt;
  const sync=ease(0,260,now-transitionStart);
  const playerVisual=lerp(GAME.visualFromPlayer,GAME.playerStep,sync);
  const monsterVisual=lerp(GAME.visualFromMonster,GAME.monsterStep,sync)+monsterTravel;
  const stress=clamp((speed-GAME.speeds.beginner)/(GAME.speedCap-GAME.speeds.beginner),0,1);
  const landing=jumpOnLoad?Math.max(0,1-(now-transitionStart)/280):0;
  const shake=stress*(Math.sin(now*.04)*1.5+Math.sin(now*.071))+landing*Math.sin(now*.12)*1.8;
  ctx.save();ctx.translate(shake,0);
  paintBackground(cameraStep,now);
  drawSpeedLines(stress,now);
  drawStairs(cameraStep,now,monsterVisual,playerVisual,speed,stress);
  drawWarningVignette(stress);
  drawQuestionPanel(now);
  drawHud(now,cameraStep);
  ctx.restore();
  if(stress>.05){
    ctx.strokeStyle="rgba(230,38,52,"+(stress*.18)+")";ctx.lineWidth=2+stress*2;ctx.strokeRect(5,5,W-10,H-10);
  }
  requestAnimationFrame(render);
}
function submitKey(event){
  const key=event.key;
  if(!["1","2","3"].includes(key))return;
  const target=event.target;
  if(target&&(target.isContentEditable||["INPUT","TEXTAREA","SELECT"].includes(target.tagName)))return;
  const label=answerLabels[Number(key)-1];
  try{
    const button=[...window.parent.document.querySelectorAll("button")]
      .find(item=>item.innerText.trim().replace(/\s+/g," ")===label);
    if(button){event.preventDefault();button.click()}
  }catch(error){console.warn("키 입력 연결에 실패했습니다.",error)}
}
window.addEventListener("keydown",submitKey);
try{
  if(window.parent.__stairCanvasKeyHandler)
    window.parent.document.removeEventListener("keydown",window.parent.__stairCanvasKeyHandler);
  window.parent.__stairCanvasKeyHandler=submitKey;
  window.parent.document.addEventListener("keydown",submitKey);
}catch(error){console.warn("바깥 화면 키보드를 연결하지 못했습니다.",error)}
requestAnimationFrame(render);
</script></body></html>"""
    return template.replace("__GAME_DATA__", config)


def monster_speed_at(score, elapsed_seconds):
    """점수 구간별 비선형 기본 속도와 주기적 돌진 속도를 계산합니다."""
    intermediate_end = STAGE_THRESHOLDS["고급"] - 1
    if score < STAGE_THRESHOLDS["중급"]:
        return CHASE_SPEEDS["초급"]
    if score < STAGE_THRESHOLDS["고급"]:
        progress = (score - STAGE_THRESHOLDS["중급"]) / (intermediate_end - STAGE_THRESHOLDS["중급"])
        base_speed = CHASE_SPEEDS["중급"] + 0.01 * progress**1.25
        return base_speed * (1.005 if elapsed_seconds % 5.2 < 0.28 else 1.0)
    base_speed = CHASE_SPEEDS["고급"] + min(score - STAGE_THRESHOLDS["고급"], 12) * 0.001
    return min(base_speed * (1.02 if elapsed_seconds % 4.5 < 0.3 else 1.0), MAX_MONSTER_SPEED)


def read_leaderboard():
    if not LEADERBOARD_FILE.exists():
        return []
    try:
        data = json.loads(LEADERBOARD_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        st.error(f"랭킹 파일을 읽을 수 없습니다. leaderboard.json의 JSON 형식을 확인해 주세요. ({error})")
        st.stop()
    if not isinstance(data, list):
        st.error("랭킹 파일 형식이 올바르지 않습니다. leaderboard.json의 최상위 값은 목록이어야 합니다.")
        st.stop()
    return data


def save_result():
    result = {
        "id": st.session_state.game_id,
        "name": st.session_state.player_name,
        "character": st.session_state.character,
        "score": st.session_state.player_step,
        "stage": current_stage(st.session_state.player_step)["name"],
        "place": current_stage(st.session_state.player_step)["place"],
        "reason": st.session_state.end_reason,
        "finished_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    records = read_leaderboard()
    records.append(result)
    LEADERBOARD_FILE.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    st.session_state.record_id = result["id"]


def finish_game(reason):
    if st.session_state.screen == "result":
        return
    st.session_state.end_reason = reason
    st.session_state.screen = "result"
    save_result()


def advance_chase(now=None):
    """실제 경과 시간만큼 서버의 추격 상태를 동기화합니다."""
    if st.session_state.screen != "play":
        return st.session_state.screen == "result"
    now = time.monotonic() if now is None else now
    elapsed = max(0.0, now - st.session_state.last_tick_at)
    st.session_state.last_tick_at = now
    camera = st.session_state.camera_step
    camera += (st.session_state.player_step - camera) * (1 - math.exp(-7 * elapsed))
    st.session_state.camera_step = camera
    game_elapsed = max(0.0, now - st.session_state.game_started_at)
    st.session_state.monster_step += monster_speed_at(st.session_state.player_step, game_elapsed) * elapsed
    if st.session_state.monster_step >= st.session_state.player_step:
        finish_game("괴물에게 잡힘")
        return True
    return False


def submit_answer(answer):
    if st.session_state.screen != "play" or st.session_state.answer_locked:
        return
    st.session_state.answer_locked = True
    if advance_chase():
        return
    st.session_state.visual_from_player = st.session_state.player_step
    st.session_state.visual_from_monster = st.session_state.monster_step
    shape = st.session_state.question

    if answer == shape["answer"]:
        st.session_state.player_step += 1
        st.session_state.monster_step = min(
            st.session_state.monster_step,
            st.session_state.player_step - 1,
        )
        st.session_state.feedback = ("success", "정답이에요! 계단을 한 칸 올랐어요.")
    else:
        st.session_state.hp -= 1
        st.session_state.monster_step += 1
        correct_label = ANSWER_LABELS[shape["answer"]].split(". ", 1)[1]
        st.session_state.feedback = ("error", f"아쉬워요! 정답은 ‘{correct_label}’이에요. 하트가 하나 줄었어요.")

    if st.session_state.hp <= 0:
        finish_game("체력 소진")
    elif st.session_state.monster_step >= st.session_state.player_step:
        finish_game("괴물에게 잡힘")
    else:
        question, history = next_question(st.session_state.question_history)
        st.session_state.question = question
        st.session_state.question_history = history
        st.session_state.answer_locked = False
    st.session_state.last_tick_at = time.monotonic()


@st.fragment(run_every=SCENE_TICK_SECONDS, key="chase-watchdog")
def chase_watchdog():
    if st.session_state.screen == "play" and advance_chase():
        st.rerun(scope="app")
    st.empty()


def show_leaderboard(highlight_id=None, records=None):
    records = read_leaderboard() if records is None else records
    records.sort(key=lambda item: (-int(item.get("score", 0)), item.get("finished_at", "")))
    st.markdown('<h2 class="hall-title">👑 명예의 전당</h2>', unsafe_allow_html=True)
    if not records:
        st.info("아직 기록이 없어요. 첫 번째 랭킹에 도전해 보세요!")
        return None

    rank = next(
        (index for index, record in enumerate(records, start=1) if record.get("id") == highlight_id),
        None,
    )
    medal = {1: "🏆", 2: "🥈", 3: "🥉"}
    rows = []
    for index, record in enumerate(records, start=1):
        rank_text = medal.get(index, str(index))
        row_class = f"top-{('one' if index == 1 else 'two' if index == 2 else 'three')}" if index <= 3 else ""
        try:
            finished_at = datetime.fromisoformat(str(record.get("finished_at", ""))).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            finished_at = str(record.get("finished_at", ""))
        values = (
            f'<span class="leader-rank">{rank_text}</span>',
            html_lib.escape(str(record.get("character", "러너"))),
            html_lib.escape(str(record.get("name", "이름 없음"))),
            f'<strong class="tabular-nums">{html_lib.escape(str(record.get("score", 0)))}점</strong>',
            html_lib.escape(f"{record.get('stage', '초급')} · {record.get('place', '학교')}"),
            html_lib.escape(str(record.get("reason", ""))),
            html_lib.escape(finished_at),
        )
        rows.append(
            f'<div class="leader-row {row_class}">'
            + "".join(f"<span>{value}</span>" for value in values)
            + "</div>"
        )
    header = "".join(
        f"<span>{label}</span>"
        for label in ("순위", "캐릭터", "이름", "계단", "도달 구역", "종료 사유", "일시")
    )
    st.markdown(
        '<div class="leaderboard"><div class="leaderboard-scroll">'
        f'<div class="leader-head">{header}</div>{"".join(rows)}</div></div>',
        unsafe_allow_html=True,
    )
    return rank


def start_game(player_name, character):
    st.session_state.player_name = player_name.strip()
    st.session_state.character = character
    st.session_state.selected_character = character
    st.session_state.player_step = 0
    st.session_state.camera_step = 0.0
    st.session_state.hp = INITIAL_HP
    st.session_state.monster_step = -3.0
    st.session_state.game_started_at = time.monotonic()
    st.session_state.question, st.session_state.question_history = next_question([])
    st.session_state.feedback = None
    st.session_state.end_reason = None
    st.session_state.record_id = None
    st.session_state.game_id = str(uuid.uuid4())
    st.session_state.answer_locked = False
    st.session_state.last_tick_at = time.monotonic()
    st.session_state.visual_from_player = 0
    st.session_state.visual_from_monster = -3.0
    st.session_state.screen = "play"


def show_lobby():
    render_launcher_hero()
    st.write("이름과 캐릭터를 고르고, 모눈 도형 문제를 풀며 계단을 올라가요.")
    st.markdown(
        '<section class="guide-panel">'
        '<h3 class="guide-title">🎮 게임 규칙 &amp; 단축키</h3>'
        '<div class="guide-row"><span class="guide-label">👾 추격 예고</span>'
        '<span class="guide-copy">괴물이 점점 빠르게 쫓아와요! 멈추지 말고 계단을 올라가자!</span></div>'
        '<div class="guide-row"><span class="guide-label">❤️ 생명 규칙</span>'
        '<span class="guide-copy">틀리면 생명(하트)이 줄어들어요. 모눈 칸 수와 각을 먼저 확인해 보세요.</span></div>'
        '<div class="guide-row"><span class="guide-label">키 1 · 정다각형</span>'
        '<span class="guide-copy">변의 길이와 각의 크기가 <strong>모두 같아요.</strong> '
        '예: 정사각형, 정삼각형</span></div>'
        '<div class="guide-row"><span class="guide-label">키 2 · 다각형</span>'
        '<span class="guide-copy">선분으로 닫혔지만 길이·각이 다르거나 일부만 같아요. '
        '예: 직사각형, 사다리꼴</span></div>'
        '<div class="guide-row"><span class="guide-label">키 3 · 다각형 아님</span>'
        '<span class="guide-copy">곡선이 있거나, 열렸거나, 변이 겹쳐요. 예: 원, 열린 선, 교차 도형</span></div>'
        '</section>',
        unsafe_allow_html=True,
    )
    if st.session_state.get("selected_character") not in CHARACTERS:
        st.session_state.selected_character = next(iter(CHARACTERS))
    name = st.text_input("플레이어 이름", max_chars=20, key="lobby_name", placeholder="이름을 입력해 주세요")
    st.markdown('<h3 class="section-kicker">함께 오를 러너를 골라요</h3>', unsafe_allow_html=True)
    selected_character = st.session_state.selected_character
    character_columns = st.columns(len(CHARACTERS))
    for index, (column, (character, style)) in enumerate(zip(character_columns, CHARACTERS.items()), start=1):
        selected = character == selected_character
        card_class = "character-card is-selected" if selected else "character-card"
        column.markdown(
            f'<div class="{card_class}">'
            f'<img src="{character_svg_data_uri(style)}" alt="{html_lib.escape(character)}">'
            f'<span class="runner-tag">RUNNER {index:02d}</span>'
            f'<span class="runner-name">{html_lib.escape(character)}</span>'
            f'<span class="runner-tag">{"SELECTED!" if selected else "READY TO RUN"}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        if column.button(
            "✓ 선택됨" if selected else "이 캐릭터 선택",
            key=f"select_character_{style}",
            disabled=selected,
            width="stretch",
        ):
            st.session_state.selected_character = character
            st.rerun()
    if st.button("▶ PLAY! 게임 시작", type="primary", key="play_start", width="stretch"):
        if not name.strip():
            st.warning("게임을 시작하려면 이름을 입력해 주세요.")
        else:
            start_game(name, selected_character)
            st.rerun()
    show_leaderboard()


def show_game():
    if "game_started_at" not in st.session_state:
        st.session_state.game_started_at = time.monotonic()
    if "question_history" not in st.session_state:
        st.session_state.question_history = []
    if "question" not in st.session_state:
        st.session_state.question, st.session_state.question_history = next_question(
            st.session_state.question_history
        )
    if "last_tick_at" not in st.session_state:
        st.session_state.last_tick_at = time.monotonic()
        st.session_state.camera_step = float(st.session_state.player_step)
        st.session_state.visual_from_player = st.session_state.player_step
        st.session_state.visual_from_monster = st.session_state.monster_step

    chase_watchdog()
    st.caption(f"{st.session_state.player_name}님, 계단에 놓인 모눈 도형을 살펴보세요.")
    if st.session_state.feedback:
        level, message = st.session_state.feedback
        getattr(st, level)(message)

    game_state = {
        "playerStep": st.session_state.player_step,
        "monsterStep": st.session_state.monster_step,
        "cameraStep": st.session_state.camera_step,
        "visualFromPlayer": st.session_state.visual_from_player,
        "visualFromMonster": st.session_state.visual_from_monster,
        "hp": st.session_state.hp,
        "question": st.session_state.question,
        "character": CHARACTERS[st.session_state.character],
        "thresholds": {
            "intermediate": STAGE_THRESHOLDS["중급"],
            "advanced": STAGE_THRESHOLDS["고급"],
        },
        "speeds": {
            "beginner": CHASE_SPEEDS["초급"],
            "intermediate": CHASE_SPEEDS["중급"],
            "advanced": CHASE_SPEEDS["고급"],
        },
        "speedCap": MAX_MONSTER_SPEED,
        "elapsedSeconds": max(0.0, time.monotonic() - st.session_state.game_started_at),
    }
    st.components.v1.html(build_canvas_game_html(game_state), height=650, scrolling=False)
    buttons = st.columns(3)
    for index, (column, label) in enumerate(zip(buttons, ANSWER_LABELS)):
        if column.button(label, key=f"answer_{index + 1}", width="stretch"):
            submit_answer(index)
            st.rerun()


def show_result():
    stage = current_stage(st.session_state.player_step)
    style = CHARACTERS[st.session_state.character]
    records = read_leaderboard()
    records.sort(key=lambda item: (-int(item.get("score", 0)), item.get("finished_at", "")))
    rank = next(
        (index for index, record in enumerate(records, start=1) if record.get("id") == st.session_state.record_id),
        None,
    )
    reason_ribbon = "CAUGHT!" if st.session_state.end_reason == "괴물에게 잡힘" else "NO HP!"
    stage_class = {"학교": "school", "하늘": "sky", "우주": "space"}[stage["place"]]
    if stage["name"] == "초급":
        message = f"{st.session_state.player_name}님, 학교 계단에서 {st.session_state.player_step}칸 올랐어요! 다음에는 하늘까지 도전해 봐요!"
    elif stage["name"] == "중급":
        message = f"{st.session_state.player_name}님, 하늘까지 올랐어요! 다음번엔 우주까지!"
    else:
        message = f"{st.session_state.player_name}님, 우주 계단까지 도달했어요! 정말 대단해요!"
    rank_label = f"이번 기록: 전체 {rank}위" if rank else "이번 기록: 랭킹 집계 중"
    st.markdown(
        f'<section class="arcade-scoreboard {stage_class}">'
        '<div class="scoreboard-top">'
        f'<span class="reason-ribbon">{reason_ribbon}</span>'
        f'<span class="zone-ribbon">{html_lib.escape(stage["place"])} 구역 · {html_lib.escape(stage["name"])}</span>'
        '</div><div class="score-layout">'
        f'<img class="score-avatar" src="{character_svg_data_uri(style)}" alt="{html_lib.escape(st.session_state.character)}">'
        '<div><span class="score-label">STAIRS CLIMBED</span>'
        f'<div class="score-number">{st.session_state.player_step}</div><span class="score-unit">계단 · 점</span></div>'
        '</div>'
        f'<div style="text-align:center"><span class="rank-medal">{html_lib.escape(rank_label)}</span></div>'
        f'<p class="personal-message">{html_lib.escape(message)}</p>'
        '</section>',
        unsafe_allow_html=True,
    )
    show_leaderboard(st.session_state.record_id, records)
    retry, edit = st.columns(2)
    if retry.button("↻ 다시 도전", type="primary", key="retry_game", width="stretch"):
        start_game(st.session_state.player_name, st.session_state.character)
        st.rerun()
    if edit.button("캐릭터/이름 바꾸기", key="edit_player", width="stretch"):
        st.session_state.screen = "lobby"
        st.session_state.lobby_name = st.session_state.player_name
        st.session_state.selected_character = st.session_state.character
        st.rerun()


st.set_page_config(page_title="계단 오르기 수학 게임", page_icon="📐", layout="wide")
inject_arcade_theme()

if "screen" not in st.session_state:
    st.session_state.screen = "lobby"

if st.session_state.screen == "lobby":
    show_lobby()
elif st.session_state.screen == "play":
    show_game()
else:
    show_result()
