/**
 * Emotional Fitness Tracker Frontend Application Logic
 */

let currentParticipantId = "P4";
let currentMetricsData = null;
let hopeChartInstance = null;
let hrChartInstance = null;
let currentAlpha = 0.5;
let currentBeta = 0.5;

document.addEventListener("DOMContentLoaded", () => {
  initApp();
  setupEventListeners();
});

async function initApp() {
  await loadParticipants();
  await loadParticipantData(currentParticipantId);
}

function setupEventListeners() {
  // Participant Selector
  const participantSelect = document.getElementById("participant-select");
  if (participantSelect) {
    participantSelect.addEventListener("change", (e) => {
      currentParticipantId = e.target.value;
      loadParticipantData(currentParticipantId);
    });
  }

  // Alpha / Beta Sliders
  const alphaSlider = document.getElementById("alpha-slider");
  if (alphaSlider) {
    alphaSlider.addEventListener("input", (e) => {
      currentAlpha = parseFloat(e.target.value);
      currentBeta = parseFloat((1.0 - currentAlpha).toFixed(2));
      document.getElementById("alpha-val-display").textContent = currentAlpha.toFixed(2);
      document.getElementById("beta-val-display").textContent = currentBeta.toFixed(2);
      recalculateHopeWithCurrentWeights();
    });
  }

  // Workout Simulator Button
  const simBtn = document.getElementById("simulate-workout-btn");
  if (simBtn) {
    simBtn.addEventListener("click", handleSimulateWorkout);
  }

  // Chat Send Button & Enter Key
  const sendBtn = document.getElementById("send-chat-btn");
  const chatInput = document.getElementById("chat-input");
  if (sendBtn && chatInput) {
    sendBtn.addEventListener("click", () => handleSendMessage());
    chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        handleSendMessage();
      }
    });
  }

  // Quick Prompt Chips
  document.querySelectorAll(".chip-btn").forEach((chip) => {
    chip.addEventListener("click", () => {
      const query = chip.getAttribute("data-query");
      if (query) {
        document.getElementById("chat-input").value = query;
        handleSendMessage(query);
      }
    });
  });

  // Sensor Toggle Button
  const toggleSensorBtn = document.getElementById("toggle-sensor-btn");
  if (toggleSensorBtn) {
    toggleSensorBtn.addEventListener("click", handleToggleSensor);
  }
}

async function loadParticipants() {
  try {
    const res = await fetch("/api/participants");
    const data = await res.json();
    const select = document.getElementById("participant-select");
    if (select && data.participants) {
      select.innerHTML = "";
      data.participants.forEach((p) => {
        const opt = document.createElement("option");
        opt.value = p.id;
        opt.textContent = `${p.name} (${p.age}${p.gender[0]})`;
        if (p.id === currentParticipantId) opt.selected = true;
        select.appendChild(opt);
      });
    }
  } catch (err) {
    console.error("Error loading participants:", err);
  }
}

async function loadParticipantData(pid) {
  try {
    const [metricsRes, workoutsRes, hrStreamRes] = await Promise.all([
      fetch(`/api/participants/${pid}/metrics`),
      fetch(`/api/participants/${pid}/workouts?limit=8`),
      fetch(`/api/participants/${pid}/hr-stream`)
    ]);

    const metrics = await metricsRes.json();
    const workoutsData = await workoutsRes.json();
    const hrData = await hrStreamRes.json();

    currentMetricsData = metrics;
    updateDashboardUI(metrics);
    renderWorkoutsTable(workoutsData.workouts);
    renderHopeTrendChart(workoutsData.workouts);
    renderHRDynamicsChart(metrics.heart_rate.activity_breakdown);

    if (window.feather) feather.replace();
  } catch (err) {
    console.error("Error loading participant data:", err);
  }
}

