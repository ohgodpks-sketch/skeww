import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="ITO/Ag/ITO CD Bias Wet Etch Simulator", layout="wide")

st.title("ITO/Ag/ITO 3중막 Wet Etch CD Bias Simulator")
st.caption("메커니즘 설명용 2D 단면 애니메이션입니다. 실제 공정값은 실측 etch rate/온도/약액 조성/장비 유동으로 보정하세요.")

# ----------------------------
# Sidebar inputs
# ----------------------------
st.sidebar.header("막 두께 / PR 조건")
top_ito_A = st.sidebar.number_input("상부 ITO 두께 (Å)", min_value=1.0, max_value=2000.0, value=115.0, step=5.0)
ag_A = st.sidebar.number_input("Ag 두께 (Å)", min_value=1.0, max_value=5000.0, value=850.0, step=10.0)
bot_ito_A = st.sidebar.number_input("하부 ITO 두께 (Å)", min_value=1.0, max_value=2000.0, value=50.0, step=5.0)
pr_um = st.sidebar.number_input("PR 두께 (µm)", min_value=0.1, max_value=10.0, value=1.2, step=0.1)
taper_angle = st.sidebar.slider("PR Taper Angle (deg)", min_value=45, max_value=90, value=78, step=1)
adhesion = st.sidebar.slider("PR–a-ITO Adhesion 지수 (mJ/m², 상대값)", min_value=10, max_value=120, value=55, step=1)

st.sidebar.header("Etch / Diffusion 조건")
total_time = st.sidebar.slider("Animation 총 시간 (sec)", 10, 300, 120, 5)
steps = st.sidebar.slider("Animation Frame 수", 20, 120, 70, 5)
base_rate_top = st.sidebar.number_input("상부 ITO Vertical etch rate (Å/s)", min_value=0.01, max_value=50.0, value=2.5, step=0.1)
base_rate_ag = st.sidebar.number_input("Ag Vertical etch rate (Å/s)", min_value=0.01, max_value=100.0, value=10.0, step=0.5)
base_rate_bot = st.sidebar.number_input("하부 ITO Vertical etch rate (Å/s)", min_value=0.01, max_value=50.0, value=2.5, step=0.1)
iso_factor = st.sidebar.slider("등방성/측방 식각 계수", 0.10, 1.50, 0.75, 0.05)
flow_sensitivity = st.sidebar.slider("유동 민감도", 0.0, 2.0, 0.8, 0.05)

st.sidebar.header("Glass 상부→하부 5분할 유동 계수")
default_flows = [0.75, 0.90, 1.00, 1.15, 1.35]
flow_factors = []
for i, default in enumerate(default_flows, 1):
    flow_factors.append(st.sidebar.slider(f"Zone {i} Etchant film/flow", 0.30, 2.00, default, 0.05))

# ----------------------------
# Model
# ----------------------------
# Convert thickness A -> um
th_top = top_ito_A * 1e-4
th_ag = ag_A * 1e-4
th_bot = bot_ito_A * 1e-4
th_total = th_top + th_ag + th_bot
pr_h = pr_um

# adhesion: larger adhesion suppresses capillary ingress and mask lift -> less lateral etch
adhesion_ref = 55.0
adhesion_modifier = np.clip((adhesion_ref / adhesion) ** 0.45, 0.55, 1.60)
# taper: lower angle exposes/weakens edge seal -> larger lateral component
taper_modifier = 1.0 + (90 - taper_angle) / 90 * 0.9

# plotting coordinates in um. PR edge is x=0 center reference.
left = -1.15
right = 2.2
open_region = (0.0, right)
under_region = (left, 0.0)

layers = [
    {"name": "Top ITO", "th": th_top, "rate_A_s": base_rate_top},
    {"name": "Ag", "th": th_ag, "rate_A_s": base_rate_ag},
    {"name": "Bottom ITO", "th": th_bot, "rate_A_s": base_rate_bot},
]

