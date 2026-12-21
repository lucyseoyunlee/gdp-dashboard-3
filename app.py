import json
import math
import random
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw


ROOT = Path(__file__).parent
CHARACTER_DIR = ROOT / "assets" / "characters"
LEADERBOARD_FILE = ROOT / "leaderboard.json"
CANVAS_SIZE = (640, 420)
HEARTS = 3

CHARACTERS = {
    "고양이": "cat",
    "여우": "fox",
    "토끼": "rabbit",
    "판다": "panda",
}

STAGES = [
    {
        "name": "초급",
        "place": "학교",
        "minimum": 0,
        "speed": 0.28,
        "background": "linear-gradient(145deg, #fff0cf 0%, #fffdf7 78%)",
        "text": "#28251f",
    },
    {
        "name": "중급",
        "place": "하늘",
        "minimum": 5,
        "speed": 0.48,
        "background": "linear-gradient(180deg, #8ecff2 0%, #e1f7ff 68%, #ffffff 100%)",
        "text": "#182b3b",
    },
    {
        "name": "고급",
        "place": "우주",
        "minimum": 10,
        "speed": 0.72,
        "background": (
            "radial-gradient(circle at 12% 18%, #ffffff 0 2px, transparent 3px), "
            "radial-gradient(circle at 76% 32%, #ffffff 0 1.5px, transparent 2.5px), "
            "radial-gradient(circle at 48% 68%, #ded9ff 0 1.5px, transparent 2.5px), "
            "linear-gradient(145deg, #27214f, #6456a0)"
        ),
        "text": "#ffffff",
    },
]


def regular_polygon(sides):
    """정다각형의 꼭짓점을 모눈 도형용 0~1 좌표로 만듭니다."""
    return [
        (
            0.5 + 0.34 * math.cos(-math.pi / 2 + 2 * math.pi * index / sides),
            0.5 + 0.34 * math.sin(-math.pi / 2 + 2 * math.pi * index / sides),
        )
        for index in range(sides)
    ]


SHAPES = [
    {"id": "equilateral", "kind": "polygon", "answer": 0, "points": regular_polygon(3)},
    {"id": "square", "kind": "polygon", "answer": 0, "points": regular_polygon(4)},
    {"id": "pentagon", "kind": "polygon", "answer": 0, "points": regular_polygon(5)},
    {"id": "hexagon", "kind": "polygon", "answer": 0, "points": regular_polygon(6)},
    {"id": "rectangle", "kind": "polygon", "answer": 1, "points": [(0.2, 0.3), (0.8, 0.3), (0.8, 0.7), (0.2, 0.7)]},
    {"id": "parallelogram", "kind": "polygon", "answer": 1, "points": [(0.35, 0.2), (0.8, 0.2), (0.65, 0.8), (0.2, 0.8)]},
    {"id": "trapezoid", "kind": "polygon", "answer": 1, "points": [(0.3, 0.25), (0.7, 0.25), (0.85, 0.75), (0.15, 0.75)]},
    {"id": "concave", "kind": "polygon", "answer": 1, "points": [(0.18, 0.25), (0.82, 0.25), (0.58, 0.5), (0.82, 0.75), (0.18, 0.75)]},
    {"id": "irregular", "kind": "polygon", "answer": 1, "points": [(0.25, 0.18), (0.78, 0.3), (0.68, 0.72), (0.4, 0.82), (0.18, 0.52)]},
    {"id": "circle", "kind": "circle", "answer": 2},
    {"id": "semicircle", "kind": "semicircle", "answer": 2},
    {"id": "open", "kind": "open", "answer": 2, "points": [(0.22, 0.68), (0.4, 0.3), (0.6, 0.68), (0.78, 0.3)]},
    {"id": "crossed", "kind": "crossed", "answer": 2, "points": [(0.2, 0.2), (0.8, 0.8), (0.2, 0.8), (0.8, 0.2), (0.2, 0.2)]},
    {"id": "curved", "kind": "curved", "answer": 2, "points": [(0.22, 0.7), (0.48, 0.28), (0.76, 0.7)]},
]