function updateDashboardUI(data) {
  const hope = data.hope_calculation_details;
  
  // Update Gauge
  const hopeValEl = document.getElementById("hope-score-val");
  const gaugeCircle = document.getElementById("hope-gauge-circle");
  if (hopeValEl && gaugeCircle) {
    hopeValEl.textContent = hope.final_hybrid_hope_score.toFixed(1);
    
    // Circle circumference is 2 * PI * 75 ~= 471.2
    const circumference = 471.2;
    const progress = Math.max(0, Math.min(100, hope.final_hybrid_hope_score)) / 100;
    const offset = circumference - (progress * circumference);
    gaugeCircle.style.strokeDasharray = circumference;
    gaugeCircle.style.strokeDashoffset = offset;
  }

  // Pre vs Post HOPE
  document.getElementById("pre-hope-val").textContent = data.pre_workout_hope_score.toFixed(1);
  document.getElementById("post-hope-val").textContent = data.post_workout_hope_score.toFixed(1);
  
  // Resilience Category Badge
  const catBadge = document.getElementById("resilience-category-badge");
  if (catBadge) {
    catBadge.textContent = hope.resilience_category;
    catBadge.className = "card-badge " + (hope.final_hybrid_hope_score >= 80 ? "badge-emerald" : (hope.final_hybrid_hope_score >= 60 ? "badge-cyan" : "badge-amber"));
  }

  // Narrative text
  document.getElementById("resilience-narrative").textContent = hope.interpretation;

  // Molecular & Cardiovascular Cards
  document.getElementById("post-il6-val").textContent = data.biomarker_il6.post_workout_pg_ml.toFixed(2);
  document.getElementById("pre-il6-val").textContent = data.biomarker_il6.pre_workout_pg_ml.toFixed(2);
  document.getElementById("il6-delta-val").textContent = `+${data.biomarker_il6.delta_pg_ml.toFixed(2)} pg/mL`;

  document.getElementById("current-hr-val").textContent = data.heart_rate.current_bpm;
  document.getElementById("resting-hr-val").textContent = data.heart_rate.resting_bpm;
  document.getElementById("max-hr-val").textContent = data.heart_rate.max_bpm;

  // Recovery & Sleep
  document.getElementById("sleep-recovery-score").textContent = data.sleep_and_recovery.recovery_score;
  document.getElementById("hrv-val").textContent = `${data.heart_rate.hrv_rmssd_ms} ms`;
  document.getElementById("sleep-total-hrs").textContent = data.sleep_and_recovery.total_sleep_hours;

  // Table 1 Matrix
  const acts = data.heart_rate.activity_breakdown || {};
  document.getElementById("tb-before-sleep").textContent = acts.before_sleep || "--";
  document.getElementById("tb-after-sleep").textContent = acts.after_sleep || "--";
  document.getElementById("tb-before-bath").textContent = acts.before_bath || "--";
  document.getElementById("tb-after-bath").textContent = acts.after_bath || "--";
  document.getElementById("tb-before-eating").textContent = acts.before_eating || "--";
  document.getElementById("tb-after-eating").textContent = acts.after_eating || "--";
  document.getElementById("tb-before-exercise").textContent = acts.before_exercise || "--";
  document.getElementById("tb-after-exercise").textContent = acts.after_exercise || "--";

  updateFormulaBreakdown(hope);
}

function updateFormulaBreakdown(hope) {
  const box = document.getElementById("formula-breakdown-details");
  if (!box || !hope.formula_breakdown) return;

  const eq1 = hope.formula_breakdown.equation_1_il6;
  const eq3 = hope.formula_breakdown.equation_3_hr_normalized;
  const eq4 = hope.formula_breakdown.equation_4_hybrid;

  box.innerHTML = `
    <strong>Eq (1) IL-6 Score:</strong> ((${eq1.inputs.il6_post} - ${eq1.inputs.il6_pre}) / ${eq1.inputs.baseline_threshold}) &times; 100 = <strong>${eq1.result_score}</strong><br>
    <strong>Eq (3) Norm HR:</strong> [(${eq3.inputs.hr_exercise} - ${eq3.inputs.hr_rest}) &times; ${eq3.inputs.duration_factor} &times; 100] / (${eq3.inputs.hr_max} - ${eq3.inputs.hr_rest}) = <strong>${eq3.result_score}</strong><br>
    <strong>Eq (4) Hybrid:</strong> ${eq4.weights.alpha} &times; ${eq1.result_score} + ${eq4.weights.beta} &times; ${eq3.result_score} = <strong style="color: var(--cyan-neon);">${eq4.final_score}</strong>
  `;
}

async function recalculateHopeWithCurrentWeights() {
  if (!currentMetricsData) return;
  const p = currentMetricsData.participant;
  const w = currentMetricsData.latest_workout;

  try {
    const res = await fetch("/api/hope/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pre_il6: w ? w.pre_workout_il6_pg_ml : 0.2,
        post_il6: w ? w.post_workout_il6_pg_ml : 5.5,
        exercise_hr: w ? w.avg_hr_bpm : 180,
        rest_hr: p.resting_hr_bpm,
        max_hr: p.max_hr_bpm,
        duration_minutes: w ? w.duration_minutes : 45.0,
        alpha: currentAlpha,
        beta: currentBeta
      })
    });

    const result = await res.json();
    currentMetricsData.hope_calculation_details = result;
    updateDashboardUI(currentMetricsData);
  } catch (err) {
    console.error("Error recalculating HOPE score:", err);
  }
}

