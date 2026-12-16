html_code = f"""
<div style="
    background: #241a15;
    border: 1px solid #4a382c;
    border-radius: 16px;
    padding: 14px 16px;
    font-family: 'Source Sans Pro', sans-serif;
    color: #f6eee6;
    box-sizing: border-box;
">
  <div style="margin-bottom:6px;">
    <span style="font-size:12px; color:#d08a5a; font-weight:bold; letter-spacing:0.6px;">
      💡 TODAY'S COFFEE NOTE
    </span>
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
      textEl.style.opacity = 1;
      restartBar();
    }}, 350);
  }}, 7000);
</script>
"""
