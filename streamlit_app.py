import random

import streamlit as st


DIFFICULTIES = {
    "하": {"description": "쌓기나무의 모양을 차근차근 살펴보며 시작해요.", "size": 3, "height": 2},
    "중": {"description": "보이는 모습을 바탕으로 전체 모양을 생각해 봐요.", "size": 4, "height": 3},
    "상": {"description": "더 많은 단서를 모아 숨은 공간까지 추리해 봐요.", "size": 5, "height": 4},
}

CLIENT_NAMES = ["김하늘", "이도윤", "박서윤", "최지호", "정다은", "윤시우", "한유진", "오민준"]
BUILDING_PLACES = [
    "동네 도서관 앞에 둘 작은 쉼터",
    "학교 화단 곁에 세울 안내 조형물",
    "공원 산책길에 놓을 재미있는 조형물",
    "어린이 문화센터 입구를 꾸밀 장식 건축물",
    "동네 광장에 세울 만남의 표시탑",
    "놀이터 옆에 놓을 작은 전망대",
]


def create_structure(level, previous_structure=None):
    """난이도에 맞는 쌓기나무 구조를 만들고 관찰 정보를 계산한다."""
    settings = DIFFICULTIES[level]
    size = settings["size"]
    height_limit = settings["height"]
    possible_heights = list(range(1, height_limit + 1))
    if previous_structure and previous_structure["level"] == level:
        previous_height = previous_structure["actual_height"]
        if len(possible_heights) > 1:
            possible_heights.remove(previous_height)
    actual_height = random.choice(possible_heights)

    while True:
        structure = [
            [random.randint(0, actual_height) for _ in range(size)]
            for _ in range(size)
        ]
        has_requested_height = max(map(max, structure)) == actual_height
        is_new_structure = not previous_structure or structure != previous_structure["heights"]
        if has_requested_height and is_new_structure:
            break

    return {
        "level": level,
        "size": size,
        "height_limit": height_limit,
        "actual_height": actual_height,
        "heights": structure,
        "observations": calculate_observations(structure),
    }


def calculate_observations(structure):
    """구조물의 정면·측면·위쪽 관찰 정보와 블록 개수를 계산한다."""
    size = len(structure)
    return {
        "front": [max(structure[row][column] for row in range(size)) for column in range(size)],
        "side": [max(row) for row in reversed(structure)],
        "top": [[int(height > 0) for height in row] for row in structure],
        "block_count": sum(sum(row) for row in structure),
    }


def with_object_particle(noun):
    """명사의 마지막 글자에 맞는 목적격 조사를 붙인다."""
    last_character = ord(noun[-1]) - 0xAC00
    has_final_consonant = 0 <= last_character <= 11171 and last_character % 28 != 0
    return noun + ("을" if has_final_consonant else "를")


def create_issue(level, structure, previous_issue=None):
    """구조물과 모순되지 않는 의뢰 내용을 구성한다."""
    previous_name = previous_issue["client"] if previous_issue else None
    previous_place = previous_issue["place"] if previous_issue else None
    names = [name for name in CLIENT_NAMES if name != previous_name]
    places = [place for place in BUILDING_PLACES if place != previous_place]

    return {
        "client": random.choice(names),
        "place": random.choice(places),
        "level": level,
        "size": structure["size"],
        "height_limit": structure["height_limit"],
        "actual_height": structure["actual_height"],
        "observations": structure["observations"],
    }


def receive_new_issue(level):
    """새 의뢰 버튼을 누른 경우에만 새 구조물과 의뢰를 저장한다."""
    previous_issue = st.session_state.get("current_issue")
    previous_structure = st.session_state.get("answer_structure")
    structure = create_structure(level, previous_structure)
    issue = create_issue(level, structure, previous_issue)
    st.session_state.answer_structure = structure
    st.session_state.current_issue = issue


def choose_difficulty():
    st.session_state.selected_difficulty = st.session_state.difficulty_choice
    receive_new_issue(st.session_state.selected_difficulty)
    st.session_state.screen = "studio"