function renderWorkoutsTable(workouts) {
  const tbody = document.getElementById("workout-table-body");
  if (!tbody) return;

  if (!workouts || workouts.length === 0) {
    tbody.innerHTML = `<tr><td colspan="10" style="text-align: center; color: var(--text-muted); padding: 20px;">No workout sessions logged yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = workouts.map((w) => `
    <tr>
      <td><span style="font-family: var(--font-mono); color: var(--text-secondary);">${w.start_time}</span></td>
      <td><strong>${w.activity_type}</strong></td>
      <td>${w.duration_minutes} min</td>
      <td>${w.distance_km > 0 ? w.distance_km + " km / " : ""}${w.calories_burned} kcal</td>
      <td><strong style="color: var(--rose-neon);">${w.avg_hr_bpm}</strong> bpm</td>
      <td><span style="font-family: var(--font-mono);">${w.pre_workout_il6_pg_ml.toFixed(2)} &rarr; <strong style="color: var(--purple-neon);">${w.post_workout_il6_pg_ml.toFixed(2)}</strong></span></td>
      <td>${w.pre_workout_hope_score.toFixed(1)}</td>
      <td><strong>${w.post_workout_hope_score.toFixed(1)}</strong></td>
      <td><strong style="color: var(--cyan-neon); font-size: 1.05rem;">${w.hybrid_hope_score.toFixed(1)}</strong></td>
      <td><span class="card-badge badge-emerald">Simulated</span></td>
    </tr>
  `).join("");
}

function renderHopeTrendChart(workouts) {
  const ctx = document.getElementById("hopeTrendChart");
  if (!ctx) return;

  const reversed = [...(workouts || [])].reverse();
  const labels = reversed.map((w, idx) => `Session ${idx + 1}`);
  const hopeScores = reversed.map((w) => w.hybrid_hope_score);
  const il6PostValues = reversed.map((w) => w.post_workout_il6_pg_ml);

  if (hopeChartInstance) {
    hopeChartInstance.destroy();
  }

  hopeChartInstance = new Chart(ctx, {
    type: "line",
    data: {
      labels: labels.length > 0 ? labels : ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5"],
      datasets: [
        {
          label: "Hybrid HOPE Score",
          data: hopeScores.length > 0 ? hopeScores : [78, 82, 85, 88, 91],
          borderColor: "#00F0FF",
          backgroundColor: "rgba(0, 240, 255, 0.15)",
          borderWidth: 3,
          fill: true,
          tension: 0.35,
          yAxisID: "y"
        },
        {
          label: "Sweat IL-6 (pg/mL)",
          data: il6PostValues.length > 0 ? il6PostValues : [4.9, 5.1, 5.3, 5.5, 5.6],
          borderColor: "#8B5CF6",
          borderWidth: 2,
          borderDash: [5, 5],
          tension: 0.35,
          yAxisID: "y1"
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { labels: { color: "#94A3B8", font: { size: 11 } } }
      },
      scales: {
        x: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#64748B" } },
        y: {
          min: 0,
          max: 100,
          grid: { color: "rgba(255,255,255,0.05)" },
          ticks: { color: "#00F0FF" },
          title: { display: true, text: "HOPE Score (0-100)", color: "#00F0FF", font: { size: 10 } }
        },
        y1: {
          min: 0,
          max: 8,
          position: "right",
          grid: { drawOnChartArea: false },
          ticks: { color: "#8B5CF6" },
          title: { display: true, text: "IL-6 pg/mL", color: "#8B5CF6", font: { size: 10 } }
        }
      }
    }
  });
}

function renderHRDynamicsChart(activityMap) {
  const ctx = document.getElementById("hrDynamicsChart");
  if (!ctx || !activityMap) return;

  const labels = [
    "Before Sleep", "After Sleep", "Before Bath", "After Bath",
    "Before Eat", "After Eat", "Pre-Exercise", "Post-Exercise"
  ];
  const values = [
    activityMap.before_sleep || 90,
    activityMap.after_sleep || 85,
    activityMap.before_bath || 80,
    activityMap.after_bath || 97,
    activityMap.before_eating || 90,
    activityMap.after_eating || 110,
    activityMap.before_exercise || 90,
    activityMap.after_exercise || 180
  ];

  if (hrChartInstance) {
    hrChartInstance.destroy();
  }

  hrChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Pulse Rate (bpm)",
          data: values,
          backgroundColor: values.map((v, i) => i === 7 ? "#F43F5E" : (i === 1 ? "#10B981" : "rgba(0, 240, 255, 0.45)")),
          borderColor: values.map((v, i) => i === 7 ? "#F43F5E" : (i === 1 ? "#10B981" : "#00F0FF")),
          borderWidth: 1,
          borderRadius: 6
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#94A3B8", font: { size: 10 } } },
        y: {
          min: 40,
          max: 200,
          grid: { color: "rgba(255,255,255,0.05)" },
          ticks: { color: "#64748B" },
          title: { display: true, text: "Beats Per Minute (bpm)", color: "#94A3B8", font: { size: 10 } }
        }
      }
    }
  });
}

async function handleSimulateWorkout() {
  const activity = document.getElementById("sim-activity-select").value;
  const intensity = document.getElementById("sim-intensity-select").value;
  const duration = parseFloat(document.getElementById("sim-duration-input").value) || 45.0;
  const preIl6 = parseFloat(document.getElementById("sim-pre-il6-input").value) || 0.20;

  const btn = document.getElementById("simulate-workout-btn");
  btn.disabled = true;
  btn.innerHTML = `<i data-feather="loader" style="width: 14px; animation: spin 1s linear infinite;"></i> Computing Hybrid HOPE...`;

  try {
    const res = await fetch("/api/simulate-workout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        participant_id: currentParticipantId,
        activity_type: activity,
        duration_minutes: duration,
        intensity: intensity,
        pre_il6: preIl6
      })
    });

    const data = await res.json();
    await loadParticipantData(currentParticipantId);

    // Append AI notification into chat
    appendAssistantChatMessage({
      content: `Simulated a new ${intensity} ${activity} session (${duration} min). Exercise triggered an IL-6 increase to ${data.workout.post_workout_il6_pg_ml} pg/mL with an exercise HR of ${data.workout.avg_hr_bpm} bpm, yielding a Hybrid HOPE Score of ${data.workout.hybrid_hope_score}/100.`,
      metrics_used: [
        `Activity: ${activity} (${duration}m)`,
        `Peak HR: ${data.workout.avg_hr_bpm} bpm`,
        `IL-6 Delta: +${(data.workout.post_workout_il6_pg_ml - data.workout.pre_workout_il6_pg_ml).toFixed(2)} pg/mL`,
        `Hybrid HOPE: ${data.workout.hybrid_hope_score}/100`
      ],
      reasoning_steps: [
        "1. Real-time simulation generated skeletal muscle contraction stress.",
        "2. Deterministic HOPE engine calculated molecular & cardiovascular sub-scores.",
        "3. Live dashboard and longitudinal history updated successfully."
      ],
      actionable_recommendation: "Allow 24-48 hours for recovery and cytokine stabilization before another high-intensity session."
    });

  } catch (err) {
    console.error("Simulation error:", err);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i data-feather="zap" style="width: 16px; vertical-align: middle;"></i> Simulate & Compute Hybrid HOPE Score`;
    if (window.feather) feather.replace();
  }
}

