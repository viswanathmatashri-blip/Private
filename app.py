import datetime
import time
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

# --- Page Config ---
st.set_page_config(
    page_title="Barista Protocol | Office Coffee Engine",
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
    .recipe-card {
        background-color: #1e1a17;
        border: 1px solid #38302a;
        border-radius: 12px;
        padding: 18px;
        margin-top: 10px;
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


# --- 1. Coffee Chemistry & Logic Engine ---
def calculate_brew(current_time: datetime.time, upcoming: str, previous: str) -> dict:
    hour = current_time.hour

    # Base ratios
    bean_pct = 20
    water_pct = 60
    milk_pct = 20
    roast = "Medium Arabica"
    method = "Pour-Over (3 min)"
    temp = "Hot"
    additives = "None"

    # Rule 1: Time of Day adjustments
    if hour < 10:
        bean_pct += 10
        water_pct -= 5
        milk_pct -= 5
        roast = "Light-Medium Arabica (High Clarity)"
    elif 14 <= hour < 17:
        bean_pct -= 5
        water_pct += 5
        roast = "Medium-Dark Arabica (Smooth)"
    elif hour >= 17:
        bean_pct = 10
        water_pct = 65
        milk_pct = 25
        roast = "Swiss Water Decaf / Half-Caf"

    # Rule 2: Upcoming Schedule adjustments
    if upcoming == "Precision Machining / Hands-On Work":
        # Needs fast prep, zero hand jitters, steady hydration
        method = "Espresso Cortado Splash (45 sec)"
        roast = "100% Medium-Dark Arabica (Low Jitter)"
        bean_pct = min(bean_pct, 18)
        water_pct = 67
        milk_pct = 15
    elif upcoming == "Long Client / Strategy Meeting (1.5+ hrs)":
        # Needs slow-release energy and low acidity
        method = "French Press (4 min)"
        bean_pct = 22
        milk_pct = 28
        water_pct = 50
    elif upcoming == "Deep Coding / Analytical Sprint":
        # Clean focus, fast absorption
        method = "V60 Pour-Over (2.5 min)"
        bean_pct = 25
        milk_pct = 5
        water_pct = 70
    elif upcoming == "Wrapping Up / Commute Home":
        temp = "Iced"
        method = "Flash-Chilled Cold Brew (30 sec)"
        bean_pct = 12
        water_pct = 68
        milk_pct = 20

    # Rule 3: Previous Activity (Mood / Cortisol) adjustments
    if previous == "Irritating / Stressful Meeting":
        # Buffer acidity and soothe cortisol with warm milk & cinnamon
        milk_pct = min(45, milk_pct + 15)
        water_pct = max(35, water_pct - 10)
        bean_pct = max(10, bean_pct - 5)
        additives = "Pinch of Ceylon Cinnamon + 1 tsp Raw Honey"
    elif previous == "Heavy Physical / Floor Work":
        # Rehydrate first
        water_pct = min(75, water_pct + 15)
        milk_pct = max(10, milk_pct - 10)
        bean_pct = max(12, bean_pct - 5)
        temp = "Iced" if hour >= 12 else "Warm"
        additives = "Tiny pinch of sea salt (electrolytes)"
    elif previous == "Staring at Spreadsheets (Brain Fog)":
        bean_pct = min(35, bean_pct + 8)
        water_pct = max(45, water_pct - 8)
        additives = "Hint of dark cocoa powder"

    # Normalize to exact 100%
    total = bean_pct + water_pct + milk_pct
    bean_pct = round((bean_pct / total) * 100)
    milk_pct = round((milk_pct / total) * 100)
    water_pct = 100 - bean_pct - milk_pct

    return {
        "bean_pct": bean_pct,
        "water_pct": water_pct,
        "milk_pct": milk_pct,
        "roast": roast,
        "method": method,
        "temp": temp,
        "additives": additives,
    }


# --- 2. Dynamic HTML/CSS Animated Coffee Mug ---
def render_animated_mug(recipe: dict, is_stressed: bool):
    bean_h = recipe["bean_pct"]
    water_h = recipe["water_pct"]
    milk_h = recipe["milk_pct"]
    is_iced = recipe["temp"] == "Iced"

    # Visual effects based on conditions
    shake_css = "animation: jitter 0.4s ease-in-out 4;" if is_stressed else ""
    steam_display = "none" if is_iced else "flex"
    ice_display = "block" if is_iced else "none"

    html_code = f"""
    <div style="display:flex; justify-content:center; align-items:center; padding: 20px 0; font-family: sans-serif;">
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
        @keyframes fillUp {{
          from {{ height: 0%; }}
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
          height: 35px;
          margin-bottom: 4px;
        }}
        .steam {{
          width: 6px;
          height: 24px;
          background: rgba(255, 255, 255, 0.45);
          border-radius: 10px;
          filter: blur(3px);
          animation: rise 2.2s infinite ease-in-out;
        }}
        .steam:nth-child(2) {{ animation-delay: 0.6s; }}
        .steam:nth-child(3) {{ animation-delay: 1.2s; }}
        .mug {{
          position: relative;
          width: 130px;
          height: 160px;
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
          right: -32px;
          top: 55px;
          width: 26px;
          height: 75px;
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
          transition: height 0.8s ease;
          animation: fillUp 0.9s ease-out;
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
          top: 14px;
          left: 22px;
          width: 26px;
          height: 26px;
          background: rgba(220, 245, 255, 0.55);
          border: 1px solid rgba(255,255,255,0.8);
          border-radius: 5px;
          transform: rotate(15deg);
        }}
        .ice2 {{
          display: {ice_display};
          position: absolute;
          top: 20px;
          right: 25px;
          width: 24px;
          height: 24px;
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
          <div class="layer bean-layer">Beans {bean_h}%</div>
          <div class="layer milk-layer">Milk {milk_h}%</div>
          <div class="layer water-layer">Water {water_h}%</div>
        </div>
      </div>
    </div>
    """
    components.html(html_code, height=240)


# --- 3. Gemini API Teasing Barista Commentary ---
def get_barista_commentary(current_time: str, upcoming: str, previous: str, recipe: dict) -> str:
    api_key = st.secrets.get("GEMINI_API_KEY", None)
    if not api_key:
        return (
            "**The 'No-API-Key' Cortado:** Add your `GEMINI_API_KEY` in Streamlit Secrets "
            "to unlock live, teasing barista commentary for this exact schedule!"
        )

    client = genai.Client(api_key=api_key)
    prompt = f"""
    Current Time: {current_time}
    Previous Activity: {previous}
    Upcoming Schedule: {upcoming}
    Calculated Recipe:
    - Beans: {recipe['bean_pct']}% ({recipe['roast']})
    - Water: {recipe['water_pct']}%
    - Milk: {recipe['milk_pct']}%
    - Method: {recipe['method']} ({recipe['temp']})
    - Additives: {recipe['additives']}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are a witty, playfully teasing office barista. Do NOT use any personal names. "
                    "Given the user's current time, previous activity, upcoming schedule, and exact coffee recipe, "
                    "invent a funny custom drink name in bold, playfully roast their workday situation in 3-4 short sentences, "
                    "and explain why this exact bean/water/milk ratio will get them through their next task."
                ),
                temperature=0.85,
            ),
        )
        return response.text
    except Exception as e:
        return f"Espresso machine hiccuped (`{e}`), but your ratios above are dialed in and ready!"


# --- 4. Main UI Layout ---
st.title("☕ Barista Protocol")
st.caption("Dial in your workday context to brew the optimal bean, water, and milk ratio.")

col1, col2 = st.columns(2)
with col1:
    selected_time = st.time_input("1. Current Time", value=datetime.time(10, 5))
with col2:
    previous_activity = st.selectbox(
        "2. Just Finished...",
        [
            "Irritating / Stressful Meeting",
            "Staring at Spreadsheets (Brain Fog)",
            "Heavy Physical / Floor Work",
            "Just Arrived / Fresh Start",
        ],
    )

upcoming_schedule = st.selectbox(
    "3. Up Next on Schedule...",
    [
        "Precision Machining / Hands-On Work",
        "Long Client / Strategy Meeting (1.5+ hrs)",
        "Deep Coding / Analytical Sprint",
        "Wrapping Up / Commute Home",
    ],
)

if st.button("Brew Optimal Coffee", type="primary", use_container_width=True):
    with st.status("Calibrating brew parameters...", expanded=False) as status:
        recipe = calculate_brew(selected_time, upcoming_schedule, previous_activity)
        st.write(f"Selected **{recipe['roast']}**...")
        time.sleep(0.5)
        st.write(f"Balancing **{recipe['bean_pct']}% Beans / {recipe['water_pct']}% Water / {recipe['milk_pct']}% Milk**...")
        time.sleep(0.5)
        commentary = get_barista_commentary(
            selected_time.strftime("%I:%M %p"),
            upcoming_schedule,
            previous_activity,
            recipe,
        )
        status.update(label="Order Up! ☕", state="complete")

    # Render Animated Mug
    render_animated_mug(
        recipe, is_stressed=(previous_activity == "Irritating / Stressful Meeting")
    )

    # Render Specs Card
    st.markdown(
        f"""
        <div class="recipe-card">
            <h4 style="margin-top:0;">🧪 Exact Brew Formula</h4>
            <ul>
                <li><strong>Process:</strong> {recipe['method']} ({recipe['temp']})</li>
                <li><strong>Bean Profile:</strong> {recipe['roast']}</li>
                <li><strong>Ratio Split:</strong> {recipe['bean_pct']}% Beans &bull; {recipe['water_pct']}% Water &bull; {recipe['milk_pct']}% Milk</li>
                <li><strong>Finishing Touch:</strong> {recipe['additives']}</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Render Gemini Commentary
    st.markdown(
        f'<div class="barista-note">{commentary}</div>',
        unsafe_allow_html=True,
    )
