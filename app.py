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

# --- Compact Single-Screen CSS ---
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
        background-color: #12100e;
        color: #f3ece7;
    }
    div[data-testid="stVerticalBlock"] > div {
        gap: 0.45rem !important;
    }
    .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #1b1714;
        border: 1px solid #38302a;
        border-radius: 10px;
        padding: 8px 16px;
        margin-bottom: 6px;
    }
    .panel-box {
        background: #1a1613;
        border: 1px solid #38302a;
        border-radius: 12px;
        padding: 12px 14px;
        height: 100%;
    }
    .ticket-badge {
        background: #332922;
        color: #f5cba7;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: bold;
    }
    .score-banner {
        background: #241e19;
        border: 1px solid #d49a6a;
        border-radius: 10px;
        padding: 10px 12px;
        margin-top: 6px;
    }
    .barista-note {
        background: #26201c;
        border-left: 3px solid #d49a6a;
        padding: 8px 12px;
        border-radius: 0 8px 8px 0;
        font-size: 13px;
        line-height: 1.35;
        font-style: italic;
        margin-top: 8px;
    }
    .closed-box {
        background: linear-gradient(135deg, #241916 0%, #171210 100%);
        border: 2px solid #8c3b2b;
        border-radius: 16px;
        padding: 50px 30px;
        text-align: center;
        margin-top: 40px;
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
            <div style="display:flex; align-items:center; gap:10px;">
                <span style="font-size:22px; font-weight:800; color:#f3ece7;">☕ Caffeine Protocol</span>
                <span style="font-size:12px; color:#a89b91;">| CUNADO Office Edition</span>
            </div>
            <div style="font-size:13px; font-weight:600; color:#d49a6a;">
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
            <h2 style="color:#ff8a75; margin:0 0 10px 0;">
                CUNADO office is closed. No coffee for you till the next working day!!
            </h2>
            <p style="color:#cbbeb5; font-size:15px; margin:0;">
                CUNADO coffee hours : <strong>Monday – Friday, 08:00 AM to 06:00 PM</strong>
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

DEFAULT_COFFEE_FACTS = [
    "Light roast coffee actually has slightly more caffeine by volume than dark roast.",
    "Coffee beans are technically the roasted seeds of a bright red cherry-like fruit.",
    "Your cortisol levels peak between 8–9 AM; coffee hits hardest around 9:30–11:30 AM.",
    "Robusta beans pack nearly double the caffeine of Arabica—and twice the bitterness.",
    "Espresso has less caffeine per serving than a full mug of drip or pour-over coffee.",
    "Adding a pinch of salt to bitter coffee neutralizes bitterness better than sugar.",
    "Cold brew is up to 67% less acidic than hot-brewed coffee, making it easier on the stomach.",
    "Caffeine takes about 20 minutes to hit your bloodstream and has a 5-hour half-life.",
    "Finland consumes the most coffee per capita in the world—around 12 kg per person yearly.",
    "Coffee was originally eaten as an energy snack mixed with animal fat in ancient Ethiopia.",
    "Smelling fresh coffee alone can wake up brain activity before you even take a sip.",
    "Decaf coffee isn't 100% caffeine-free—it still retains about 2 to 5 mg per cup.",
]


def load_lines_file(filename: str, fallback: list[str]) -> list[str]:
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
    return fallback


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


# --- Live Rotating Coffee Facts Display (7-second interval, zero page rerun) ---
def render_coffee_facts_ticker():
    facts = load_lines_file("coffee_facts.txt", DEFAULT_COFFEE_FACTS)
    shuffled_facts = facts.copy()
    random.shuffle(shuffled_facts)
    facts_json = json.dumps(shuffled_facts)

    html_code = f"""
    <div style="
        background: #1a1613;
        border: 1px solid #38302a;
        border-radius: 12px;
        padding: 12px 14px;
        font-family: 'Source Sans Pro', sans-serif;
        color: #f3ece7;
        box-sizing: border-box;
    ">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <span style="font-size:12px; color:#d49a6a; font-weight:bold; letter-spacing:0.8px;">
          💡 COFFEE FACTS
        </span>
        <span id="fact-counter" style="font-size:11px; color:#a89b91;">1 / {len(shuffled_facts)}</span>
      </div>
      <div id="fact-text" style="
          font-size: 13px;
          line-height: 1.4;
          color: #e6dcd5;
          min-height: 54px;
          transition: opacity 0.4s ease;
      ">
        {shuffled_facts[0]}
      </div>
      <div style="width:100%; height:3px; background:#2b241f; border-radius:2px; margin-top:8px; overflow:hidden;">
        <div id="fact-bar" style="width:0%; height:100%; background:#d49a6a; transition: width 7s linear;"></div>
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


# --- Compact Animated Mug ---
def render_compact_mug(bean_h: int, water_h: int, milk_h: int, temp: str, is_stressed: bool):
    is_iced = temp == "Iced"
    shake_css = "animation: jitter 0.4s ease-in-out 4;" if is_stressed else ""
    steam_display = "none" if is_iced else "flex"
    ice_display = "block" if is_iced else "none"

    html_code = f"""
    <div style="display:flex; justify-content:center; align-items:center; padding: 2px 0; font-family: sans-serif;">
      <style>
        @keyframes rise {{
          0% {{ transform: translateY(0) scaleX(1); opacity: 0; }}
          50% {{ opacity: 0.7; }}
          100% {{ transform: translateY(-22px) scaleX(1.2); opacity: 0; }}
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
          gap: 10px;
          height: 22px;
          margin-bottom: 2px;
        }}
        .steam {{
          width: 5px;
          height: 16px;
          background: rgba(255, 255, 255, 0.45);
          border-radius: 10px;
          filter: blur(2.5px);
          animation: rise 2s infinite ease-in-out;
        }}
        .steam:nth-child(2) {{ animation-delay: 0.6s; }}
        .steam:nth-child(3) {{ animation-delay: 1.2s; }}
        .mug {{
          position: relative;
          width: 105px;
          height: 120px;
          border: 3px solid #d7ccc8;
          border-top: none;
          border-radius: 0 0 18px 18px;
          overflow: hidden;
          background: rgba(255, 255, 255, 0.05);
          display: flex;
          flex-direction: column-reverse;
        }}
        .handle {{
          position: absolute;
          right: -22px;
          top: 38px;
          width: 18px;
          height: 54px;
          border: 4px solid #d7ccc8;
          border-left: none;
          border-radius: 0 14px 14px 0;
        }}
        .layer {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 10px;
          font-weight: bold;
          transition: height 0.35s ease;
        }}
        .bean-layer {{ height: {bean_h}%; background: #2c1608; color: #f3ece7; }}
        .milk-layer {{ height: {milk_h}%; background: #e8d8c8; color: #2c1608; }}
        .water-layer {{ height: {water_h}%; background: rgba(141, 91, 56, 0.65); color: #ffffff; }}
        .ice {{
          display: {ice_display};
          position: absolute;
          top: 10px; left: 16px; width: 20px; height: 20px;
          background: rgba(220, 245, 255, 0.55);
          border: 1px solid rgba(255,255,255,0.8);
          border-radius: 4px; transform: rotate(15deg);
        }}
        .ice2 {{
          display: {ice_display};
          position: absolute;
          top: 14px; right: 18px; width: 18px; height: 18px;
          background: rgba(220, 245, 255, 0.5);
          border: 1px solid rgba(255,255,255,0.8);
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
    components.html(html_code, height=155)


# --- Free-