async function handleSendMessage(overrideQuery) {
  const input = document.getElementById("chat-input");
  const query = overrideQuery || input.value.trim();
  if (!query) return;

  appendUserChatMessage(query);
  if (!overrideQuery) input.value = "";

  // Show typing indicator
  const messagesContainer = document.getElementById("chat-messages");
  const typingId = "typing-" + Date.now();
  const typingEl = document.createElement("div");
  typingEl.id = typingId;
  typingEl.className = "message-item assistant";
  typingEl.innerHTML = `<div class="message-bubble" style="color: var(--text-muted); font-style: italic;">AI Agent analyzing physiological data & running HOPE engine...</div>`;
  messagesContainer.appendChild(typingEl);
  messagesContainer.scrollTop = messagesContainer.scrollHeight;

  try {
    const res = await fetch("/api/agent/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: query,
        participant_id: currentParticipantId
      })
    });

    const data = await res.json();
    const typingNode = document.getElementById(typingId);
    if (typingNode) typingNode.remove();

    appendAssistantChatMessage(data);
  } catch (err) {
    console.error("Chat error:", err);
    const typingNode = document.getElementById(typingId);
    if (typingNode) typingNode.remove();
    appendAssistantChatMessage({
      content: "Sorry, I encountered an issue connecting to the reasoning service. Please try again.",
      metrics_used: [],
      reasoning_steps: []
    });
  }
}

