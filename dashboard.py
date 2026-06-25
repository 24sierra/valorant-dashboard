import json
import os
import subprocess
import sys

for pkg in ["plotly", "pandas"]:
    try:
        __import__(pkg)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio

os.makedirs("output", exist_ok=True)

# ── Load data ──────────────────────────────────────────────────────────

with open("data/agents.json")  as f: agents_raw  = json.load(f)
with open("data/weapons.json") as f: weapons_raw = json.load(f)
with open("data/patch_notes.json") as f: patches = json.load(f)

# ── Build patch status per agent ──────────────────────────────────────

agent_status = {}   # name -> {"type": buff/nerf/fix/neutral, "changes": [...], "patch": "x.xx"}
for patch in patches:
    for c in patch["changes"]:
        name = c.get("agent")
        if not name:
            continue
        prev = agent_status.get(name, {"type": "neutral", "changes": [], "patch": None})
        prev["changes"].append(f"[{patch['patch']}] {c['ability'] or ''}: {c['change']}")
        # Priority: nerf > buff > fix > neutral
        priority = {"nerf": 3, "buff": 2, "fix": 1, "neutral": 0}
        if priority.get(c["type"], 0) > priority.get(prev["type"], 0):
            prev["type"] = c["type"]
            prev["patch"] = patch["patch"]
        agent_status[name] = prev

STATUS_COLOR = {"buff": "#22c55e", "nerf": "#ef4444", "fix": "#f59e0b", "neutral": "#64748b"}
STATUS_LABEL = {"buff": "BUFFED", "nerf": "NERFED", "fix": "BUG FIX", "neutral": "UNCHANGED"}
ROLE_COLOR   = {"Duelist": "#ef4444", "Initiator": "#f59e0b",
                "Controller": "#3b82f6", "Sentinel": "#a855f7", "Unknown": "#64748b"}

# ── Agents dataframe ───────────────────────────────────────────────────

agents_df = pd.DataFrame([
    {
        "name":   a["name"],
        "role":   a["role"],
        "status": agent_status.get(a["name"], {}).get("type", "neutral"),
        "patch":  agent_status.get(a["name"], {}).get("patch", "-"),
        "icon":   a["icon"],
        "changes": "<br>".join(agent_status.get(a["name"], {}).get("changes", ["No recent changes"])),
    }
    for a in agents_raw
]).sort_values(["role", "name"])

# ── Weapons dataframe ──────────────────────────────────────────────────

weapons_rows = []
for w in weapons_raw:
    body_dmg = w["damage"][0]["body"] if w["damage"] else 0
    head_dmg = w["damage"][0]["head"] if w["damage"] else 0
    weapons_rows.append({
        "name":      w["name"],
        "cost":      w["cost"],
        "fire_rate": w["fire_rate"],
        "magazine":  w["magazine"],
        "body_dmg":  body_dmg,
        "head_dmg":  head_dmg,
        "wall_pen":  w["wall_pen"],
        "run_speed": round(w["run_speed"], 2),
        "status":    next((
            c["type"] for p in patches for c in p["changes"]
            if c.get("weapon") and w["name"].lower() in c["weapon"].lower()
        ), "unchanged"),
    })
weapons_df = pd.DataFrame(weapons_rows).sort_values("cost")

THEME = dict(
    bg="#0f172a", surface="#1e293b", surface2="#334155",
    text="#f1f5f9", muted="#94a3b8", red="#ef4444",
    green="#22c55e", blue="#3b82f6", yellow="#f59e0b",
)

# ──────────────────────────────────────────────────────────────────────
# FIGURE 1: Agent Role Overview
# ──────────────────────────────────────────────────────────────────────

role_counts = agents_df["role"].value_counts().reset_index()
role_counts.columns = ["role", "count"]

fig1 = go.Figure()
fig1.add_trace(go.Bar(
    x=role_counts["role"],
    y=role_counts["count"],
    marker_color=[ROLE_COLOR.get(r, "#64748b") for r in role_counts["role"]],
    text=role_counts["count"],
    textposition="outside",
    textfont=dict(color=THEME["text"], size=14),
    hovertemplate="<b>%{x}</b><br>%{y} agents<extra></extra>",
))
fig1.update_layout(
    title=dict(text="Agents by Role", font=dict(size=18, color=THEME["text"])),
    paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["surface"],
    font=dict(color=THEME["text"]),
    xaxis=dict(gridcolor=THEME["surface2"]),
    yaxis=dict(gridcolor=THEME["surface2"]),
    margin=dict(t=50, b=30),
    height=350,
)

# ──────────────────────────────────────────────────────────────────────
# FIGURE 2: Recent patch status per agent (all agents)
# ──────────────────────────────────────────────────────────────────────

