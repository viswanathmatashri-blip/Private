import random
import time
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

# --- Page Config ---
st.set_page_config(
    page_title="Caffeine Protocol | Office Barista Game",
    page_icon="☕",
    layout="centered",
)

# --- Custom Styling ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #12100e;
        color: #f3ece7;
    }
    .scenario-box {
        background: linear-gradient(135deg, #231d19 0%, #191512 100%);
        border: 1px solid #4a3d33;
        border-radius: 14px;
        padding: 18px 20px;
        margin-bottom: 18px;
    }
    .score-card {
        background-color: #1e1a17;
        border: 1px solid #38302a;
        border-radius: 12px;
        padding: 18px;
        margin-top: 12px;
    }
    .barista-note {
        background-color: #26201c;
        border-left: 4px solid #d49a6a;
        padding: 14px 18px;
        border-radius: 0 10px 10px 0;
        font-style: italic;
        margin-top: 14px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Scenario Pool ---
SCENARIOS = [
    {
        "time": "08:45 AM",
        "hour": 8,
        "previous": "Stuck in Morning Traffic (Groggy)",
        "upcoming": "Deep Coding / Analytical Sprint",
        "hint": "Early morning brain fog needs high clarity, strong coffee ratio, and minimal heavy milk.",
    },
    {
        "time": "10:05 AM",
        "hour": 10,
        "previous": "Irritating / Stressful Budget Meeting",
        "upcoming": "Precision Machining / Hands-On Work",
        "hint": "Needs a fast brew, zero hand-shaking jitters, and warm milk to calm post-meeting stress.",
    },
    {
        "time": "01:30 PM",
        "hour": 13,
        "previous": "Heavy Carb Lunch (Post-Lunch Slump)",
        "upcoming": "Long Client / Strategy Meeting (2 hrs)",
        "hint": "Needs steady, slow-release caffeine and balanced milk so energy doesn't crash mid-pitch.",
    },
    {
        "time": "03:45 PM",
        "hour": 15,
        "previous": "Heavy Physical / Shop Floor Inspection",
        "upcoming": "Wrapping Up Reports & Commute Home",
        "hint": "Late afternoon + physical heat calls for hydration, lighter caffeine, and a chilled drink.",
    },
    {
        "time": "11:15 AM",
        "hour": 11,
        "previous": "Staring at Spreadsheets for 3 Hours",
        "upcoming": "1-on-1 Performance Review",
        "hint": "Needs a smooth mental reset without making them overly wired or anxious.",
    },
    {
        "time": "05:20 PM",
        "hour": 17,
        "previous": "Urgent Server Outage Fire-Drill",
        "upcoming": "Heading Home for Dinner & Sleep",
        "hint": "High adrenaline already—too much caffeine now will wreck their sleep tonight!",
    },
]

ROAST_OPTIONS = [
    "Light-Medium Arabica (Bright & High Clarity)",
    "Medium-Dark Arabica (Smooth & Low Jitter)",
    "High-Caffeine Robusta Blend (Strong Kick)",
    "Swiss Water Decaf / Half-Caf (Zero Jitters)",
]

METHOD_OPTIONS = [
    "Espresso / Cortado (Fast 45s)",
    "V60 Pour-Over (Clean 2.5m)",
    "French Press (Rich 4m)",
    "Flash-Chilled Cold Brew (30s)",
]


# --- 1. Target Chemistry Engine ---
def get_optimal_target(scenario: dict) -> dict:
    hour = scenario["hour"]
    prev = scenario["previous"]
    nxt = scenario["upcoming"]

    bean_pct = 20
    milk_pct = 20
    roast = ROAST_OPTIONS[1]
    method = METHOD_OPTIONS[1]
    temp = "Hot"

    # Time rules
    if hour < 10:
        bean_pct += 10
        milk_pct -= 10
        roast = ROAST_OPTIONS[0]
    elif hour >= 17:
        bean_pct = 10
        milk_pct = 25
        roast = ROAST_OPTIONS[3]

    # Upcoming rules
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

    # Previous rules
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


# --- 2. Grading Engine ---
def rate_player_brew(player: dict, target: dict) -> dict:
    score = 100

    # Penalize ratio differences
    bean_diff = abs(player["bean_pct"] - target["bean_pct"])
    milk_diff = abs(player["milk_pct"] - target["milk_pct"])
    water_diff = abs(player["water_pct"] - target["water_pct"])

    score -= bean_diff * 1.4
    score -= milk_diff * 1.0
    score -= water_diff * 0.6

    # Penalize wrong roast, method, or temperature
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
        grade = "C — Questionable Mix 😬"
    else:
        grade = "F — HR Incident 💀"

    return {"score": final_score, "grade": grade}


# --- 3. Dynamic HTML/CSS Animated Coffee Mug ---
def render_animated_mug(bean_h: int, water_h: int, milk_h: int, temp: str, is_stressed: bool):
    is_iced = temp == "Iced"
    shake_css = "animation: jitter 0.4s ease-in-out 4;" if is_stressed else ""
    steam_display = "none" if is_iced else "flex"
    ice_display = "block" if is_iced else "none"

    html_code = f"""
    <div style="display:flex; justify-content:center; align-items:center; padding: 10px 0; font-family: sans-serif;">
      <style>
        @keyframes rise {{
          0% {{ transform: translateY(0) scaleX(1); opacity: 0; }}
          50% {{ opacity: 0.7; }}
          100% {{ transform: translateY(-35px) scaleX(1.3); opacity: 0; }}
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
          height: 32px;
          margin-bottom: 4px;
        }}
        .steam {{
          width: 6px;
          height: 22px;
          background: rgba(255, 255, 255, 0.45);
          border-radius: 10px;
          filter: blur(3px);
          animation: rise 2.2s infinite ease-in-out;
        }}
        .steam:nth-child(2) {{ animation-delay: 0.6s; }}
        .steam:nth-child(3) {{ animation-delay: 1.2s; }}
        .mug {{
          position: relative;
          width: 125px;
          height: 155px;
          border: 4px solid #d7ccc8;
          border-top: none;
          border-radius: 0 0 24px 24px;
          overflow: hidden;
          background: rgba(255, 255, 255, 0.05);
          box-shadow: 0 10px 25px rgba(0,0,0,0.5);
          display: flex;
          flex-direction: column-reverse;
        }}
        .handle {{
          position: absolute;
          right: -30px;
          top: 52px;
          width: 24px;
          height: 70px;
          border: 5px solid #d7ccc8;
          border-left: none;
          border-radius: 0 20px 20px 0;
        }}
        .layer {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 11px;
          font-weight: bold;
          transition: height 0.4s ease;
        }}
        .bean-layer {{
          height: {bean_h}%;
          background: #2c1608;
          color: #f3ece7;
        }}
        .milk-layer {{
          height: {milk_h}%;
          background: #e8d8c8;
          color: #2c1608;
        }}
        .water-layer {{
          height: {water_h}%;
          background: rgba(141, 91, 56, 0.65);
          color: #ffffff;
        }}
        .ice {{
          display: {ice_display};
          position: absolute;
          top: 12px;
          left: 20px;
          width: 24px;
          height: 24px;
          background: rgba(220, 245, 255, 0.55);
          border: 1px solid rgba(255,255,255,0.8);
          border-radius: 5px;
          transform: rotate(15deg);
        }}
        .ice2 {{
          display: {ice_display};
          position: absolute;
          top: 18px;
          right: 22px;
          width: 22px;
          height: 22px;
          background: rgba(220, 245, 255, 0.5);
          border: 1px solid rgba(255,255,255,0.8);
          border-radius: 5px;
          transform: rotate(-18deg);
        }}
      </style>

      <div class="mug-wrapper">
        <div class="steam-box">
          <div class="steam"></div>
          <div class="steam"></div>
          <div class="steam"></div>
        </div>
        <div class="handle"></div>
        <div class="mug">
          <div class="ice"></div>
          <div class="ice2"></div>
          <div class="layer bean-layer">{f"Beans {bean_h}%" if bean_h >= 10 else ""}</div>
          <div class="layer milk-layer">{f"Milk {milk_h}%" if milk_h >= 10 else ""}</div>
          <div class="layer water-layer">{f"Water {water_h}%" if water_h >= 10 else ""}</div>
        </div>
      </div>
    </div>
    """
    components.html(html_code, height=225)


# --- 4. Gemini API Judge & Teasing Barista ---
def get_barista_verdict(scenario: dict, player: dict, target: dict, rating: dict) -> str:
    api_key = st.secrets.get("GEMINI_API_KEY", None)
    if not api_key:
        return (
            f"**Score: {rating['score']}/100 ({rating['grade']})** — "
            "Add your `GEMINI_API_KEY` in Streamlit Secrets to unlock live barista judging and drink naming!"
        )

    client = genai.Client(api_key=api_key)
    prompt = f"""
    Scenario Given to Player:
    - Current Time: {scenario['time']}
    - Just Finished: {scenario['previous']}
    - Up Next: {scenario['upcoming']}

    Player's Brew Choice:
    - Beans: {player['bean_pct']}% ({player['roast']})
    - Water: {player['water_pct']}%
    - Milk: {player['milk_pct']}%
    - Method: {player['method']} ({player['temp']})

    Ideal Target Brew:
    - Beans: {target['bean_pct']}% ({target['roast']})
    - Water: {target['water_pct']}%
    - Milk: {target['milk_pct']}%
    - Method: {target['method']} ({target['temp']})

    Game Score: {rating['score']}/100 ({rating['grade']})
    """

    try:
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are the witty, playfully teasing judge of an office coffee game called Caffeine Protocol. "
                    "Do NOT use any personal names. Given the coworker's situation, what the player brewed, the ideal target, "
                    "and their score out of 100: (1) Give their creation a funny custom drink name in bold, "
                    "(2) Tease them playfully about what happens to the coworker after drinking it (especially if their ratios, "
                    "caffeine level, or temperature were off), and (3) Keep it punchy in 3-4 short sentences."
                ),
                temperature=0.85,
            ),
        )
        return response.text
    except Exception as e:
        return f"Espresso machine hiccuped (`{e}`), but your score is **{rating['score']}/100**!"