def layer_progress(t, flow):
    """Return vertical removed fraction and lateral undercut for each layer at time t."""
    elapsed_A = 0.0
    remaining_time = t
    out = []
    lateral_um = 0.0
    for layer in layers:
        vertical_rate_A_s = layer["rate_A_s"] * (1 + flow_sensitivity * (flow - 1))
        vertical_rate_A_s = max(0.001, vertical_rate_A_s)
        layer_A = layer["th"] / 1e-4
        etch_time_layer = layer_A / vertical_rate_A_s
        consumed = min(remaining_time, etch_time_layer)
        frac = max(0.0, min(1.0, consumed / etch_time_layer))
        # lateral proceeds while layer is being attacked; isotropic factor converts A to um.
        lateral_increment = consumed * vertical_rate_A_s * 1e-4 * iso_factor * adhesion_modifier * taper_modifier
        # Ag often shows more lateral sensitivity in ITO/Ag/ITO stacks; keep adjustable via base rates.
        if layer["name"] == "Ag":
            lateral_increment *= 1.15
        lateral_um += lateral_increment
        out.append({"layer": layer["name"], "frac": frac, "lateral_um_cum": lateral_um, "vertical_rate_A_s": vertical_rate_A_s})
        remaining_time -= consumed
        if remaining_time <= 0:
            # later layers have not started
            for later in layers[len(out):]:
                out.append({"layer": later["name"], "frac": 0.0, "lateral_um_cum": lateral_um, "vertical_rate_A_s": later["rate_A_s"] * (1 + flow_sensitivity * (flow - 1))})
            break
    return out[:3]

def build_shape(layer_idx, y_top, y_bottom, frac, lat):
    # Remaining material polygon: left under PR is protected until lateral front passes x=-lat.
    # Open area x>0 is vertically etched by frac; under PR erosion creates an undercut notch from x=0 to -lat.
    y_etch = y_top + (y_bottom - y_top) * frac
    protected_x = -lat
    if frac <= 0:
        return dict(type="rect", x0=left, x1=right, y0=y_top, y1=y_bottom, line=dict(width=0), fillcolor=["#72a7ff", "#d5d8dc", "#87ceeb"][layer_idx])
    if frac >= 1:
        # only left protected remnant may remain if lateral hasn't eaten all under-PR width
        if protected_x <= left:
            return None
        return dict(type="rect", x0=left, x1=max(left, protected_x), y0=y_top, y1=y_bottom, line=dict(width=0), fillcolor=["#72a7ff", "#d5d8dc", "#87ceeb"][layer_idx])
    # Partially etched: open region material remains below y_etch; protected region remains left of protected_x.
    xs = [left, protected_x, protected_x, right, right, left]
    ys = [y_top, y_top, y_etch, y_etch, y_bottom, y_bottom]
    return dict(type="path", path="M " + " L ".join([f"{x},{y}" for x,y in zip(xs,ys)]) + " Z", line=dict(width=0), fillcolor=["#72a7ff", "#d5d8dc", "#87ceeb"][layer_idx])

def make_figure(zone_idx, flow, t):
    prog = layer_progress(t, flow)
    y0 = 0.0
    y1 = th_top
    y2 = th_top + th_ag
    y3 = th_total
    y_layers = [(y0, y1), (y1, y2), (y2, y3)]

    shapes = []
    # Glass
    shapes.append(dict(type="rect", x0=left, x1=right, y0=y3, y1=y3 + max(th_total * 0.6, 0.06), fillcolor="#f4f7fb", line=dict(width=0)))
    # Layers
    for idx, ((yt, yb), p) in enumerate(zip(y_layers, prog)):
        s = build_shape(idx, yt, yb, p["frac"], p["lateral_um_cum"])
        if s:
            shapes.append(s)
    # PR trapezoid centered edge at x=0; taper makes top narrower
    side_shift = pr_h / np.tan(np.deg2rad(taper_angle))
    pr_path = f"M {left},{-pr_h} L {-side_shift},{-pr_h} L 0,0 L {left},0 Z"
    shapes.append(dict(type="path", path=pr_path, fillcolor="#9b59b6", opacity=0.78, line=dict(color="#5b2c6f", width=1)))
    # Etchant diffusion cloud / film near open side and undercut front
    max_lat = prog[-1]["lateral_um_cum"]
    cloud_x = np.linspace(-max_lat, right, 60)
    cloud_y = np.full_like(cloud_x, -0.003 - 0.004 * flow)
    text = f"Zone {zone_idx} | flow={flow:.2f} | t={t:.1f}s | CD Bias≈{max_lat*1000:.1f} nm"

    fig = go.Figure()
    fig.update_layout(
        shapes=shapes,
        xaxis=dict(range=[left, right], zeroline=True, title="PR edge 기준 거리 (µm)"),
        yaxis=dict(range=[y3 + max(th_total * 0.7, 0.08), -pr_h*1.05], title="Stack depth (µm)", scaleanchor="x", scaleratio=1),
        height=560,
        margin=dict(l=20, r=20, t=55, b=20),
        title=text,
        showlegend=False,
    )
    fig.add_trace(go.Scatter(x=cloud_x, y=cloud_y, mode="lines", line=dict(width=8), opacity=min(0.75, 0.25 + 0.25*flow), name="Etchant"))
    fig.add_vline(x=0, line_dash="dash", annotation_text="PR edge / CD 기준", annotation_position="top")
    # annotations
    names = ["Top ITO", "Ag", "Bottom ITO", "Glass"]
    ys = [(y0+y1)/2, (y1+y2)/2, (y2+y3)/2, y3 + max(th_total * 0.3, 0.03)]
    for name, yy in zip(names, ys):
        fig.add_annotation(x=right-0.08, y=yy, text=name, showarrow=False, xanchor="right", font=dict(size=12))
    return fig