fig2_rows = []
for _, row in agents_df.iterrows():
    fig2_rows.append({
        "Agent":    row["name"],
        "Role":     row["role"],
        "Status":   STATUS_LABEL.get(row["status"], "UNCHANGED"),
        "Patch":    row["patch"],
        "Changes":  row["changes"],
        "_color":   STATUS_COLOR.get(row["status"], "#64748b"),
        "_role_c":  ROLE_COLOR.get(row["role"], "#64748b"),
    })

fig2 = go.Figure(data=[go.Table(
    columnwidth=[120, 100, 90, 70, 350],
    header=dict(
        values=["<b>Agent</b>", "<b>Role</b>", "<b>Status</b>", "<b>Patch</b>", "<b>Recent Changes</b>"],
        fill_color=THEME["surface2"],
        font=dict(color=THEME["text"], size=12),
        line_color=THEME["bg"],
        align="left",
        height=32,
    ),
    cells=dict(
        values=[
            [r["Agent"]   for r in fig2_rows],
            [r["Role"]    for r in fig2_rows],
            [r["Status"]  for r in fig2_rows],
            [r["Patch"]   for r in fig2_rows],
            [r["Changes"] for r in fig2_rows],
        ],
        fill_color=[
            [THEME["surface"]] * len(fig2_rows),
            [THEME["surface"]] * len(fig2_rows),
            [THEME["surface"]] * len(fig2_rows),
            [THEME["surface"]] * len(fig2_rows),
            [THEME["surface"]] * len(fig2_rows),
        ],
        font=dict(color=[
            [THEME["text"]]  * len(fig2_rows),
            [[r["_role_c"]   for r in fig2_rows]],
            [[r["_color"]    for r in fig2_rows]],
            [THEME["muted"]] * len(fig2_rows),
            [THEME["muted"]] * len(fig2_rows),
        ], size=11),
        line_color=THEME["bg"],
        align="left",
        height=28,
    ),
)])
fig2.update_layout(
    title=dict(text="Agent Balance Status — Patches 12.09 to 13.00", font=dict(size=18, color=THEME["text"])),
    paper_bgcolor=THEME["bg"],
    font=dict(color=THEME["text"]),
    margin=dict(t=50, b=10),
    height=900,
)

# ──────────────────────────────────────────────────────────────────────
# FIGURE 3: Weapon cost vs body damage scatter
# ──────────────────────────────────────────────────────────────────────

nerf_weapons = {c["weapon"].lower() for p in patches for c in p["changes"] if c.get("weapon")}

w_colors = []
for _, row in weapons_df.iterrows():
    if any(row["name"].lower() in nw for nw in nerf_weapons):
        w_colors.append(THEME["red"])
    else:
        w_colors.append(THEME["blue"])

fig3 = go.Figure()
fig3.add_trace(go.Scatter(
    x=weapons_df["cost"],
    y=weapons_df["body_dmg"],
    mode="markers+text",
    text=weapons_df["name"],
    textposition="top center",
    textfont=dict(size=9, color=THEME["muted"]),
    marker=dict(
        size=weapons_df["magazine"] / 2.5 + 8,
        color=w_colors,
        opacity=0.85,
        line=dict(color=THEME["bg"], width=1),
    ),
    hovertemplate=(
        "<b>%{text}</b><br>"
        "Cost: %{x} credits<br>"
        "Body dmg: %{y}<br>"
        "Magazine: %{marker.size:.0f}<extra></extra>"
    ),
))
fig3.add_annotation(
    x=0.02, y=0.97, xref="paper", yref="paper",
    text="<span style='color:#ef4444'>● Recently nerfed</span>   "
         "<span style='color:#3b82f6'>● Unchanged</span>   "
         "<i>Bubble size = magazine capacity</i>",
    showarrow=False, font=dict(size=11, color=THEME["muted"]),
    align="left",
)
fig3.update_layout(
    title=dict(text="Weapon Stats: Cost vs Body Damage (bubble = magazine size)", font=dict(size=18, color=THEME["text"])),
    paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["surface"],
    font=dict(color=THEME["text"]),
    xaxis=dict(title="Cost (credits)", gridcolor=THEME["surface2"]),
    yaxis=dict(title="Body Damage (0-30m)", gridcolor=THEME["surface2"]),
    margin=dict(t=60, b=40),
    height=500,
)

# ──────────────────────────────────────────────────────────────────────
# FIGURE 4: Patch timeline
# ──────────────────────────────────────────────────────────────────────