# --- 5. Session State Initialization ---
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


# --- 6. Main Game UI ---
header_col1, header_col2 = st.columns([3, 1])
with header_col1:
    st.title("☕ Caffeine Protocol")
with header_col2:
    avg_score = (
        round(st.session_state.total_score / st.session_state.rounds_played)
        if st.session_state.rounds_played > 0
        else 0
    )
    st.metric("Avg Rating", f"{avg_score}%", f"{st.session_state.rounds_played} served")

st.caption("Read the office order below, dial in the optimal coffee chemistry, and serve it for a rating.")

# Scenario Card provided by the game
sc = st.session_state.scenario
st.markdown(
    f"""
    <div class="scenario-box">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <span style="font-size:13px; text-transform:uppercase; letter-spacing:1px; color:#d49a6a; font-weight:bold;">
                📋 Incoming Office Ticket
            </span>
            <span style="background:#332922; padding:4px 10px; border-radius:20px; font-size:13px; font-weight:bold;">
                🕒 {sc['time']}
            </span>
        </div>
        <p style="margin:6px 0;"><strong>⏪ Just Finished:</strong> {sc['previous']}</p>
        <p style="margin:6px 0;"><strong>⏩ Up Next:</strong> {sc['upcoming']}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.button("🎲 Deal Different Scenario", use_container_width=True):
    next_round()
    st.rerun()

st.divider()

# Player Brewing Controls + Live Mug Preview
ctrl_col, mug_col = st.columns([1.3, 1])

with ctrl_col:
    st.subheader("🎛️ Craft Your Brew")
    bean_pct = st.slider("Coffee / Beans (%)", min_value=5, max_value=45, value=20, step=1)
    max_milk = 100 - bean_pct - 10
    milk_pct = st.slider("Milk (%)", min_value=0, max_value=max_milk, value=min(20, max_milk), step=1)
    water_pct = 100 - bean_pct - milk_pct
    st.caption(f"💧 Auto-balanced Water: **{water_pct}%** (Total: 100%)")

    roast_choice = st.selectbox("Bean Roast Profile", ROAST_OPTIONS)
    method_choice = st.selectbox("Brewing Process", METHOD_OPTIONS)
    temp_choice = st.radio("Serving Temp", ["Hot", "Iced"], horizontal=True)

with mug_col:
    st.subheader("🥤 Live Mix")
    render_animated_mug(
        bean_pct,
        water_pct,
        milk_pct,
        temp_choice,
        is_stressed=("Irritating" in sc["previous"] or "Outage" in sc["previous"]),
    )

# Serve & Rate Button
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

    with st.status("Customer taking the first sip...", expanded=False) as status:
        time.sleep(0.6)
        verdict = get_barista_verdict(sc, player_brew, target_brew, rating)
        status.update(label=f"Rated: {rating['score']}/100!", state="complete")

    st.session_state.rounds_played += 1
    st.session_state.total_score += rating["score"]
    st.session_state.last_result = {
        "rating": rating,
        "target": target_brew,
        "player": player_brew,
        "verdict": verdict,
        "hint": sc["hint"],
    }

# Display Results if Served
if st.session_state.last_result:
    res = st.session_state.last_result
    r = res["rating"]
    t = res["target"]

    if r["score"] >= 85:
        st.balloons()

    st.markdown(
        f"""
        <div class="score-card">
            <h3 style="margin-top:0; color:#d49a6a;">Score: {r['score']}/100 &mdash; {r['grade']}</h3>
            <p style="font-size:14px; color:#cbbeb5;">💡 <em>{res['hint']}</em></p>
            <hr style="border-color:#38302a;">
            <p style="margin-bottom:4px;"><strong>🎯 Optimal Protocol Was:</strong></p>
            <ul style="margin-top:4px;">
                <li><strong>Ratio:</strong> {t['bean_pct']}% Beans &bull; {t['water_pct']}% Water &bull; {t['milk_pct']}% Milk</li>
                <li><strong>Roast:</strong> {t['roast']}</li>
                <li><strong>Process:</strong> {t['method']} ({t['temp']})</li>
            </ul>
        </div>
        <div class="barista-note">{res['verdict']}</div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("➡️ Next Customer Order", type="secondary", use_container_width=True):
        next_round()
        st.rerun()