ANSWER_LABELS = [
    "1. 정다각형",
    "2. 정다각형이 아닌 다각형",
    "3. 다각형이 아닌 것",
]


def validate_shape(shape):
    """도형의 좌표가 모눈 캔버스 안에 있고 그리기에 충분한지 검사합니다."""
    if shape["kind"] in {"circle", "semicircle"}:
        return
    points = shape.get("points", [])
    minimum = 2 if shape["kind"] in {"open", "curved"} else 3
    if len(points) < minimum:
        raise ValueError(f"{shape['id']} 도형의 꼭짓점이 부족합니다.")
    for x, y in points:
        if not (math.isfinite(x) and math.isfinite(y) and 0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError(f"{shape['id']} 도형의 좌표가 모눈 범위를 벗어났습니다.")


def character_image_path(character):
    return CHARACTER_DIR / f"{CHARACTERS[character]}.png"


def create_character_image(style, destination, is_monster=False):
    image = Image.new("RGBA", (240, 240), (255, 255, 255, 0))
    draw = ImageDraw.Draw(image)
    if is_monster:
        body = "#6b4bc3"
        draw.polygon([(58, 85), (66, 35), (105, 72)], fill="#50359d")
        draw.polygon([(135, 72), (174, 35), (182, 91)], fill="#50359d")
        draw.ellipse((45, 65, 195, 205), fill=body, outline="#38246f", width=5)
        draw.ellipse((78, 108, 106, 143), fill="white")
        draw.ellipse((134, 108, 162, 143), fill="white")
        draw.ellipse((88, 119, 99, 135), fill="#25203b")
        draw.ellipse((143, 119, 154, 135), fill="#25203b")
        draw.arc((92, 137, 148, 180), start=10, end=170, fill="#251a49", width=5)
        draw.ellipse((62, 187, 108, 220), fill=body)
        draw.ellipse((132, 187, 178, 220), fill=body)
    else:
        colors = {
            "cat": ("#f2a65a", "#ffe1a8"),
            "fox": ("#e87943", "#fff0ce"),
            "rabbit": ("#f2c6cb", "#fff0f2"),
            "panda": ("#f4f4f4", "#262936"),
        }
        fur, marking = colors[style]
        if style == "rabbit":
            draw.ellipse((72, 10, 112, 100), fill=fur, outline="#b7828b", width=4)
            draw.ellipse((128, 10, 168, 100), fill=fur, outline="#b7828b", width=4)
            draw.ellipse((84, 22, 101, 82), fill="#eaaab4")
            draw.ellipse((139, 22, 156, 82), fill="#eaaab4")
        elif style in {"cat", "fox"}:
            draw.polygon([(57, 103), (64, 34), (119, 80)], fill=fur, outline="#63432e")
            draw.polygon([(123, 80), (177, 34), (183, 103)], fill=fur, outline="#63432e")
            if style == "cat":
                draw.polygon([(75, 83), (72, 53), (100, 79)], fill="#f3c1b2")
                draw.polygon([(140, 79), (169, 53), (165, 83)], fill="#f3c1b2")
        else:
            draw.ellipse((54, 41, 103, 93), fill="#292b36")
            draw.ellipse((137, 41, 186, 93), fill="#292b36")
        draw.ellipse((48, 72, 192, 210), fill=fur, outline="#63432e", width=4)
        if style in {"fox", "rabbit"}:
            draw.ellipse((82, 135, 158, 195), fill=marking)
        if style == "panda":
            draw.ellipse((73, 104, 119, 153), fill="#292b36")
            draw.ellipse((121, 104, 167, 153), fill="#292b36")
        draw.ellipse((84, 111, 111, 145), fill="white")
        draw.ellipse((129, 111, 156, 145), fill="white")
        draw.ellipse((94, 120, 104, 137), fill="#25203b")
        draw.ellipse((138, 120, 148, 137), fill="#25203b")
        draw.ellipse((111, 151, 129, 165), fill="#47343c")
        draw.arc((98, 157, 142, 184), start=10, end=170, fill="#47343c", width=4)
        draw.ellipse((86, 190, 112, 218), fill=fur)
        draw.ellipse((128, 190, 154, 218), fill=fur)
    image.save(destination, format="PNG")


def ensure_character_images():
    CHARACTER_DIR.mkdir(parents=True, exist_ok=True)
    for character, style in CHARACTERS.items():
        path = character_image_path(character)
        if not path.exists():
            create_character_image(style, path)
    monster_path = CHARACTER_DIR / "monster.png"
    if not monster_path.exists():
        create_character_image("monster", monster_path, is_monster=True)


@st.cache_data
def render_shape(shape_id):
    shape = next(item for item in SHAPES if item["id"] == shape_id)
    validate_shape(shape)
    image = Image.new("RGB", CANVAS_SIZE, "#ffffff")
    draw = ImageDraw.Draw(image)
    grid = "#e7edf3"
    major_grid = "#c8d3df"
    for x in range(0, CANVAS_SIZE[0] + 1, 32):
        draw.line((x, 0, x, CANVAS_SIZE[1]), fill=major_grid if x % 160 == 0 else grid, width=2 if x % 160 == 0 else 1)
    for y in range(0, CANVAS_SIZE[1] + 1, 32):
        draw.line((0, y, CANVAS_SIZE[0], y), fill=major_grid if y % 160 == 0 else grid, width=2 if y % 160 == 0 else 1)

    def to_canvas(point):
        return (int(90 + point[0] * 460), int(25 + point[1] * 360))

    outline = "#2563a6"
    if shape["kind"] == "circle":
        draw.ellipse((205, 45, 435, 275), fill="#dbeafe", outline=outline, width=7)
    elif shape["kind"] == "semicircle":
        draw.pieslice((205, 45, 435, 275), start=180, end=360, fill="#dbeafe", outline=outline, width=7)
    elif shape["kind"] == "polygon":
        points = [to_canvas(point) for point in shape["points"]]
        draw.polygon(points, fill="#dbeafe", outline=outline, width=7)
    elif shape["kind"] == "crossed":
        points = [to_canvas(point) for point in shape["points"]]
        draw.line(points, fill=outline, width=7, joint="curve")
    elif shape["kind"] == "curved":
        points = [to_canvas(point) for point in shape["points"]]
        draw.line(points[:2], fill=outline, width=7)
        draw.arc((points[1][0] - 25, points[1][1], points[2][0] + 25, points[2][1] + 45), start=5, end=175, fill=outline, width=7)
    else:
        points = [to_canvas(point) for point in shape["points"]]
        draw.line(points, fill=outline, width=7, joint="curve")
    return image


def current_stage(score):
    return max((stage for stage in STAGES if score >= stage["minimum"]), key=lambda item: item["minimum"])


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
        "score": st.session_state.score,
        "stage": current_stage(st.session_state.score)["name"],
        "place": current_stage(st.session_state.score)["place"],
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


def next_shape(previous_id=None):
    choices = [shape for shape in SHAPES if shape["id"] != previous_id]
    return random.choice(choices)["id"]


def submit_answer(answer):
    if st.session_state.screen != "play":
        return
    shape = next(item for item in SHAPES if item["id"] == st.session_state.shape_id)
    stage = current_stage(st.session_state.score)
    st.session_state.monster_position += stage["speed"]

    if answer == shape["answer"]:
        st.session_state.score += 1
        st.session_state.feedback = ("success", "정답이에요! 계단을 한 칸 올랐어요.")
    else:
        st.session_state.hearts -= 1
        st.session_state.monster_position += stage["speed"] * 1.5
        correct_label = ANSWER_LABELS[shape["answer"]].split(". ", 1)[1]
        st.session_state.feedback = ("error", f"아쉬워요! 정답은 ‘{correct_label}’이에요. 하트가 하나 줄었어요.")

    if st.session_state.hearts <= 0:
        finish_game("체력 소진")
    elif st.session_state.monster_position >= st.session_state.score:
        finish_game("괴물에게 잡힘")
    else:
        st.session_state.shape_id = next_shape(st.session_state.shape_id)


def install_keyboard_shortcuts():
    st.components.v1.html(
        """
        <script>
        const host = window.parent;
        if (!host.__stairGameKeysInstalled) {
          host.__stairGameKeysInstalled = true;
          host.document.addEventListener("keydown", (event) => {
            if (!["1", "2", "3"].includes(event.key)) return;
            const target = event.target;
            if (target && (target.isContentEditable ||
                ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))) return;
            const labels = {
              "1": "1. 정다각형",
              "2": "2. 정다각형이 아닌 다각형",
              "3": "3. 다각형이 아닌 것"
            };
            const button = [...host.document.querySelectorAll("button")]
              .find((item) => item.innerText.trim().replace(/\\s+/g, " ") === labels[event.key]);
            if (button) {
              event.preventDefault();
              button.click();
            }
          });
        }
        </script>
        """,
        height=0,
    )


def show_leaderboard(highlight_id=None):
    records = read_leaderboard()
    records.sort(key=lambda item: (-int(item.get("score", 0)), item.get("finished_at", "")))
    st.subheader("전체 랭킹")
    if not records:
        st.info("아직 기록이 없어요. 첫 번째 랭킹에 도전해 보세요!")
        return
    if highlight_id:
        rank = next((index + 1 for index, record in enumerate(records) if record.get("id") == highlight_id), None)
        if rank:
            st.success(f"방금 끝난 게임은 전체 {rank}등이에요!")
    with st.container(height=440):
        headings = st.columns([0.55, 1.0, 1.25, 0.9, 1.1, 1.2, 1.55])
        for column, heading in zip(headings, ["순위", "캐릭터", "이름", "계단", "도달 단계", "종료 사유", "일시"]):
            column.markdown(f"**{heading}**")
        for index, record in enumerate(records, start=1):
            columns = st.columns([0.55, 1.0, 1.25, 0.9, 1.1, 1.2, 1.55])
            columns[0].write(index)
            character = record.get("character", "고양이")
            if character in CHARACTERS:
                columns[1].image(str(character_image_path(character)), width=42)
            else:
                columns[1].write(character)
            columns[2].write(record.get("name", "이름 없음"))
            columns[3].write(f"{record.get('score', 0)}점")
            columns[4].write(f"{record.get('stage', '초급')} · {record.get('place', '학교')}")
            columns[5].write(record.get("reason", ""))
            try:
                finished_at = datetime.fromisoformat(record.get("finished_at", "")).strftime("%Y-%m-%d %H:%M")
            except ValueError:
                finished_at = record.get("finished_at", "")
            columns[6].write(finished_at)


def apply_background(stage):
    st.markdown(
        f"""
        <style>
        .stApp {{
            background: {stage['background']};
            color: {stage['text']};
        }}
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        .stApp [data-testid="stMetricLabel"], .stApp [data-testid="stMetricValue"] {{
            color: {stage['text']};
        }}
        [data-testid="stHeader"] {{ background: transparent; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def show_lobby():
    apply_background(STAGES[0])
    st.title("계단 오르기 수학 게임")
    st.write("모눈 위 도형을 살펴보고 알맞은 답을 골라 계단을 올라가요!")
    name = st.text_input("플레이어 이름", max_chars=20, key="lobby_name", placeholder="이름을 입력해 주세요")
    st.markdown("#### 함께 오를 캐릭터를 골라요")
    character_columns = st.columns(len(CHARACTERS))
    for column, character in zip(character_columns, CHARACTERS):
        column.image(str(character_image_path(character)), width=100)
        column.caption(character)
    character = st.radio("캐릭터 선택", list(CHARACTERS), horizontal=True, label_visibility="collapsed")
    if st.button("게임 시작", type="primary", width="stretch"):
        if not name.strip():
            st.warning("게임을 시작하려면 이름을 입력해 주세요.")
        else:
            st.session_state.player_name = name.strip()
            st.session_state.character = character
            st.session_state.score = 0
            st.session_state.hearts = HEARTS
            st.session_state.monster_position = -3.0
            st.session_state.shape_id = next_shape()
            st.session_state.feedback = None
            st.session_state.end_reason = None
            st.session_state.record_id = None
            st.session_state.game_id = str(uuid.uuid4())
            st.session_state.screen = "play"
            st.rerun()
    show_leaderboard()


def show_game():
    stage = current_stage(st.session_state.score)
    apply_background(stage)
    st.title("계단 오르기 수학 게임")
    status = st.columns([1.0, 1.4, 1.2, 1.8])
    status[0].metric("계단 수 · 점수", st.session_state.score)
    status[1].metric("남은 체력", "♥" * st.session_state.hearts + "♡" * max(0, HEARTS - st.session_state.hearts))
    distance = max(0.0, st.session_state.score - st.session_state.monster_position)
    status[2].metric("괴물과의 거리", f"{distance:.1f}칸")
    status[3].metric("현재 스테이지", f"{stage['name']} · {stage['place']}")
    st.image(str(character_image_path(st.session_state.character)), width=74)
    st.markdown(f"**{st.session_state.player_name}님**, 모눈 위 도형을 분류해 보세요.")
    st.image(render_shape(st.session_state.shape_id), caption="이 도형은 어떤 종류일까요?", width="stretch")
    if st.session_state.feedback:
        level, message = st.session_state.feedback
        getattr(st, level)(message)
    st.image(str(CHARACTER_DIR / "monster.png"), width=90, caption="뒤따라오는 괴물")
    st.markdown("#### 답을 선택하세요")
    buttons = st.columns(3)
    for index, (column, label) in enumerate(zip(buttons, ANSWER_LABELS)):
        if column.button(label, key=f"answer_{index + 1}", width="stretch"):
            submit_answer(index)
            st.rerun()
    install_keyboard_shortcuts()


def show_result():
    stage = current_stage(st.session_state.score)
    apply_background(stage)
    st.title("게임 결과")
    st.image(str(character_image_path(st.session_state.character)), width=110)
    st.metric("최종 오른 계단 수 · 점수", st.session_state.score)
    st.write(f"**종료 사유:** {st.session_state.end_reason}")
    st.write(f"**도달 단계:** {stage['name']} · {stage['place']}")
    if stage["name"] == "초급":
        message = f"{st.session_state.player_name}님, 학교 계단에서 {st.session_state.score}칸 올랐어요! 다음에는 하늘까지 도전해 봐요!"
    elif stage["name"] == "중급":
        message = f"{st.session_state.player_name}님, 하늘까지 올랐어요! 다음번엔 우주까지!"
    else:
        message = f"{st.session_state.player_name}님, 우주 계단까지 도달했어요! 정말 대단해요!"
    st.info(message)
    show_leaderboard(st.session_state.record_id)
    if st.button("처음으로 돌아가기", type="primary"):
        st.session_state.screen = "lobby"
        st.rerun()


st.set_page_config(page_title="계단 오르기 수학 게임", page_icon="📐", layout="wide")
ensure_character_images()

if "screen" not in st.session_state:
    st.session_state.screen = "lobby"

if st.session_state.screen == "lobby":
    show_lobby()
elif st.session_state.screen == "play":
    show_game()
else:
    show_result()
