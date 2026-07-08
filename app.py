import json
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="ITO/Ag/ITO CD Bias Wet Etch Animation",
    layout="wide"
)

# =========================================================
# Sidebar inputs
# =========================================================
st.sidebar.header("막 두께 / PR 조건")

top_ito_A = st.sidebar.number_input(
    "상부 ITO 두께 (Å)", min_value=1.0, max_value=2000.0, value=115.0, step=5.0
)
ag_A = st.sidebar.number_input(
    "Ag 두께 (Å)", min_value=1.0, max_value=5000.0, value=850.0, step=10.0
)
bot_ito_A = st.sidebar.number_input(
    "하부 ITO 두께 (Å)", min_value=1.0, max_value=2000.0, value=50.0, step=5.0
)
pr_um = st.sidebar.number_input(
    "PR 두께 (µm)", min_value=0.1, max_value=10.0, value=1.2, step=0.1
)
taper_angle = st.sidebar.slider(
    "PR Taper Angle (deg)", min_value=45, max_value=90, value=78, step=1
)
adhesion = st.sidebar.slider(
    "PR–a-ITO Adhesion 지수 (mJ/m², 상대값)",
    min_value=10,
    max_value=120,
    value=55,
    step=1
)

st.sidebar.header("Etch / Diffusion 조건")

total_time = st.sidebar.slider(
    "공정 시간 (sec)", min_value=10, max_value=300, value=120, step=5
)
base_rate_top = st.sidebar.number_input(
    "상부 ITO Vertical etch rate (Å/s)",
    min_value=0.01,
    max_value=50.0,
    value=2.5,
    step=0.1
)
base_rate_ag = st.sidebar.number_input(
    "Ag Vertical etch rate (Å/s)",
    min_value=0.01,
    max_value=100.0,
    value=10.0,
    step=0.5
)
base_rate_bot = st.sidebar.number_input(
    "하부 ITO Vertical etch rate (Å/s)",
    min_value=0.01,
    max_value=50.0,
    value=2.5,
    step=0.1
)
iso_factor = st.sidebar.slider(
    "등방성 / 측방 식각 계수", min_value=0.10, max_value=1.50, value=0.75, step=0.05
)
flow_sensitivity = st.sidebar.slider(
    "유동 민감도", min_value=0.0, max_value=2.0, value=0.8, step=0.05
)
diffusion_strength = st.sidebar.slider(
    "Etchant 확산 강도", min_value=0.2, max_value=2.5, value=1.0, step=0.05
)
velocity_strength = st.sidebar.slider(
    "유속 / 순환 강도", min_value=0.2, max_value=2.5, value=1.0, step=0.05
)

st.sidebar.header("Glass 상부 → 하부 5분할 유동 계수")

default_flows = [0.75, 0.90, 1.00, 1.15, 1.35]
flow_factors = []

for i, default in enumerate(default_flows, 1):
    flow_factors.append(
        st.sidebar.slider(
            f"Zone {i} flow factor",
            min_value=0.30,
            max_value=2.00,
            value=default,
            step=0.05
        )
    )

selected_zone = st.sidebar.selectbox(
    "확대 표시 Zone",
    [1, 2, 3, 4, 5],
    index=2
)

params = {
    "top": top_ito_A,
    "ag": ag_A,
    "bot": bot_ito_A,
    "pr": pr_um,
    "taper": taper_angle,
    "adhesion": adhesion,
    "totalTime": total_time,
    "rateTop": base_rate_top,
    "rateAg": base_rate_ag,
    "rateBot": base_rate_bot,
    "iso": iso_factor,
    "flowSensitivity": flow_sensitivity,
    "diffusion": diffusion_strength,
    "velocity": velocity_strength,
    "flow": flow_factors[selected_zone - 1],
    "zone": selected_zone,
    "allFlows": flow_factors,
}

# =========================================================
# Main page
# =========================================================
mode = st.query_params.get("mode", "main")

st.title("ITO/Ag/ITO Wet Etch CD Bias Animation Simulator")