function appendUserChatMessage(text) {
  const container = document.getElementById("chat-messages");
  const msgEl = document.createElement("div");
  msgEl.className = "message-item user";
  msgEl.innerHTML = `<div class="message-bubble">${escapeHtml(text)}</div>`;
  container.appendChild(msgEl);
  container.scrollTop = container.scrollHeight;
}

function appendAssistantChatMessage(data) {
  const container = document.getElementById("chat-messages");
  const msgEl = document.createElement("div");
  msgEl.className = "message-item assistant";

  // Format Tool calls
  let toolsHtml = "";
  if (data.tool_calls && data.tool_calls.length > 0) {
    toolsHtml = `<div style="margin-top: 6px; display: flex; flex-wrap: wrap; gap: 4px;">` +
      data.tool_calls.map((tc) => `<span class="tool-invocation-pill"><i data-feather="terminal" style="width: 10px;"></i> ${tc.tool_name}()</span>`).join("") +
      `</div>`;
  }

  // Format Metrics Used
  let metricsHtml = "";
  if (data.metrics_used && data.metrics_used.length > 0) {
    metricsHtml = `<div class="metrics-badge-wrap">` +
      data.metrics_used.map((m) => `<span class="metric-pill">${escapeHtml(m)}</span>`).join("") +
      `</div>`;
  }

  // Format Reasoning
  let reasoningHtml = "";
  if (data.reasoning_steps && data.reasoning_steps.length > 0) {
    reasoningHtml = `
      <div class="reasoning-accordion">
        <strong style="color: var(--purple-neon); display: block; margin-bottom: 4px;">Physiological Reasoning:</strong>
        ${data.reasoning_steps.map((s) => `<div>&bull; ${escapeHtml(s)}</div>`).join("")}
      </div>
    `;
  }

  // Format Recommendation
  let recHtml = "";
  if (data.actionable_recommendation) {
    recHtml = `
      <div class="recommendation-box">
        <strong>Recommendation:</strong> ${escapeHtml(data.actionable_recommendation)}
      </div>
    `;
  }

  // Disclaimer
  const disclaimerHtml = data.disclaimer ? `<div class="disclaimer-text">${escapeHtml(data.disclaimer)}</div>` : "";

  msgEl.innerHTML = `
    <div class="message-bubble">
      ${data.content}
      ${toolsHtml}
      ${metricsHtml}
      ${reasoningHtml}
      ${recHtml}
      ${disclaimerHtml}
    </div>
  `;

  container.appendChild(msgEl);
  container.scrollTop = container.scrollHeight;
  if (window.feather) feather.replace();
}

async function handleToggleSensor() {
  const btn = document.getElementById("toggle-sensor-btn");
  const badge = document.getElementById("sensor-status-badge");
  const modeText = document.getElementById("hardware-mode-text");

  try {
    const isCurrentlyConnected = btn.textContent.includes("Disconnect");
    const nextState = !isCurrentlyConnected;

    const res = await fetch(`/api/sensor/toggle-live?connect=${nextState}`, { method: "POST" });
    const data = await res.json();

    if (nextState) {
      btn.textContent = "Disconnect BLE Gateway";
      btn.className = "btn-secondary";
      badge.className = "card-badge badge-emerald";
      badge.innerHTML = `<span style="width: 6px; height: 6px; border-radius: 50%; background: #10B981; display: inline-block;"></span><span>BLE 5.0 Gateway Connected</span>`;
      modeText.textContent = "Mode: Hardware Adapter (12-bit ADC BLE 5.0 @ 1Hz)";
    } else {
      btn.textContent = "Connect BLE Gateway";
      badge.className = "card-badge badge-amber";
      badge.innerHTML = `<span style="width: 6px; height: 6px; border-radius: 50%; background: #F59E0B; display: inline-block;"></span><span>Demo Benchmark Active</span>`;
      modeText.textContent = "Mode: Synthetic Simulation Benchmark";
    }
  } catch (err) {
    console.error("Sensor toggle error:", err);
  }
}

function escapeHtml(str) {
  if (!str) return "";
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}
