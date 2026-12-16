import datetime
import json
from pathlib import Path
import random
from zoneinfo import ZoneInfo
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

# --- Page Config (Wide layout for 1-screen fit) ---
st.set_page_config(
    page_title="Caffeine Protocol | CUNADO Barista",
    page_icon="☕",
    layout="wide",
)

# --- Compact Single-Screen CSS (Reference tone) ---
st.markdown(
    """
    <style>
    header[data-testid="stHeader"] { display: none; }
    .block-container {
        padding-top: 0.65rem !important;
        padding-bottom: 0.5rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        max-width: 1400px;
    }
    .stApp {
        background-color: #1c1410;
        color: #f7f0e8;
    }
    div[data-testid="stVerticalBlock"] > div {
        gap: 0.5rem !important;
    }
    .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #261c16;
        border: 1px solid #4a382c;
        border-radius: 16px;
        padding: 12px 20px;
        margin-bottom: 10px;
    }
    .panel-box {
        background: #261c16;
        border: 1px solid #4a382c;
        border-radius: 16px;
        padding: 16px 18px;
        height: 100%;
    }
    .section-title {
        font-size: 15px;
        font-weight: 700;
        color: #f7f0e8;
        margin-bottom: 10px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .ticket-badge {
        background: #3d2e24;
        color: #f0d0b0;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
    }
    .score-banner {
        background: #2e221c;
        border: 1px solid #d08a5a;
        border-radius: 14px;
        padding: 12px 14px;
        margin-top: 8px;
    }
    .barista-note {
        background: #32261f;
        border-left: 3px solid #d08a5a;
        padding: 10px 14px;
        border-radius: 0 12px 12px 0;
        font-size: 13px;
        line-height: 1.4;
        font-style: italic;
        margin-top: 10px;
        color: #f7f0e8;
    }
    .closed-box {
        background: linear-gradient(135deg, #2e221c 0%, #1c1410 100%);
        border: 2px solid #b87058;
        border-radius: 18px;
        padding: 50px 30px;
        text-align: center;
        margin-top: 40px;
    }
    /* Slider track styling */
    div[data-baseweb="slider"] > div > div > div {
        background: #3d2e24 !important;
    }
    div[data-baseweb="slider"] > div > div > div > div {
        background: #d08a5a !important;
    }
    /* Primary button */
    .stButton > button[kind="primary"] {
        background-color: #d08a5a !important;
        border-color: #d08a5a !important;
        color: #1c1410 !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        height: 42px;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #c07a4a !important;
    }
    .stCaption {
        color: #c8b8a8 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- IST Clock & Office Hours Check ---
ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
ist_str = ist_now.strftime("%a, %d %b %Y • %I:%M:%S %p IST")
is_weekday = ist_now.weekday() < 5  # Mon=0 .. Fri=4
is_office_hours = datetime.time(8, 0) <= ist_now.time() < datetime.time(18, 0)
is_open = is_weekday and is_office_hours

# --- Top Header Bar + Discreet Developer Mode Toggle ---
head_col, dev_col = st.columns([6.5, 1])
with head_col:
    st.markdown(
        f"""
        <div class="top-bar">
            <div style="display:flex; align-items:center; gap:12px;">
                <span style="font-size:22px; font-weight:800; color:#f7f0e8;">☕ Daily Brew Station</span>
                <span style="font-size:12px; color:#c8b8a8;">Your daily coffee, your way.</span>
            </div>
            <div style="font-size:13px; font-weight:600; color:#d08a5a;">
                🇮🇳 {ist_str}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with dev_col:
    st.markdown("<div style='padding-top:8px;'></div>", unsafe_allow_html=True)
    dev_mode = st.checkbox("🛠️ Dev", value=False, help="Toggle Developer Mode (unlocks off-hours testing)")

# --- Office Closed Gate (Bypassed only if Dev Mode is ON) ---
if not is_open and not dev_mode:
    st.markdown(
        """
        <div class="closed-box">
            <div style="font-size:48px; margin-bottom:10px;">🔒☕</div>
            <h2 style="color:#e8c4b0; margin:0 0 10px 0;">
                Coffee corner is closed for now.
            </h2>
            <p style="color:#d4c4b8; font-size:15px; margin:0;">
                Open hours: <strong>Monday – Friday, 08:00 AM to 06:00 PM</strong>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# --- Plain-Text File Loaders ---
BASE_DIR = Path(__file__).parent

DEFAULT_JUST_FINISHED = [
    "Waiting till coffee time with nothing else to do",
    "Staring at excel for exactly {mins} minutes",
    "Irritating TR meeting got over",
    "Mentoring mentees for 10 mins straight. Now i am tired",
    "Mentees getting under my skin",
    "Machining in SAP for last {mins} minutes. I deserve coffee now",
]

DEFAULT_UP_NEXT = [
    "TR meeting in 10 mins for 2 hrs straight. I need energy",
    "Going to give my mentee a piece of my mind. Need coffee to sound tough",
    "Machining in SAP for next 20 minutes. I shouldn't sleep off",
]


def load_lines_file(filename: str, fallback: list[str] | None = None) -> list[str]:
    file_path = BASE_DIR / filename
    try:
        if file_path.exists():
            lines = [
                line.strip()
                for line in file_path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
            if lines:
                return lines
    except Exception:
        pass
    return fallback if fallback is not None else []


def load_system_instruction() -> str:
    default_prompt = (
        "You are the witty, teasing judge of Caffeine Protocol at CUNADO office. Do NOT use any personal names. "
        "Give the player's brew a funny custom drink name in bold, tease them in 2-3 punchy sentences about what happens "
        "during their TR meeting, mentee talk, or SAP session after drinking it based on their score/ratios. Keep it concise."
    )
    prompt_path = BASE_DIR / "prompt.txt"
    try:
        if prompt_path.exists():
            text = prompt_path.read_text(encoding="utf-8").strip()
            if text:
                return text
    except Exception:
        pass
    return default_prompt


# --- Live Rotating Coffee Facts Display (Reads solely from coffee_facts.txt) ---
def render_coffee_facts_ticker():
    facts = load_lines_file("coffee_facts.txt")
    if not facts:
        return

    shuffled_facts = facts.copy()
    random.shuffle(shuffled_facts)
    facts_json = json.dumps(shuffled_facts)

    html_code = f"""
    <div style="
        background: #261c16;
        border: 1px solid #4a382c;
        border-radius: 16px;
        padding: 14px 16px;
        font-family: 'Source Sans Pro', sans-serif;
        color: #f7f0e8;
        box-sizing: border-box;
    ">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <span style="font-size:12px; color:#d08a5a; font-weight:bold; letter-spacing:0.6px;">
          💡 TODAY'S COFFEE NOTE
        </span>
        <span id="fact-counter" style="font-size:11px; color:#c8b8a8;">1 / {len(shuffled_facts)}</span>
      </div>
      <div id="fact-text" style="
          font-size: 13px;
          line-height: 1.45;
          color: #efe6df;
          min-height: 54px;
          transition: opacity 0.4s ease;
      ">
        {shuffled_facts[0]}
      </div>
      <div style="width:100%; height:3px; background:#3d2e24; border-radius:2px; margin-top:8px; overflow:hidden;">
        <div id="fact-bar" style="width:0%; height:100%; background:#d08a5a; transition: width 7s linear;"></div>
      </div>
    </div>

    <script>
      const facts = {facts_json};
      let idx = 0;
      const textEl = document.getElementById("fact-text");
      const countEl = document.getElementById("fact-counter");
      const barEl = document.getElementById("fact-bar");

      function restartBar() {{
        barEl.style.transition = "none";
        barEl.style.width = "0%";
        void barEl.offsetWidth;
        barEl.style.transition = "width 7s linear";
        barEl.style.width = "100%";
      }}

      restartBar();

      setInterval(() => {{
        textEl.style.opacity = 0;
        setTimeout(() => {{
          idx = (idx + 1) % facts.length;
          textEl.textContent = facts[idx];
          countEl.textContent = (idx + 1) + " / " + facts.length;
          textEl.style.opacity = 1;
          restartBar();
        }}, 350);
      }}, 7000);
    </script>
    """
    components.html(html_code, height=130)


# --- Dynamic Work Update Generator ---
OFFICE_TIMES = [
    ("09:15 AM", 9),
    ("10:05 AM", 10),
    ("11:30 AM", 11),
    ("02:15 PM", 14),
    ("03:40 PM", 15),
    ("04:50 PM", 16),
]

ROAST_OPTIONS = [
    "Light-Medium Arabica (High Clarity)",
    "Medium-Dark Arabica (Low Jitter)",
    "High-Caffeine Robusta (Strong Kick)",
    "Swiss Water Decaf / Half-Caf",
]

METHOD_OPTIONS = [
    "Espresso / Cortado (45s)",
    "V60 Pour-Over (2.5m)",
    "French Press (4m)",
    "Flash-Chilled Cold Brew (30s)",
]


def infer_prev_tag(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("irritat", "under my skin", "annoy", "angry", "stress", "frustrat")):
        return "irritated"
    if "excel" in low or "spreadsheet" in low:
        return "excel"
    if "tired" in low or "exhaust" in low or "sleep" in low:
        return "tired"
    if "sap" in low or "machin" in low:
        return "sap"
    return "neutral"


def infer_next_tag(text: str) -> str:
    low = text.lower()
    if "tr" in low or "meeting" in low or "2 hrs" in low:
        return "tr_meeting"
    if "mentee" in low or "tough" in low or "piece of my mind" in low:
        return "mentee_talk"
    if "sap" in low or "machin" in low or "sleep off" in low:
        return "sap_next"
    return "general"


def generate_work_update() -> dict:
    time_label, hour = random.choice(OFFICE_TIMES)

    finished_list = load_lines_file("just_finished.txt", DEFAULT_JUST_FINISHED)
    next_list = load_lines_file("up_next.txt", DEFAULT_UP_NEXT)

    raw_prev = random.choice(finished_list)
    raw_next = random.choice(next_list)

    rand_mins = random.randint(20, 40) if "sap" in raw_prev.lower() else random.randint(30, 90)
    prev_text = raw_prev.replace("{mins}", str(rand_mins))
    next_text = raw_next.replace("{mins}", str(random.randint(15, 60)))

    return {
        "time": time_label,
        "hour": hour,
        "previous": prev_text,
        "prev_tag": infer_prev_tag(prev_text),
        "upcoming": next_text,
        "next_tag": infer_next_tag(next_text),
    }


# --- Target Chemistry & Grading ---
def get_optimal_target(scenario: dict) -> dict:
    hour = scenario["hour"]
    prev_tag = scenario["prev_tag"]
    next_tag = scenario["next_tag"]

    bean_pct = 20
    milk_pct = 20
    roast = ROAST_OPTIONS[1]
    method = METHOD_OPTIONS[1]
    temp = "Hot"

    if next_tag == "tr_meeting":
        method = METHOD_OPTIONS[0]
        roast = ROAST_OPTIONS[2]
        bean_pct = 26
        milk_pct = 22
    elif next_tag == "mentee_talk":
        method = METHOD_OPTIONS[2]
        roast = ROAST_OPTIONS[1]
        bean_pct = 28
        milk_pct = 8
    elif next_tag == "sap_next":
        method = METHOD_OPTIONS[1]
        roast = ROAST_OPTIONS[0]
        bean_pct = 24
        milk_pct = 12

    if prev_tag == "irritated":
        milk_pct = min(40, milk_pct + 12)
        bean_pct = max(12, bean_pct - 4)
        roast = ROAST_OPTIONS[1]
    elif prev_tag == "excel":
        bean_pct = min(35, bean_pct + 4)
        milk_pct = max(5, milk_pct - 4)
    elif prev_tag == "tired":
        bean_pct = min(35, bean_pct + 4)
    elif prev_tag == "sap":
        milk_pct = min(35, milk_pct + 5)

    if hour >= 15 and next_tag == "sap_next":
        temp = "Iced"

    water_pct = 100 - bean_pct - milk_pct
    return {
        "bean_pct": bean_pct,
        "water_pct": water_pct,
        "milk_pct": milk_pct,
        "roast": roast,
        "method": method,
        "temp": temp,
    }


def rate_player_brew(player: dict, target: dict) -> dict:
    score = 100
    score -= abs(player["bean_pct"] - target["bean_pct"]) * 1.4
    score -= abs(player["milk_pct"] - target["milk_pct"]) * 1.0
    score -= abs(player["water_pct"] - target["water_pct"]) * 0.6
    if player["roast"] != target["roast"]:
        score -= 12
    if player["method"] != target["method"]:
        score -= 10
    if player["temp"] != target["temp"]:
        score -= 10

    final_score = max(0, min(100, round(score)))
    if final_score >= 90:
        grade = "S — Master Barista 🏆"
    elif final_score >= 78:
        grade = "A — Dialed In ✨"
    elif final_score >= 62:
        grade = "B — Drinkable 👍"
    elif final_score >= 45:
        grade = "C — Questionable 😬"
    else:
        grade = "F — HR Incident 💀"
    return {"score": final_score, "grade": grade}


# --- Richer Coffee Cup Visualization ---
def render_compact_mug(bean_h: int, water_h: int, milk_h: int, temp: str, is_stressed: bool):
    is_iced = temp == "Iced"
    shake_css = "animation: jitter 0.4s ease-in-out 4;" if is_stressed else ""
    steam_display = "none" if is_iced else "flex"
    ice_display = "block" if is_iced else "none"

    html_code = f"""
    <div style="display:flex; justify-content:center; align-items:center; padding: 4px 0; font-family: sans-serif;">
      <style>
        @keyframes rise {{
          0% {{ transform: translateY(0) scaleX(1); opacity: 0; }}
          40% {{ opacity: 0.8; }}
          100% {{ transform: translateY(-28px) scaleX(1.3); opacity: 0; }}
        }}
        @keyframes jitter {{
          0%, 100% {{ transform: rotate(0deg); }}
          25% {{ transform: rotate(-2.5deg); }}
          75% {{ transform: rotate(2.5deg); }}
        }}
        .mug-wrapper {{
          position: relative;
          display: flex;
          flex-direction: column;
          align-items: center;
          {shake_css}
        }}
        .steam-box {{
          display: {steam_display};
          gap: 12px;
          height: 28px;
          margin-bottom: 4px;
        }}
        .steam {{
          width: 6px;
          height: 20px;
          background: rgba(255, 248, 240, 0.6);
          border-radius: 12px;
          filter: blur(3px);
          animation: rise 2.4s infinite ease-in-out;
        }}
        .steam:nth-child(2) {{ animation-delay: 0.7s; }}
        .steam:nth-child(3) {{ animation-delay: 1.4s; }}
        .mug {{
          position: relative;
          width: 130px;
          height: 145px;
          border: 3.5px solid #e8d8c8;
          border-top: none;
          border-radius: 0 0 22px 22px;
          overflow: hidden;
          background: rgba(40, 28, 20, 0.4);
          display: flex;
          flex-direction: column-reverse;
          box-shadow: inset 0 -4px 8px rgba(0,0,0,0.15);
        }}
        .handle {{
          position: absolute;
          right: -26px;
          top: 42px;
          width: 22px;
          height: 62px;
          border: 4.5px solid #e8d8c8;
          border-left: none;
          border-radius: 0 16px 16px 0;
        }}
        .layer {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 11px;
          font-weight: 700;
          transition: height 0.4s ease;
        }}
        .bean-layer {{ height: {bean_h}%; background: linear-gradient(180deg, #4a2c14 0%, #2c1608 100%); color: #f7f0e8; }}
        .milk-layer {{ height: {milk_h}%; background: linear-gradient(180deg, #f5e6d4 0%, #e8d4bc 100%); color: #3a2210; }}
        .water-layer {{ height: {water_h}%; background: linear-gradient(180deg, rgba(180, 120, 80, 0.75) 0%, rgba(140, 90, 55, 0.8) 100%); color: #ffffff; }}
        .ice {{
          display: {ice_display};
          position: absolute;
          top: 12px; left: 18px; width: 22px; height: 22px;
          background: rgba(220, 245, 255, 0.6);
          border: 1px solid rgba(255,255,255,0.85);
          border-radius: 4px; transform: rotate(15deg);
        }}
        .ice2 {{
          display: {ice_display};
          position: absolute;
          top: 16px; right: 20px; width: 20px; height: 20px;
          background: rgba(220, 245, 255, 0.55);
          border: 1px solid rgba(255,255,255,0.85);
          border-radius: 4px; transform: rotate(-18deg);
        }}
      </style>
      <div class="mug-wrapper">
        <div class="steam-box">
          <div class="steam"></div><div class="steam"></div><div class="steam"></div>
        </div>
        <div class="handle"></div>
        <div class="mug">
          <div class="ice"></div><div class="ice2"></div>
          <div class="layer bean-layer">{f"Beans {bean_h}%" if bean_h >= 12 else ""}</div>
          <div class="layer milk-layer">{f"Milk {milk_h}%" if milk_h >= 12 else ""}</div>
          <div class="layer water-layer">{f"Water {water_h}%" if water_h >= 12 else ""}</div>
        </div>
      </div>
    </div>
    """
    components.html(html_code, height=185)


# --- Free-Tier Model Fallback & Clean Commentary ---
def get_offline_quip(score: int) -> str:
    if score >= 85:
        return "**The CUNADO Executive Pour:** Smooth, dialed-in, and ready to conquer SAP and TR meetings without a single blink."
    elif score >= 60:
        return "**The Desk-Survival Mug:** Not quite barista-champion ratios, but it will keep your eyes open until the next coffee break."
    else:
        return "**The HR Escalation Roast:** Bold choice—one sip of this mix and either you're vibrating through the ceiling or napping on the keyboard."


def get_barista_verdict(scenario: dict, player: dict, target: dict, rating: dict) -> str:
    api_key = st.secrets.get("GEMINI_API_KEY", None)
    if not api_key:
        return get_offline_quip(rating["score"])

    client = genai.Client(api_key=api_key)
    prompt = f"""
    Work Update: Time {scenario['time']} | Just Finished: {scenario['previous']} | Up Next: {scenario['upcoming']}
    Player Brew: {player['bean_pct']}% Beans ({player['roast']}), {player['water_pct']}% Water, {player['milk_pct']}% Milk, {player['method']} ({player['temp']})
    Target Brew: {target['bean_pct']}% Beans ({target['roast']}), {target['water_pct']}% Water, {target['milk_pct']}% Milk, {target['method']} ({target['temp']})
    Score: {rating['score']}/100 ({rating['grade']})
    """
    sys_instruction = load_system_instruction()

    candidate_models = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
    ]

    try:
        available = [
            m.name.replace("models/", "")
            for m in client.models.list()
            if "flash" in m.name.lower() and "gemini" in m.name.lower()
        ]
        for m_name in available:
            if m_name not in candidate_models:
                candidate_models.append(m_name)
    except Exception:
        pass

    for model_name in candidate_models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=sys_instruction,
                    temperature=0.85,
                ),
            )
            if response and response.text:
                return response.text
        except Exception:
            continue

    return get_offline_quip(rating["score"])


# --- Session State ---
if "scenario" not in st.session_state or "prev_tag" not in st.session_state.scenario:
    st.session_state.scenario = generate_work_update()
    st.session_state.last_result = None
if "rounds_played" not in st.session_state:
    st.session_state.rounds_played = 0
if "total_score" not in st.session_state:
    st.session_state.total_score = 0
if "last_result" not in st.session_state:
    st.session_state.last_result = None


def next_round():
    st.session_state.scenario = generate_work_update()
    st.session_state.last_result = None


sc = st.session_state.scenario
avg_score = (
    round(st.session_state.total_score / st.session_state.rounds_played)
    if st.session_state.rounds_played > 0
    else 0
)

# --- 3-Column Single-Screen Layout ---
col_left, col_mid, col_right = st.columns([1.05, 1.15, 1.2], gap="medium")

# COLUMN 1: Work Update
with col_left:
    st.markdown(
        f"""
        <div class="panel-box">
            <div class="section-title">☕ Today at the Brew Station</div>
            <div style="display:flex; justify-content:flex-end; margin-bottom:6px;">
                <span class="ticket-badge">🕒 {sc['time']}</span>
            </div>
            <p style="margin:6px 0; font-size:14px;"><strong>⏪ Just Finished:</strong><br>{sc['previous']}</p>
            <p style="margin:8px 0 4px 0; font-size:14px;"><strong>⏩ Up Next:</strong><br>{sc['upcoming']}</p>
            <hr style="border-color:#4a382c; margin:10px 0;">
            <div style="display:flex; justify-content:space-between; font-size:13px; color:#d4c4b8;">
                <span>Cups served: <strong>{st.session_state.rounds_played}</strong></span>
                <span>Avg vibe: <strong style="color:#d08a5a;">{avg_score}%</strong></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("🎲 New scene", use_container_width=True):
        next_round()
        st.rerun()

    render_coffee_facts_ticker()

# COLUMN 2: Brew Controls
with col_mid:
    st.markdown('<div class="section-title">🎛️ Customize Your Brew</div>', unsafe_allow_html=True)
    bean_pct = st.slider("Coffee / Beans (%)", 1, 99, 20, 1)
    max_milk = 99 - bean_pct
    if max_milk > 0:
        milk_pct = st.slider("Milk (%)", 0, max_milk, min(20, max_milk), 1)
    else:
        milk_pct = 0
        st.slider("Milk (%)", 0, 1, 0, 1, disabled=True)
    water_pct = 100 - bean_pct - milk_pct
    st.caption("Adjust the balance for your perfect cup.")
    st.caption(f"💧 Water: **{water_pct}%** • Total: **100%**")

    roast_choice = st.selectbox("Bean Roast", ROAST_OPTIONS)
    method_choice = st.selectbox("Process", METHOD_OPTIONS)
    temp_choice = st.radio("Temp", ["Hot", "Iced"], horizontal=True)

    if st.button("☕ Brew My Coffee →", type="primary", use_container_width=True):
        player_brew = {
            "bean_pct": bean_pct,
            "water_pct": water_pct,
            "milk_pct": milk_pct,
            "roast": roast_choice,
            "method": method_choice,
            "temp": temp_choice,
        }
        target_brew = get_optimal_target(sc)
        rating = rate_player_brew(player_brew, target_brew)
        verdict = get_barista_verdict(sc, player_brew, target_brew, rating)

        st.session_state.rounds_played += 1
        st.session_state.total_score += rating["score"]
        st.session_state.last_result = {
            "rating": rating,
            "target": target_brew,
            "verdict": verdict,
        }

# COLUMN 3: Mug Preview
with col_right:
    st.markdown('<div class="section-title">✨ Your Brew Preview</div>', unsafe_allow_html=True)
    render_compact_mug(
        bean_pct,
        water_pct,
        milk_pct,
        temp_choice,
        is_stressed=(sc["prev_tag"] == "irritated"),
    )

    if st.session_state.last_result:
        res = st.session_state.last_result
        r = res["rating"]
        t = res["target"]
        st.markdown(
            f"""
            <div class="score-banner">
                <div style="font-size:16px; font-weight:bold; color:#d08a5a;">
                    {r['score']}/100 &mdash; {r['grade']}
                </div>
                <div style="font-size:12px; color:#d4c4b8; margin-top:4px;">
                    <strong>🎯 Optimal:</strong> {t['bean_pct']}% Beans / {t['water_pct']}% Water / {t['milk_pct']}% Milk &bull; {t['roast']} &bull; {t['method']} ({t['temp']})
                </div>
            </div>
            <div class="barista-note">{res['verdict']}</div>
            """,
            unsafe_allow_html=True,
        )