if mode != "sim":
    st.markdown(
        """
        이 프로그램은 ITO/Ag/ITO 3중막 wet etch 시 PR edge 주변에서 발생하는  
        **etchant 확산, 유속장, 박막 등방성 식각, lateral undercut, CD Bias 형성 과정**을
        애니메이션으로 보여주는 설명용 시뮬레이터입니다.

        아래 버튼을 누르면 유동해석 프로그램처럼 **Simulation 전용 화면**이 열립니다.
        """
    )

    st.markdown(
        """
        <a href="?mode=sim" target="_blank"
        style="
        display:inline-block;
        background:#ff4b4b;
        color:white;
        padding:16px 24px;
        border-radius:12px;
        text-decoration:none;
        font-weight:900;
        font-size:20px;
        margin:10px 0 20px 0;">
        🚀 새 창에서 Simulation 실행
        </a>
        """,
        unsafe_allow_html=True
    )

    st.info(
        "Galaxy Tab에서 새 창이 차단되면 버튼을 길게 눌러 '새 탭에서 열기'를 선택하세요. "
        "또는 현재 주소 뒤에 ?mode=sim 을 붙여도 됩니다."
    )

else:
    st.success("Simulation 전용 화면입니다. 아래 Canvas 안의 ▶ 전체 공정 실행 버튼을 누르세요.")