def add_page_styles():
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at 8% 2%, rgba(245, 196, 94, .13), transparent 25rem),
                #f6f7f4;
            color: #23332f;
        }
        .block-container {
            max-width: 1120px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        h1, h2, h3, [data-testid="stMarkdownContainer"] {
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
        }
        h1, h2, h3 {
            color: #203b35;
        }
        .brand {
            display: flex;
            align-items: center;
            gap: .75rem;
            margin-bottom: 1.5rem;
        }
        .brand-mark {
            display: grid;
            place-items: center;
            width: 2.8rem;
            height: 2.8rem;
            border-radius: .9rem;
            background: #dcebe1;
            font-size: 1.5rem;
        }
        .brand-name {
            color: #203b35;
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
            font-size: 1.15rem;
        }
        .brand-caption {
            color: #71817b;
            font-size: .82rem;
        }
        .hero {
            position: relative;
            overflow: hidden;
            padding: clamp(2rem, 6vw, 4.5rem);
            border: 1px solid #e6e9e1;
            border-radius: 1.5rem;
            background:
                linear-gradient(115deg, rgba(255,255,255,.97) 0%, rgba(255,255,255,.92) 58%, rgba(226,239,228,.8) 100%);
            box-shadow: 0 16px 42px rgba(39, 62, 53, .07);
        }
        .eyebrow {
            display: inline-block;
            padding: .38rem .75rem;
            border-radius: 99px;
            background: #edf4ed;
            color: #4a705e;
            font-size: .86rem;
            font-weight: 700;
        }
        .hero h1 {
            max-width: 680px;
            margin: 1rem 0 .75rem;
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
            font-size: clamp(2.2rem, 6vw, 3.65rem);
            line-height: 1.2;
            letter-spacing: -.03em;
        }
        .hero-copy {
            max-width: 630px;
            color: #586a63;
            font-size: 1.12rem;
            line-height: 1.8;
        }
        .hero-art {
            position: absolute;
            right: 6%;
            bottom: 8%;
            color: rgba(57, 111, 84, .12);
            font-size: clamp(7rem, 18vw, 13rem);
            line-height: 1;
            pointer-events: none;
        }
        .info-card, .difficulty-card, .workspace-card {
            height: 100%;
            padding: 1.25rem;
            border: 1px solid #e5e9e2;
            border-radius: 1rem;
            background: rgba(255,255,255,.86);
        }
        .info-icon {
            margin-bottom: .65rem;
            font-size: 1.65rem;
        }
        .info-title, .difficulty-title {
            margin-bottom: .4rem;
            color: #29473d;
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
            font-size: 1.12rem;
        }
        .info-copy, .difficulty-copy {
            color: #64736d;
            font-size: .94rem;
            line-height: 1.65;
        }
        .section-kicker {
            margin: .2rem 0 .45rem;
            color: #6d8076;
            font-size: .9rem;
            font-weight: 700;
        }
        .section-title {
            margin: 0 0 .45rem;
            font-family: 'Jua', sans-serif;
            font-size: 1.85rem;
        }
        .muted-copy {
            margin-bottom: 1.5rem;
            color: #687870;
            line-height: 1.7;
        }
        .difficulty-card {
            min-height: 175px;
            margin-bottom: .65rem;
        }
        .difficulty-level {
            display: inline-block;
            margin-bottom: .75rem;
            padding: .25rem .65rem;
            border-radius: .5rem;
            background: #f3edda;
            color: #896b29;
            font-size: .84rem;
            font-weight: 700;
        }
        .workspace-card {
            min-height: 260px;
        }
        .blueprint {
            height: 190px;
            margin-top: 1rem;
            border: 1px solid #cfddd2;
            border-radius: .8rem;
            background-color: #f4f8f3;
            background-image:
                linear-gradient(rgba(89, 128, 104, .17) 1px, transparent 1px),
                linear-gradient(90deg, rgba(89, 128, 104, .17) 1px, transparent 1px);
            background-size: 26px 26px;
        }
        .preview {
            display: grid;
            min-height: 190px;
            margin-top: 1rem;
            place-items: center;
            border: 1px dashed #cbd7ce;
            border-radius: .8rem;
            background: linear-gradient(145deg, #f8faf7, #edf3ee);
            color: #73847a;
            text-align: center;
        }
        .preview-icon {
            display: block;
            margin-bottom: .5rem;
            font-size: 2.5rem;
        }
        .request-note {
            padding: 1rem 1.1rem;
            border-left: 4px solid #e5bd5b;
            border-radius: .25rem .75rem .75rem .25rem;
            background: #fffaf0;
            color: #665a3e;
            line-height: 1.6;
        }
        div.stButton > button {
            min-height: 2.8rem;
            border-radius: .75rem;
            font-weight: 700;
        }
        div.stButton > button[kind="primary"] {
            border: 0;
            background: #32644f;
        }
        div.stButton > button[kind="primary"]:hover {
            background: #244f3d;
        }
        [data-testid="stRadio"] label {
            font-weight: 700;
        }
        @media (max-width: 700px) {
            .hero-art { right: 3%; bottom: 2%; opacity: .45; }
            .hero { padding: 2rem 1.4rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def go_to(screen):
    st.session_state.screen = screen


def render_brand():
    st.markdown(
        """
        <div class="brand">
            <div class="brand-mark">📐</div>
            <div>
                <div class="brand-name">공간 추론 건축소</div>
                <div class="brand-caption">어린이 건축가를 위한 설계 스튜디오</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_home():
    render_brand()
    st.markdown(
        """
        <section class="hero">
            <span class="eyebrow">오늘의 역할 · 꼬마 건축가</span>
            <h1>공간 추론<br>건축소</h1>
            <div class="hero-copy">
                보이지 않는 공간을 추론하고,<br>
                의뢰된 건축물을 완성해 보세요!
            </div>
            <div class="hero-art">⌂</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown(
        "### 🏢 건축사무소에 오신 걸 환영해요!",
        help="여러분은 의뢰인의 부탁을 듣고 쌓기나무 건축물을 설계하는 건축 담당자예요.",
    )
    st.markdown(
        "의뢰인이 알려 주는 단서를 살펴보고, 머릿속으로 입체 모양을 그려 보세요. "
        "차근차근 생각하면 멋진 건축물을 완성할 수 있어요."
    )
    with st.container():
        left, middle, right = st.columns(3)
        cards = [
            (left, "📝", "의뢰 확인", "의뢰인이 원하는 건축물의 단서를 살펴봐요."),
            (middle, "🧠", "공간 추리", "보이는 모습으로 숨은 모양을 생각해요."),
            (right, "🏗️", "설계 시작", "정리한 정보로 건축가의 도전을 시작해요."),
        ]
        for column, icon, title, copy in cards:
            with column:
                st.markdown(
                    f"""
                    <div class="info-card">
                        <div class="info-icon">{icon}</div>
                        <div class="info-title">{title}</div>
                        <div class="info-copy">{copy}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    st.write("")
    st.button(
        "건축 의뢰 시작하기  →",
        type="primary",
        use_container_width=True,
        on_click=go_to,
        args=("difficulty",),
        key="start_request",
    )


def render_difficulty():
    render_brand()
    st.markdown('<div class="section-kicker">STEP 01 · 도전 준비</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">어떤 의뢰에 도전해 볼까요?</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="muted-copy">원하는 난이도를 골라 주세요. 준비가 되면 설계실로 이동해요!</div>',
        unsafe_allow_html=True,
    )
    columns = st.columns(3)
    for column, (level, settings) in zip(columns, DIFFICULTIES.items()):
        with column:
            st.markdown(
                f"""
                <div class="difficulty-card">
                    <div class="difficulty-level">{level} 난이도</div>
                    <div class="difficulty-title">{level} 단계 건축 의뢰</div>
                    <div class="difficulty-copy">{settings["description"]}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    saved_level = st.session_state.get("selected_difficulty", "하")
    default_index = list(DIFFICULTIES).index(saved_level)
    st.radio(
        "도전할 난이도",
        options=list(DIFFICULTIES),
        format_func=lambda level: f"{level} 난이도",
        index=default_index,
        horizontal=True,
        key="difficulty_choice",
    )
    left, right = st.columns([1, 2])
    with left:
        st.button(
            "← 처음으로",
            use_container_width=True,
            on_click=go_to,
            args=("home",),
            key="back_home",
        )
    with right:
        st.button(
            "이 난이도로 설계실 가기  →",
            type="primary",
            use_container_width=True,
            on_click=choose_difficulty,
            key="open_studio",
        )


def render_height_observation(title, direction, heights):
    st.markdown(f"#### {title}")
    st.caption(direction)
    labels = " | ".join(f"**{index + 1}번째**" for index in range(len(heights)))
    values = " | ".join(f"**{height}층**" for height in heights)
    st.markdown(f"| {labels} |\n| {' | '.join([':---:'] * len(heights))} |\n| {values} |")


def render_top_observation(top_view):
    st.markdown("#### 위에서 본 모습")
    st.caption("앞쪽이 아래에 오도록 표시했어요. ■은 블록이 있는 칸, □은 비어 있는 칸이에요.")
    grid = "\n".join(
        "| " + " | ".join("■" if occupied else "□" for occupied in row) + " |"
        for row in top_view
    )
    separator = "| " + " | ".join([":---:"] * len(top_view)) + " |"
    st.markdown(separator + "\n" + grid)


def render_studio():
    render_brand()
    issue = st.session_state.current_issue
    observations = issue["observations"]
    st.markdown('<div class="section-kicker">STEP 02 · 나의 설계실</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">새 건축 의뢰가 도착했어요!</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="muted-copy">선택한 난이도: <b>{issue["level"]} 난이도</b> · 의뢰인의 단서를 살펴보세요.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="request-note">
            <b>📬 의뢰인 {issue["client"]}님의 부탁</b><br>
            {with_object_particle(issue["place"])} 쌓기나무로 만들어 주세요.
            {issue["size"]}×{issue["size"]} 격자 안에서 각 칸을 {issue["height_limit"]}층까지 쌓을 수 있어요.
            이번 건축물에서 가장 높은 곳은 {issue["actual_height"]}층이에요.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown("### 🔎 건축물 관찰 단서")
    st.caption("아래 정보는 의뢰된 건축물을 바라본 결과예요. 이 단서들을 모아 전체 모양을 추리해 보세요.")
    metrics = st.columns(2)
    metrics[0].metric("격자 크기", f'{issue["size"]} × {issue["size"]}')
    metrics[1].metric("전체 쌓기나무 수", f'{observations["block_count"]}개')
    front_column, side_column = st.columns(2)
    with front_column:
        render_height_observation(
            "정면에서 본 높이",
            "정면에서 왼쪽부터 각 칸의 가장 높은 곳",
            observations["front"],
        )
    with side_column:
        render_height_observation(
            "측면에서 본 높이",
            "앞쪽에서 뒤쪽 순서로 각 줄의 가장 높은 곳",
            observations["side"],
        )
    render_top_observation(observations["top"])

    st.write("")
    st.markdown("### 🏗️ 건축 설계실")
    plan_column, model_column = st.columns(2)
    with plan_column:
        st.markdown(
            """
            <div class="workspace-card">
                <div class="info-title">📏 나의 설계판</div>
                <div class="info-copy">격자에 쌓기나무를 배치하는 기능은 다음 단계에서 추가할 예정이에요.</div>
                <div class="blueprint"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with model_column:
        st.markdown(
            """
            <div class="workspace-card">
                <div class="info-title">🧊 입체 미리 보기 공간</div>
                <div class="info-copy">3D로 돌려 보는 기능은 다음 단계에서 추가할 예정이에요.</div>
                <div class="preview">
                    <div><span class="preview-icon">◇</span>나의 건축물을 여기에 보여 줄게요.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.write("")
    st.button(
        "🎲 새로운 의뢰 받기",
        type="primary",
        use_container_width=True,
        on_click=receive_new_issue,
        args=(issue["level"],),
        key="new_issue",
    )
    st.caption("새로고침해도 현재 의뢰는 그대로예요. 버튼을 누르면 새로운 의뢰가 도착해요.")
    st.button(
        "← 난이도 다시 고르기",
        on_click=go_to,
        args=("difficulty",),
        key="back_difficulty",
    )


def main():
    st.set_page_config(
        page_title="공간 추론 건축소",
        page_icon="📐",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    add_page_styles()
    st.session_state.setdefault("screen", "home")
    st.session_state.setdefault("selected_difficulty", "하")

    screens = {
        "home": render_home,
        "difficulty": render_difficulty,
        "studio": render_studio,
    }
    screens[st.session_state.screen]()


if __name__ == "__main__":
    main()