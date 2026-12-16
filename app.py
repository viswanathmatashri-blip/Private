import datetime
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
        padding-top: 0.75rem !important;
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
        margin-bottom: 8px;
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

# --- Top Header Bar ---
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

# --- Office Closed Gate ---
if not is_open:
    st.markdown(
        f"""
        <div class="closed-box">
            <div style="font-size:48px; margin-bottom:10px;">🔒☕</div>
            <h2 style="color:#ff8a75; margin:0 0 10px 0;">
                CUNADO office is closed. No coffee for you till the next working day!!
            </h2>
            <p style="color:#cbbeb5; font-size:15px; margin:0;">
                Operating Hours: <strong>Monday – Friday, 08:00 AM to 06:00 PM IST</strong><br>
                Current IST Time: <strong>{ist_str}</strong>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # Optional discreet test toggle at bottom for off-hours testing
    with st.expander("🛠️ Developer Override (Test Outside Office Hours)"):
        if not st.checkbox("Temporarily unlock espresso machine for testing"):
            st.stop()
    else:
        st.stop()

# --- Scenario Pool ---
SCENARIOS = [
    {
        "time": "08:45 AM",
        "hour": 8,
        "previous": "Stuck in Morning Traffic (Groggy)",
        "upcoming": "Deep Coding / Analytical Sprint",
        "hint": "Morning fog needs high clarity, strong coffee ratio, and minimal milk.",
    },
    {
        "time": "10:05 AM",
        "hour": 10,
        "previous": "Irritating / Stressful Budget Meeting",
        "upcoming": "Precision Machining / Hands-On Work",
        "hint": "Fast brew, zero hand jitters, and warm milk to calm post-meeting stress.",
    },
    {
        "time": "01:30 PM",
        "hour": 13,
        "previous": "Heavy Carb Lunch (Post-Lunch Slump)",
        "upcoming": "Long Client / Strategy Meeting (2 hrs)",
        "hint": "Steady slow-release caffeine and balanced milk to avoid a mid-pitch crash.",
    },
    {
        "time": "03:45 PM",
        "hour": 15,
        "previous": "Heavy Physical / Shop Floor Inspection",
        "upcoming": "Wrapping Up Reports & Commute Home",
        "hint": "Late afternoon + physical heat calls for hydration, lighter caffeine, and iced temp.",
    },
    {
        "time": "11:15 AM",
        "hour": 11,
        "previous": "Staring at Spreadsheets for 3 Hours",
        "upcoming": "1-on-1 Performance Review",
        "hint": "Smooth mental reset without making them overly wired or anxious.",
    },
    {
        "time": "05:20 PM",
        "hour": 17,
        "previous": "Urgent Server Outage Fire-Drill",
        "upcoming": "Heading Home for Dinner & Sleep",
        "hint": "High adrenaline already—too much caffeine now will wreck their sleep!",
    },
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


# --- Target Chemistry & Grading ---
def get_optimal_target(scenario: dict) -> dict:
    hour = scenario["hour"]
    prev = scenario["previous"]
    nxt = scenario["upcoming"]

    bean_pct = 20
    milk_pct = 20
    roast = ROAST_OPTIONS[1]
    method = METHOD_OPTIONS[1]
    temp = "Hot"

    if hour < 10:
        bean_pct += 10
        milk_pct -= 10
        roast = ROAST_OPTIONS[0]
    elif hour >= 17:
        bean_pct = 10
        milk_pct = 25
        roast = ROAST_OPTIONS[3]

    if "Machining" in nxt:
        method = METHOD_OPTIONS[0]
        roast = ROAST_OPTIONS[1]
        bean_pct = 16
        milk_pct = 18
    elif "Long Client" in nxt:
        method = METHOD_OPTIONS[2]
        bean_pct = 22
        milk_pct = 28
    elif "Coding" in nxt:
        method = METHOD_OPTIONS[1]
        bean_pct = 28
        milk_pct = 8
    elif "Wrapping Up" in nxt:
        temp = "Iced"
        method = METHOD_OPTIONS[3]
        bean_pct = 14
        milk_pct = 20

    if "Irritating" in prev or "Outage" in prev:
        milk_pct = min(40, milk_pct + 12)
        bean_pct = max(10, bean_pct - 4)
    elif "Physical" in prev:
        temp = "Iced"
        milk_pct = max(10, milk_pct - 10)
        bean_pct = max(12, bean_pct - 4)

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


# --- Gemini Verdict ---
def get_barista_verdict(scenario: dict, player: dict, target: dict, rating: dict) -> str:
    api_key = st.secrets.get("GEMINI_API_KEY", None)
    if not api_key:
        return "Add `GEMINI_API_KEY` in Streamlit Secrets for live teasing barista commentary!"

    client = genai.Client(api_key=api_key)
    prompt = f"""
    Scenario: Time {scenario['time']} | Just Finished: {scenario['previous']} | Up Next: {scenario['upcoming']}
    Player Brew: {player['bean_pct']}% Beans ({player['roast']}), {player['water_pct']}% Water, {player['milk_pct']}% Milk, {player['method']} ({player['temp']})
    Target Brew: {target['bean_pct']}% Beans ({target['roast']}), {target['water_pct']}% Water, {target['milk_pct']}% Milk, {target['method']} ({target['temp']})
    Score: {rating['score']}/100 ({rating['grade']})
    """
    try:
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are the witty, teasing judge of Caffeine Protocol at CUNADO office. Do NOT use any personal names. "
                    "Give the player's brew a funny custom drink name in bold, tease them in 2-3 punchy sentences about what happens "
                    "to the coworker after drinking it based on their score/ratios. Keep it concise so it fits in a compact card."
                ),
                temperature=0.85,
            ),
        )
        return response.text
    except Exception as e:
        return f"Machine hiccup (`{e}`), score: **{rating['score']}/100**."


# --- Session State ---
if "scenario" not in st.session_state:
    st.session_state.scenario = random.choice(SCENARIOS)
if "rounds_played" not in st.session_state:
    st.session_state.rounds_played = 0
if "total_score" not in st.session_state:
    st.session_state.total_score = 0
if "last_result" not in st.session_state:
    st.session_state.last_result = None


def next_round():
    choices = [s for s in SCENARIOS if s != st.session_state.scenario]
    st.session_state.scenario = random.choice(choices)
    st.session_state.last_result = None


sc = st.session_state.scenario
avg_score = (
    round(st.session_state.total_score / st.session_state.rounds_played)
    if st.session_state.rounds_played > 0
    else 0
)

# --- 3-Column Single-Screen Layout ---
col_left, col_mid, col_right = st.columns([1.05, 1.15, 1.2], gap="medium")

# COLUMN 1: Incoming Ticket & Scoreboard
with col_left:
    st.markdown(
        f"""
        <div class="panel-box">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-size:12px; color:#d49a6a; font-weight:bold; letter-spacing:0.8px;">📋 OFFICE TICKET</span>
                <span class="ticket-badge">🕒 {sc['time']}</span>
            </div>
            <p style="margin:6px 0; font-size:14px;"><strong>⏪ Just Finished:</strong><br>{sc['previous']}</p>
            <p style="margin:8px 0 4px 0; font-size:14px;"><strong>⏩ Up Next:</strong><br>{sc['upcoming']}</p>
            <hr style="border-color:#38302a; margin:10px 0;">
            <div style="display:flex; justify-content:space-between; font-size:13px; color:#cbbeb5;">
                <span>Served: <strong>{st.session_state.rounds_played}</strong></span>
                <span>Avg Rating: <strong style="color:#d49a6a;">{avg_score}%</strong></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("🎲 New Order / Skip", use_container_width=True):
        next_round()
        st.rerun()

# COLUMN 2: Compact Brew Controls
with col_mid:
    st.markdown("**🎛️ Craft Your Brew**")
    bean_pct = st.slider("Coffee / Beans (%)", 5, 45, 20, 1)
    max_milk = 100 - bean_pct - 10
    milk_pct = st.slider("Milk (%)", 0, max_milk, min(20, max_milk), 1)
    water_pct = 100 - bean_pct - milk_pct
    st.caption(f"💧 Water: **{water_pct}%** &bull; Total: **100%**")

    roast_choice = st.selectbox("Bean Roast", ROAST_OPTIONS)
    method_choice = st.selectbox("Process", METHOD_OPTIONS)
    temp_choice = st.radio("Temp", ["Hot", "Iced"], horizontal=True)

    if st.button("☕ Serve & Rate Brew", type="primary", use_container_width=True):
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

# COLUMN 3: Live Mug + Instant Rating & Verdict
with col_right:
    render_compact_mug(
        bean_pct,
        water_pct,
        milk_pct,
        temp_choice,
        is_stressed=("Irritating" in sc["previous"] or "Outage" in sc["previous"]),
    )

    if st.session_state.last_result:
        res = st.session_state.last_result
        r = res["rating"]
        t = res["target"]
        st.markdown(
            f"""
            <div class="score-banner">
                <div style="font-size:16px; font-weight:bold; color:#d49a6a;">
                    {r['score']}/100 &mdash; {r['grade']}
                </div>
                <div style="font-size:12px; color:#cbbeb5; margin-top:4px;">
                    <strong>🎯 Optimal:</strong> {t['bean_pct']}% Beans / {t['water_pct']}% Water / {t['milk_pct']}% Milk &bull; {t['roast']} &bull; {t['method']} ({t['temp']})
                </div>
            </div>
            <div class="barista-note">{res['verdict']}</div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="panel-box" style="text-align:center; color:#a89b91; font-size:13px; margin-top:8px;">
                Adjust the sliders &amp; process on the left, then hit <strong>Serve &amp; Rate Brew</strong> to see your rating here!
            </div>
            """,
            unsafe_allow_html=True,
        )