# =========================================================
# HTML Canvas Animation
# =========================================================
html_template = r"""
<div style="font-family:Arial, sans-serif; width:100%;">
  <div style="
      display:flex;
      gap:10px;
      align-items:center;
      margin:8px 0 12px 0;
      flex-wrap:wrap;">
    <button id="runBtn"
      style="
      font-size:19px;
      font-weight:900;
      padding:13px 20px;
      border:0;
      border-radius:10px;
      background:#ff4b4b;
      color:white;">
      ▶ 전체 공정 실행
    </button>

    <button id="pauseBtn"
      style="
      font-size:17px;
      font-weight:800;
      padding:12px 18px;
      border:0;
      border-radius:10px;
      background:#333;
      color:white;">
      ⏸ 일시정지
    </button>

    <button id="resetBtn"
      style="
      font-size:17px;
      font-weight:800;
      padding:12px 18px;
      border:0;
      border-radius:10px;
      background:#777;
      color:white;">
      ↺ 초기화
    </button>

    <span id="timeLabel"
      style="
      font-size:18px;
      font-weight:800;
      margin-left:8px;">
      t = 0.0 s
    </span>
  </div>

  <canvas id="simCanvas"
    width="1200"
    height="1080"
    style="
    width:100%;
    max-width:1300px;
    border:1px solid #ddd;
    border-radius:14px;
    background:white;">
  </canvas>
</div>

<script>
const P = __PARAMS__;

const canvas = document.getElementById("simCanvas");
const ctx = canvas.getContext("2d");

let running = false;
let t = 0;
let last = null;

const CW = canvas.width;
const CH = canvas.height;

function clamp(v, a, b) {
  return Math.max(a, Math.min(b, v));
}

function lerp(a, b, u) {
  return a + (b - a) * u;
}

function colorMap(v, mode) {
  v = clamp(v, 0, 1);

  if (mode === "conc") {
    let r, g, b;
    if (v < 0.33) {
      let u = v / 0.33;
      r = 0;
      g = lerp(35, 220, u);
      b = lerp(170, 255, u);
    } else if (v < 0.66) {
      let u = (v - 0.33) / 0.33;
      r = lerp(0, 255, u);
      g = lerp(220, 240, u);
      b = lerp(255, 40, u);
    } else {
      let u = (v - 0.66) / 0.34;
      r = 255;
      g = lerp(240, 0, u);
      b = lerp(40, 0, u);
    }
    return `rgb(${r|0},${g|0},${b|0})`;
  }

  let r = v < 0.5 ? 0 : (v - 0.5) * 2 * 255;
  let g = v < 0.5 ? v * 2 * 220 : 220 - (v - 0.5) * 2 * 80;
  let b = v < 0.5 ? 180 + v * 2 * 60 : 240 - (v - 0.5) * 2 * 240;
  return `rgb(${r|0},${g|0},${b|0})`;
}

function drawTitle(txt, x, y) {
  ctx.fillStyle = "#111";
  ctx.font = "bold 26px Arial";
  ctx.fillText(txt, x, y);
}

function drawSmallText(txt, x, y) {
  ctx.fillStyle = "#555";
  ctx.font = "16px Arial";
  ctx.fillText(txt, x, y);
}

function drawLegend(x, y, h, mode, minTxt, maxTxt) {
  for (let i = 0; i < h; i++) {
    ctx.fillStyle = colorMap(1 - i / h, mode);
    ctx.fillRect(x, y + i, 22, 1);
  }
  ctx.fillStyle = "#111";
  ctx.font = "16px Arial";
  ctx.fillText(maxTxt, x + 30, y + 12);
  ctx.fillText(minTxt, x + 30, y + h);
}

function roundedRect(x, y, w, h, r, fill) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
}

function etchProgress(time) {
  const flow = P.flow;
  const eff = 1 + P.flowSensitivity * (flow - 1);

  const rates = [
    Math.max(0.001, P.rateTop * eff),
    Math.max(0.001, P.rateAg * eff),
    Math.max(0.001, P.rateBot * eff)
  ];

  const th = [P.top, P.ag, P.bot];

  let rem = time;
  let frac = [0, 0, 0];
  let lateral = 0;

  const adh = Math.pow(55 / Math.max(P.adhesion, 1), 0.45);
  const taper = 1 + (90 - P.taper) / 90 * 0.9;

  for (let i = 0; i < 3; i++) {
    let need = th[i] / rates[i];
    let use = Math.max(0, Math.min(rem, need));
    frac[i] = use / need;

    let inc = use * rates[i] * 0.0001 * P.iso * adh * taper;

    if (i === 1) {
      inc *= 1.25;
    }

    lateral += inc;
    rem -= use;

    if (rem <= 0) {
      break;
    }
  }

  return { frac, lateral };
}

function drawField(panelX, panelY, panelW, panelH, mode, time) {
  const nx = 100;
  const ny = 46;

  const img = ctx.createImageData(nx, ny);
  const tau = time / P.totalTime;

  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      let x = i / (nx - 1);
      let y = j / (ny - 1);

      let inlet = Math.exp(-Math.pow((y - 0.04) / 0.20, 2));

      let edgeL = Math.exp(
        -Math.pow(x - 0.25, 2) / (0.08 + 0.08 * tau)
        -Math.pow(y - 0.25 - 0.25 * tau, 2) / (0.06 + 0.20 * tau)
      );

      let edgeR = Math.exp(
        -Math.pow(x - 0.75, 2) / (0.08 + 0.08 * tau)
        -Math.pow(y - 0.25 - 0.25 * tau, 2) / (0.06 + 0.20 * tau)
      );

      let vortex = Math.exp(
        -Math.pow(x - 0.50, 2) / 0.22
        -Math.pow(y - 0.62, 2) / 0.15
      );

      let v;

      if (mode === "conc") {
        v =
          0.25
          + 0.65 * inlet
          + 0.45 * (edgeL + edgeR) * P.diffusion
          - 0.32 * vortex * (1 - tau * 0.35);
      } else {
        let jet =
          Math.exp(-Math.pow(y - 0.05, 2) / 0.014)
          * (0.5 + Math.abs(x - 0.5));

        v =
          0.08
          + 0.72 * jet * P.velocity
          + 0.35 * (edgeL + edgeR)
          + 0.12 * Math.sin(14 * x + time * 0.08) * Math.sin(8 * y);
      }

      v = clamp(v, 0, 1);

      let c = colorMap(v, mode);
      let m = c.match(/\d+/g).map(Number);
      let idx = (j * nx + i) * 4;

      img.data[idx] = m[0];
      img.data[idx + 1] = m[1];
      img.data[idx + 2] = m[2];
      img.data[idx + 3] = 255;
    }
  }

  const off = document.createElement("canvas");
  off.width = nx;
  off.height = ny;
  off.getContext("2d").putImageData(img, 0, 0);
  ctx.drawImage(off, panelX, panelY, panelW, panelH);

  // White PR / pattern geometry, COMSOL-style
  ctx.fillStyle = "white";
  ctx.fillRect(panelX + panelW * 0.38, panelY + panelH * 0.05, panelW * 0.24, panelH * 0.90);
  ctx.fillRect(panelX + panelW * 0.08, panelY + panelH * 0.12, panelW * 0.20, panelH * 0.18);
  ctx.fillRect(panelX + panelW * 0.72, panelY + panelH * 0.12, panelW * 0.20, panelH * 0.18);

  ctx.strokeStyle = "#ddd";
  ctx.lineWidth = 2;
  ctx.strokeRect(panelX, panelY, panelW, panelH);

  // Contour or streamline-like curves
  ctx.strokeStyle = mode === "conc" ? "rgba(255,255,255,0.72)" : "rgba(160,255,255,0.78)";
  ctx.lineWidth = 2;

  for (let k = 0; k < 8; k++) {
    for (const cx of [0.25, 0.75]) {
      ctx.beginPath();

      for (let a = 0; a < Math.PI * 2; a += 0.05) {
        let rx = panelW * (0.12 + 0.02 * k);
        let ry = panelH * (0.10 + 0.025 * k);

        let x = panelX + panelW * cx + rx * Math.cos(a);
        let y = panelY + panelH * 0.60 + ry * Math.sin(a);

        if (a === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      }

      ctx.stroke();
    }
  }

  if (mode === "vel") {
    ctx.fillStyle = "rgba(100,255,255,0.95)";

    for (let k = 0; k < 40; k++) {
      let x = panelX + panelW * (0.06 + (k % 20) * 0.045);
      let y = panelY + panelH * (0.17 + Math.floor(k / 20) * 0.16 + 0.02 * Math.sin(time * 0.1 + k));

      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + 13, y - 4);
      ctx.lineTo(x + 9, y + 6);
      ctx.closePath();
      ctx.fill();
    }
  }
}

function drawEtch(panelX, panelY, panelW, panelH, time) {
  const p = etchProgress(time);
  const frac = p.frac;
  const lateral = p.lateral;

  const edgeX = panelX + panelW * 0.50;
  const baseY = panelY + panelH * 0.42;

  const thA = [P.top, P.ag, P.bot];
  const totalA = P.top + P.ag + P.bot;

  // 실제 막은 얇기 때문에 시각화를 위해 두께를 과장 표시
  const layerH = thA.map(v => Math.max(20, panelH * 0.42 * v / totalA));

  const colors = ["#5FA8FF", "#D8DDE6", "#7BD4F6"];
  const names = ["Top ITO", "Ag", "Bottom ITO"];

  // Glass
  ctx.fillStyle = "#f5f7fb";
  ctx.fillRect(
    panelX + 60,
    baseY + layerH[0] + layerH[1] + layerH[2],
    panelW - 120,
    55
  );

  ctx.fillStyle = "#444";
  ctx.font = "16px Arial";
  ctx.fillText(
    "Glass",
    panelX + 75,
    baseY + layerH[0] + layerH[1] + layerH[2] + 32
  );

  let currY = baseY;

  for (let i = 0; i < 3; i++) {
    let h = layerH[i];
    let removedDepth = h * frac[i];
    let latPx = lateral * 420 * (0.55 + 0.25 * i);

    ctx.fillStyle = colors[i];

    if (frac[i] < 1) {
      // Open area right side remaining film
      ctx.fillRect(
        edgeX,
        currY + removedDepth,
        panelW * 0.34,
        h - removedDepth
      );

      // Protected film under PR, gradually eaten laterally
      ctx.fillRect(
        panelX + 80,
        currY,
        Math.max(0, edgeX - panelX - 80 - latPx),
        h
      );

      // Isotropic curved etch front
      ctx.beginPath();
      ctx.moveTo(edgeX - latPx, currY);
      ctx.quadraticCurveTo(
        edgeX - latPx * 0.65,
        currY + h * 0.55,
        edgeX,
        currY + removedDepth
      );
      ctx.lineTo(edgeX, currY + h);
      ctx.lineTo(edgeX - latPx, currY + h);
      ctx.closePath();
      ctx.fill();
    } else {
      // Layer vertically cleared in open area; only under-PR remnant remains
      ctx.fillRect(
        panelX + 80,
        currY,
        Math.max(0, edgeX - panelX - 80 - latPx),
        h
      );
    }

    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(panelX + 80, currY, panelW - 160, h);

    ctx.fillStyle = "rgba(40,40,40,0.85)";
    ctx.font = "15px Arial";
    ctx.fillText(names[i], panelX + panelW - 170, currY + h * 0.62);

    currY += h;
  }

  // PR shape
  let prH = panelH * 0.24;
  let side = prH / Math.tan(P.taper * Math.PI / 180) * 0.25;

  ctx.fillStyle = "rgba(155,89,182,0.88)";
  ctx.beginPath();
  ctx.moveTo(panelX + 80, baseY - prH);
  ctx.lineTo(edgeX - side, baseY - prH);
  ctx.lineTo(edgeX, baseY);
  ctx.lineTo(panelX + 80, baseY);
  ctx.closePath();
  ctx.fill();

  ctx.strokeStyle = "#5b2c6f";
  ctx.lineWidth = 2;
  ctx.stroke();

  // Etchant penetrating front
  let grad = ctx.createLinearGradient(
    edgeX - lateral * 420,
    baseY - 8,
    edgeX + panelW * 0.34,
    baseY + 80
  );

  grad.addColorStop(0, "rgba(0,180,255,0.12)");
  grad.addColorStop(0.5, "rgba(0,200,255,0.36)");
  grad.addColorStop(1, "rgba(255,80,0,0.22)");

  ctx.fillStyle = grad;
  ctx.fillRect(
    edgeX - lateral * 420,
    baseY - 12,
    panelW * 0.42 + lateral * 420,
    layerH[0] + layerH[1] + layerH[2] + 18
  );

  // PR edge reference line
  ctx.strokeStyle = "black";
  ctx.setLineDash([10, 9]);
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(edgeX, panelY + 20);
  ctx.lineTo(edgeX, panelY + panelH - 20);
  ctx.stroke();
  ctx.setLineDash([]);

  ctx.fillStyle = "#111";
  ctx.font = "bold 16px Arial";
  ctx.fillText("PR edge / CD 기준", edgeX + 10, panelY + 34);

  ctx.font = "bold 18px Arial";
  ctx.fillText(
    `CD Bias ≈ ${(lateral * 1000).toFixed(1)} nm`,
    panelX + 70,
    panelY + panelH - 28
  );
}

function drawZoneBars(x, y, w, h) {
  ctx.fillStyle = "#111";
  ctx.font = "bold 18px Arial";
  ctx.fillText(`Glass 5분할 Zone: 선택 Zone ${P.zone}`, x, y - 12);

  let zw = w / 5;

  for (let i = 0; i < 5; i++) {
    ctx.fillStyle = i + 1 === P.zone ? "#ff4b4b" : "#cbd5e1";
    roundedRect(x + i * zw + 4, y, zw - 8, h, 8, ctx.fillStyle);

    ctx.fillStyle = "white";
    ctx.font = "bold 17px Arial";
    ctx.fillText(`Z${i + 1}`, x + i * zw + zw / 2 - 13, y + 27);
  }
}

function draw() {
  ctx.clearRect(0, 0, 1200, 1080);
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, 1200, 1080);

  const tau = t / P.totalTime;

  drawTitle(
    `ITO/Ag/ITO Wet Etch Animation  |  Zone ${P.zone}  |  t=${t.toFixed(1)}s / ${P.totalTime}s`,
    32,
    42
  );

  drawSmallText(
    "Etchant diffusion + velocity field + isotropic thin-film etching / PR undercut",
    32,
    68
  );

  drawZoneBars(760, 32, 390, 38);

  drawTitle("(a) Etchant concentration field", 42, 115);
  drawField(40, 130, 1030, 250, "conc", t);
  drawLegend(1090, 130, 250, "conc", "low", "high");

  drawTitle("(b) Velocity magnitude + streamline", 42, 430);
  drawField(40, 445, 1030, 250, "vel", t);
  drawLegend(1090, 445, 250, "vel", "0", "high");

  drawTitle("(c) ITO/Ag/ITO 등방성 식각 단면", 42, 745);
  drawEtch(40, 760, 1030, 280, t);

  document.getElementById("timeLabel").textContent =
    `t = ${t.toFixed(1)} s   |   진행률 ${(tau * 100).toFixed(0)}%`;
}

function step(ts) {
  if (last === null) {
    last = ts;
  }

  let dt = (ts - last) / 1000;
  last = ts;

  if (running) {
    t += dt * P.totalTime / 10.0;

    if (t >= P.totalTime) {
      t = P.totalTime;
      running = false;
    }

    draw();
    requestAnimationFrame(step);
  }
}

document.getElementById("runBtn").onclick = () => {
  running = true;

  if (t >= P.totalTime) {
    t = 0;
  }

  last = null;
  requestAnimationFrame(step);
};

document.getElementById("pauseBtn").onclick = () => {
  running = false;
};

document.getElementById("resetBtn").onclick = () => {
  running = false;
  t = 0;
  draw();
};

draw();
</script>
"""

html = html_template.replace("__PARAMS__", json.dumps(params))

components.html(
    html,
    height=1160 if mode == "sim" else 1120,
    scrolling=False
)

st.divider()
st.subheader("현재 조건 요약")

st.write(
    {
        "상부 ITO (Å)": top_ito_A,
        "Ag (Å)": ag_A,
        "하부 ITO (Å)": bot_ito_A,
        "PR 두께 (µm)": pr_um,
        "PR taper angle (deg)": taper_angle,
        "PR–a-ITO adhesion index": adhesion,
        "선택 Zone": selected_zone,
        "선택 Zone flow factor": flow_factors[selected_zone - 1],
        "공정 시간 (sec)": total_time,
    }
)