fig4 = go.Figure()
y_pos = 0
for patch in reversed(patches):
    buff_c  = sum(1 for c in patch["changes"] if c["type"] == "buff")
    nerf_c  = sum(1 for c in patch["changes"] if c["type"] == "nerf")
    fix_c   = sum(1 for c in patch["changes"] if c["type"] == "fix")
    label   = f"<b>Patch {patch['patch']}</b> — {patch['date']}<br>{patch['title']}"
    details = f"Buffs: {buff_c}  |  Nerfs: {nerf_c}  |  Fixes: {fix_c}"

    fig4.add_trace(go.Bar(
        x=[buff_c], y=[y_pos], orientation="h",
        marker_color=THEME["green"], name="Buffs",
        width=0.4, showlegend=(y_pos == 0),
        hovertemplate=f"<b>Patch {patch['patch']}</b><br>Buffs: {buff_c}<extra></extra>",
    ))
    fig4.add_trace(go.Bar(
        x=[-nerf_c], y=[y_pos], orientation="h",
        marker_color=THEME["red"], name="Nerfs",
        width=0.4, showlegend=(y_pos == 0),
        hovertemplate=f"<b>Patch {patch['patch']}</b><br>Nerfs: {nerf_c}<extra></extra>",
    ))
    fig4.add_annotation(
        x=0, y=y_pos + 0.28,
        text=f"<b>Patch {patch['patch']}</b> | {patch['date']} | {patch['title']}",
        showarrow=False, font=dict(size=11, color=THEME["text"]), xanchor="center",
    )
    y_pos += 1

fig4.add_vline(x=0, line_color=THEME["muted"], line_width=1)
fig4.update_layout(
    title=dict(text="Patch Balance Direction (buffs vs nerfs per patch)", font=dict(size=18, color=THEME["text"])),
    paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["surface"],
    font=dict(color=THEME["text"]),
    barmode="overlay",
    xaxis=dict(title="Change count  (right = buffs, left = nerfs)", gridcolor=THEME["surface2"], zeroline=False),
    yaxis=dict(showticklabels=False, gridcolor=THEME["surface2"]),
    legend=dict(bgcolor=THEME["surface"], bordercolor=THEME["surface2"]),
    margin=dict(t=60, b=40),
    height=350,
)

# ──────────────────────────────────────────────────────────────────────
# Assemble HTML
# ──────────────────────────────────────────────────────────────────────

fig1_html = pio.to_html(fig1, full_html=False, include_plotlyjs=False)
fig2_html = pio.to_html(fig2, full_html=False, include_plotlyjs=False)
fig3_html = pio.to_html(fig3, full_html=False, include_plotlyjs=False)
fig4_html = pio.to_html(fig4, full_html=False, include_plotlyjs=False)

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>VALORANT Dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: {THEME["bg"]}; color: {THEME["text"]}; font-family: "Segoe UI", Arial, sans-serif; }}
    .header {{
      background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
      border-bottom: 2px solid {THEME["red"]};
      padding: 32px 40px 24px;
    }}
    .header h1 {{
      font-size: 2.4rem; font-weight: 900; letter-spacing: 0.12em;
      color: {THEME["text"]}; text-transform: uppercase;
    }}
    .header h1 span {{ color: {THEME["red"]}; }}
    .header p {{ color: {THEME["muted"]}; margin-top: 6px; font-size: 0.9rem; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 16px 24px; }}
    .card {{ background: {THEME["surface"]}; border-radius: 8px; padding: 8px;
             border: 1px solid {THEME["surface2"]}; }}
    .full {{ padding: 16px 24px; }}
    .full .card {{ width: 100%; }}
    .legend {{
      display: flex; gap: 24px; padding: 0 24px 8px;
      font-size: 0.82rem; color: {THEME["muted"]};
    }}
    .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin-right: 5px; }}
    footer {{ text-align: center; padding: 24px; color: {THEME["muted"]}; font-size: 0.8rem; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>VALOR<span>ANT</span> DASHBOARD</h1>
    <p>Agent meta &amp; weapon stats | Patches 12.09 &rarr; 13.00 | Data: valorant-api.com + Riot patch notes</p>
  </div>

  <div class="legend">
    <span><span class="dot" style="background:{THEME['red']}"></span>Duelist</span>
    <span><span class="dot" style="background:{THEME['yellow']}"></span>Initiator</span>
    <span><span class="dot" style="background:{THEME['blue']}"></span>Controller</span>
    <span><span class="dot" style="background:#a855f7"></span>Sentinel</span>
    <span style="margin-left:16px"><span class="dot" style="background:{THEME['green']}"></span>Buffed</span>
    <span><span class="dot" style="background:{THEME['red']}"></span>Nerfed</span>
    <span><span class="dot" style="background:{THEME['yellow']}"></span>Bug Fix</span>
  </div>

  <div class="grid-2">
    <div class="card">{fig1_html}</div>
    <div class="card">{fig4_html}</div>
  </div>
  <div class="full"><div class="card">{fig2_html}</div></div>
  <div class="full"><div class="card">{fig3_html}</div></div>

  <footer>Built with Python + Plotly &nbsp;|&nbsp; Data: valorant-api.com &nbsp;|&nbsp; Patch notes: playvalorant.com</footer>
</body>
</html>"""

out = "output/valorant_dashboard.html"
with open(out, "w") as f:
    f.write(html)

print(f"Dashboard saved to {out}")
print(f"  Agents: {len(agents_df)}")
print(f"  Weapons: {len(weapons_df)}")
print(f"  Patches: {len(patches)}")