# ----------------------------
# UI
# ----------------------------
col1, col2 = st.columns([1.15, 0.85])
with col1:
    selected_zone = st.selectbox("확인 Zone", [1,2,3,4,5], index=2, help="Glass 상부→하부 5분할 중 단면 애니메이션을 볼 위치")
    t_view = st.slider("현재 시간 Frame", 0.0, float(total_time), float(total_time)*0.45, 1.0)
    st.plotly_chart(make_figure(selected_zone, flow_factors[selected_zone-1], t_view), use_container_width=True)

with col2:
    st.subheader("현재 조건 해석")
    flow = flow_factors[selected_zone-1]
    prog = layer_progress(t_view, flow)
    status_df = pd.DataFrame({
        "Layer": [p["layer"] for p in prog],
        "Etched fraction": [round(p["frac"], 3) for p in prog],
        "Cumulative lateral undercut (nm)": [round(p["lateral_um_cum"]*1000, 1) for p in prog],
        "Effective vertical rate (Å/s)": [round(p["vertical_rate_A_s"], 2) for p in prog],
    })
    st.dataframe(status_df, use_container_width=True, hide_index=True)
    st.markdown("""
    **해석 방향**  
    - Adhesion 지수가 낮을수록 PR edge 하부로 약액 침투가 쉬워져 CD Bias가 커지도록 설정했습니다.  
    - PR taper angle이 낮을수록 edge sealing이 약하고 측방 침투가 커지는 방향으로 반영했습니다.  
    - Zone flow가 클수록 vertical etch와 lateral undercut이 동시에 증가합니다.
    """)

st.divider()
st.subheader("5분할 Zone별 최종 CD Bias")
rows = []
for i, f in enumerate(flow_factors, 1):
    p = layer_progress(total_time, f)
    rows.append({
        "Zone": i,
        "Flow factor": f,
        "Top ITO undercut (nm)": round(p[0]["lateral_um_cum"]*1000, 1),
        "Ag undercut (nm)": round(p[1]["lateral_um_cum"]*1000, 1),
        "Bottom ITO / final CD Bias (nm)": round(p[2]["lateral_um_cum"]*1000, 1),
    })
result_df = pd.DataFrame(rows)
st.dataframe(result_df, use_container_width=True, hide_index=True)

st.subheader("유동해석형 애니메이션 Frames")
anim_zone = st.selectbox("Animation Zone", [1,2,3,4,5], index=2, key="animzone")
frames = []
fig0 = make_figure(anim_zone, flow_factors[anim_zone-1], 0.0)
# plotly frames cannot easily animate layout shapes in streamlit stable display, so provide timeline snapshots
snapshot_count = st.slider("Snapshot 개수", 3, 12, 6, 1)
snapshot_times = np.linspace(0, total_time, snapshot_count)
cols = st.columns(min(snapshot_count, 3))
for idx, tt in enumerate(snapshot_times):
    with cols[idx % len(cols)]:
        st.plotly_chart(make_figure(anim_zone, flow_factors[anim_zone-1], float(tt)), use_container_width=True)

with st.expander("모델 식 / 보정 가이드"):
    st.markdown(r"""
    이 앱은 설명용 compact model입니다.

    - 각 layer의 vertical removal은 `rate × time × flow`로 계산합니다.
    - lateral undercut은 `vertical removal × isotropic factor × adhesion modifier × taper modifier`로 계산합니다.
    - Adhesion modifier는 기본값 55 mJ/m²를 기준으로 상대 보정합니다. 실제 a-ITO/PR 조합의 work of adhesion은 PR 종류, HMDS, bake, 표면 OH/유기오염, 접촉각에 따라 달라지므로 실측 접촉각 또는 peel/undercut 결과로 보정하는 것이 안전합니다.
    - 실제 적용 시에는 blanket etch rate와 patterned coupon CD-SEM 결과를 함께 넣어 layer별 lateral factor를 피팅하세요.
    """)
