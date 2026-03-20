/** app.js — AirSense frontend logic */

// ============================
// Configuration & Constants
// ============================

const LEVEL_CONFIG = {
  good:                { label: 'Good',                     color: '#00BFA5', emoji: '✅' },
  moderate:            { label: 'Moderate',                 color: '#F9AB00', emoji: '🟡' },
  unhealthy_sensitive: { label: 'Unhealthy for Sensitive',  color: '#FF6D00', emoji: '⚠️' },
  unhealthy:           { label: 'Unhealthy',                color: '#D93025', emoji: '🔴' },
  very_unhealthy:      { label: 'Very Unhealthy',           color: '#6A1B9A', emoji: '🚨' },
  hazardous:           { label: 'Hazardous',                color: '#7E0023', emoji: '☠️' },
};

const LOADING_MSGS = {
  citizen: [
    '🌿 Fetching live AQI data...',
    '📊 Analysing 24-hour forecast...',
    '🔍 Running Gemini health analysis...',
    '✅ Building your air report...',
  ],
  school: [
    '🏫 Checking live AQI for your school...',
    '📅 Analysing activity time window...',
    '🔍 Gemini evaluating safety conditions...',
    '📋 Generating parent alert message...',
  ],
  commute: [
    '🗺️ Fetching AQI along your route...',
    '📊 Checking pollution forecast...',
    '🔍 Gemini planning your safest commute...',
    '🛵 Finalising route recommendations...',
  ],
};

const DEMOS = {
  citizen: { city: 'hyderabad', persona: 'child' },
  school: {
    school_name: 'DPS Hyderabad', city_school: 'hyderabad',
    activity: 'sports_day', planned_time: '10:00 AM', grade: 'primary',
  },
  commute: {
    origin_city: 'hyderabad', destination_city: 'secunderabad',
    departure_time: '8:00 AM', transport_mode: 'two_wheeler', duration_minutes: 25,
  },
};

// ============================
// UI State Management
// ============================

let currentInterval = null;

function switchTab(tabId) {
  // Update buttons
  document.querySelectorAll('[role="tab"]').forEach(btn => {
    const isSelected = btn.id === `tab-${tabId}`;
    btn.setAttribute('aria-selected', isSelected);
  });

  // Update panels
  document.querySelectorAll('[role="tabpanel"]').forEach(panel => {
    const isVisible = panel.id === `panel-${tabId}`;
    panel.hidden = !isVisible;
  });
}

function showLoading(featureId) {
  const container = document.getElementById(`${featureId}Loading`);
  const msgEl = document.getElementById(`${featureId}LoadingMsg`);
  container.style.display = 'flex';
  
  let i = 0;
  msgEl.textContent = LOADING_MSGS[featureId][0];
  
  if (currentInterval) clearInterval(currentInterval);
  currentInterval = setInterval(() => {
    i = (i + 1) % LOADING_MSGS[featureId].length;
    msgEl.textContent = LOADING_MSGS[featureId][i];
  }, 1800);
}

function hideLoading(featureId) {
  document.getElementById(`${featureId}Loading`).style.display = 'none';
  if (currentInterval) clearInterval(currentInterval);
}

function showError(featureId, msg) {
  const err = document.getElementById(`${featureId}Error`);
  err.textContent = msg;
  err.style.display = 'block';
}

function hideError(featureId) {
  document.getElementById(`${featureId}Error`).style.display = 'none';
}

function hideResults(featureId) {
  document.getElementById(`${featureId}Results`).innerHTML = '';
}

// ============================
// API Calls
// ============================

async function callAPI(endpoint, body, featureId) {
  if (window[`${featureId}Loading`]) return;
  window[`${featureId}Loading`] = true;

  showLoading(featureId);
  hideError(featureId);
  hideResults(featureId);

  try {
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    const data = await res.json();

    if (!res.ok) {
      showError(featureId, data.detail || 'Something went wrong. Please try again.');
      return;
    }

    renderResults(featureId, data);

  } catch (err) {
    console.error(err);
    showError(featureId, 'Network error. Check your connection or server status.');
  } finally {
    window[`${featureId}Loading`] = false;
    hideLoading(featureId);
  }
}

// ============================
// Rendering Logic
// ============================

function renderResults(featureId, data) {
  const results = document.getElementById(`${featureId}Results`);
  results.innerHTML = '';

  if (featureId === 'citizen') {
    renderCitizen(results, data);
  } else if (featureId === 'school') {
    renderSchool(results, data);
  } else if (featureId === 'commute') {
    renderCommute(results, data);
  }
}

function renderCitizen(container, data) {
  const { aqi, advice, forecast } = data;
  const config = LEVEL_CONFIG[aqi.level] || LEVEL_CONFIG.moderate;

  // 1. AQI Gauge Card
  const gauge = document.createElement('div');
  gauge.className = 'result-card aqi-gauge-card';
  gauge.innerHTML = `
    <div class="card-title">Live Air Quality</div>
    <div class="aqi-circle level-${aqi.level.replace(/_/g, '-')}">
      <span class="aqi-number">${aqi.aqi}</span>
      <span class="aqi-label-sm">AQI INDEX</span>
    </div>
    <div class="aqi-level-badge level-${aqi.level.replace(/_/g, '-')}">
      ${config.emoji} ${config.label}
    </div>
    <div class="aqi-meta">
      <div class="aqi-meta-item"><span class="meta-val">${aqi.pm25 || 'N/A'}</span><span class="meta-key">PM2.5</span></div>
      <div class="aqi-meta-item"><span class="meta-val">${aqi.pm10 || 'N/A'}</span><span class="meta-key">PM10</span></div>
      <div class="aqi-meta-item"><span class="meta-val">${aqi.dominant}</span><span class="meta-key">Dominant</span></div>
    </div>
    <p style="margin-top:16px; font-size:0.8rem; color:var(--text-muted)">Station: ${aqi.station}</p>
  `;
  container.appendChild(gauge);

  // 2. Health Advice Card
  const healthCard = document.createElement('div');
  healthCard.className = 'result-card';
  const riskLabel = document.createElement('div'); riskLabel.className = 'card-title'; riskLabel.textContent = 'Health Analysis';
  healthCard.appendChild(riskLabel);
  
  const hRisk = document.createElement('p'); 
  hRisk.style.fontWeight = '600'; hRisk.style.marginBottom = '16px';
  hRisk.textContent = advice.health_risk;
  healthCard.appendChild(hRisk);

  const list = document.createElement('ul'); list.className = 'advice-list';
  advice.immediate_advice.forEach(tip => {
    const li = document.createElement('li');
    li.innerHTML = `<span class="advice-check">✦</span> <span>${tip}</span>`;
    list.appendChild(li);
  });
  healthCard.appendChild(list);
  container.appendChild(healthCard);

  // 3. Best Window & Mask Card
  const windowCard = document.createElement('div');
  windowCard.className = 'result-card';
  windowCard.innerHTML = `
    <div class="card-title">Best Outdoor Window</div>
    <div class="info-row"><span class="info-key">Recommended Time</span><span class="info-val">${advice.best_outdoor_window}</span></div>
    <div class="info-row"><span class="info-key">Reason</span><span class="info-val">${advice.best_window_reason}</span></div>
    <div class="info-row" style="margin-top:12px; border-top:1px solid var(--border); padding-top:12px;">
      <span class="info-key">Mask Protection</span>
      <span class="mask-chip ${advice.mask_required ? 'mask-required' : 'mask-optional'}">
        ${advice.mask_required ? '😷 Required: ' + advice.mask_type : '✅ Not required'}
      </span>
    </div>
    <div class="info-row"><span class="info-key">Indoor Tip</span><span class="info-val">${advice.indoor_tip}</span></div>
  `;
  container.appendChild(windowCard);

  // 4. 24h Trend
  const trendCard = document.createElement('div');
  trendCard.className = 'result-card';
  trendCard.innerHTML = `
    <div class="card-title">24-Hour PM2.5 Projection</div>
    <div class="forecast-strip">
      ${forecast.hourly_summary.map(h => `
        <div class="forecast-chip">
          <div class="fc-hour">${h.hour}</div>
          <div class="fc-pm25">${h.pm25}</div>
          <div class="fc-wind">🌬️ ${h.wind} km/h</div>
        </div>
      `).join('')}
    </div>
  `;
  container.appendChild(trendCard);
}

function renderSchool(container, data) {
  const { aqi, recommendation, forecast } = data;
  
  // 1. Verdict Banner
  const banner = document.createElement('div');
  banner.className = `verdict-banner verdict-${recommendation.recommendation}`;
  banner.innerHTML = `
    <div class="verdict-title">${recommendation.recommendation.toUpperCase()}</div>
    <div class="verdict-reason">${recommendation.reason}</div>
  `;
  container.appendChild(banner);

  // 2. Recommended Action Card
  const actionCard = document.createElement('div');
  actionCard.className = 'result-card';
  actionCard.innerHTML = `
    <div class="card-title">Safety Recommendation</div>
    <div class="info-row"><span class="info-key">Reschedule to</span><span class="info-val">${recommendation.recommended_time}</span></div>
    <div class="info-row"><span class="info-key">Forecasted PM2.5</span><span class="info-val">${recommendation.recommended_time_pm25} μg/m³</span></div>
    <div class="info-row"><span class="info-key">Expected Recovery</span><span class="info-val">${recommendation.recovery_expected_by}</span></div>
    <div class="info-row"><span class="info-key">Indoor Alternative</span><span class="info-val">${recommendation.indoor_alternative}</span></div>
  `;
  container.appendChild(actionCard);

  // 3. Parent Alert Card
  const alertCard = document.createElement('div');
  alertCard.className = 'result-card';
  alertCard.innerHTML = `
    <div class="card-title">Parent Notification (Copyable)</div>
    <textarea id="parentAlertText" class="parent-alert-textarea" readonly></textarea>
    <button id="copyBtn" class="btn-copy" onclick="copyParentAlert()">📋 Copy Alert</button>
  `;
  container.appendChild(alertCard);
  document.getElementById('parentAlertText').value = recommendation.parent_alert_message;

  // 4. Protective Measures
  const measuresCard = document.createElement('div');
  measuresCard.className = 'result-card';
  measuresCard.innerHTML = `<div class="card-title">Protective Measures</div>`;
  const list = document.createElement('ul'); list.className = 'advice-list';
  recommendation.protective_measures.forEach(m => {
    const li = document.createElement('li');
    li.innerHTML = `<span class="advice-check">🛡️</span> <span>${m}</span>`;
    list.appendChild(li);
  });
  measuresCard.appendChild(list);
  container.appendChild(measuresCard);
}

function renderCommute(container, data) {
  const { origin_aqi, dest_aqi, plan, forecast } = data;

  // 1. Risk Summary
  const riskCard = document.createElement('div');
  riskCard.className = 'result-card';
  riskCard.innerHTML = `
    <div class="card-title">Commute Risk Assessment</div>
    <div style="text-align:center; padding: 10px 0;">
      <div class="risk-badge risk-${plan.route_risk.replace(/_/g, '-')}">
        ${plan.route_risk.replace(/_/g, ' ')} Risk
      </div>
      <p style="margin-top:12px; font-weight:600;">${plan.risk_reason}</p>
    </div>
  `;
  container.appendChild(riskCard);

  // 2. Planning Card
  const planCard = document.createElement('div');
  planCard.className = 'result-card';
  planCard.innerHTML = `
    <div class="card-title">Journey Plan</div>
    <div class="info-row"><span class="info-key">Best Departure Time</span><span class="info-val">${plan.best_departure_time}</span></div>
    <div class="info-row"><span class="info-key">Exposure Projection</span><span class="info-val">${plan.estimated_exposure_μgm3} μg/m³</span></div>
    <div class="info-row"><span class="info-key">Avoid Reason</span><span class="info-val">${plan.avoid_peak_hour_reason}</span></div>
    <div class="info-row"><span class="info-key">Alternative Mode</span><span class="info-val">${plan.alternative_mode}</span></div>
    <div class="info-row" style="margin-top:12px; border-top:1px solid var(--border); padding-top:12px;">
      <span class="info-key">Mask Required</span>
      <span class="mask-chip ${plan.mask_required ? 'mask-required' : 'mask-optional'}">
        ${plan.mask_required ? '😷 Yes: ' + plan.mask_type : '✅ No'}
      </span>
    </div>
  `;
  container.appendChild(planCard);

  // 3. Map Card
  const mapCard = document.createElement('div');
  mapCard.className = 'result-card';
  mapCard.style.padding = '0';
  mapCard.innerHTML = `<div id="commuteMap" style="height:250px; border-radius:var(--radius-lg); overflow:hidden;"></div>`;
  container.appendChild(mapCard);
  
  const q = encodeURIComponent(`${data.origin_aqi.city} to ${data.dest_aqi.city}, India`);
  document.getElementById('commuteMap').innerHTML = `
    <iframe title="Commute route" src="https://www.google.com/maps?q=${q}&output=embed"
      width="100%" height="100%" style="border:0;" allowfullscreen loading="lazy"></iframe>`;

  // 4. Tips
  const tipsCard = document.createElement('div');
  tipsCard.className = 'result-card';
  tipsCard.innerHTML = `<div class="card-title">Commute Safety Tips</div>`;
  const list = document.createElement('ul'); list.className = 'advice-list';
  plan.protection_tips.forEach(tip => {
    const li = document.createElement('li');
    li.innerHTML = `<span class="advice-check">📍</span> <span>${tip}</span>`;
    list.appendChild(li);
  });
  tipsCard.appendChild(list);
  container.appendChild(tipsCard);
}

// ============================
// Event Helpers
// ============================

async function copyParentAlert() {
  const text = document.getElementById('parentAlertText').value;
  const btn = document.getElementById('copyBtn');
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = '✅ Copied!';
    setTimeout(() => btn.textContent = '📋 Copy Alert', 2000);
  } catch {
    document.getElementById('parentAlertText').select();
    document.execCommand('copy');
    btn.textContent = '✅ Copied!';
    setTimeout(() => btn.textContent = '📋 Copy Alert', 2000);
  }
}

function loadDemo(feature) {
  const demo = DEMOS[feature];
  Object.entries(demo).forEach(([key, val]) => {
    const el = document.getElementById(key);
    if (el) el.value = val;
  });
  document.getElementById(`${feature}Btn`).click();
}

// ============================
// Initialization
// ============================

document.addEventListener('DOMContentLoaded', () => {
  // Tab clicking
  document.querySelectorAll('[role="tab"]').forEach(tab => {
    tab.addEventListener('click', () => {
      const panelId = tab.getAttribute('aria-controls').split('-')[1];
      switchTab(panelId);
    });
  });

  // Submit handlers
  document.getElementById('citizenBtn').onclick = () => {
    const city = document.getElementById('city').value.trim();
    const persona = document.getElementById('persona').value;
    if (!city) return showError('citizen', 'Please enter a city name.');
    callAPI('/api/citizen', { city, persona }, 'citizen');
  };

  document.getElementById('schoolBtn').onclick = () => {
    const req = {
      school_name: document.getElementById('school_name').value.trim(),
      city: document.getElementById('city_school').value.trim(),
      activity: document.getElementById('activity').value,
      planned_time: document.getElementById('planned_time').value,
      grade: document.getElementById('grade').value,
    };
    if (!req.school_name || !req.city) return showError('school', 'Please fill all school details.');
    callAPI('/api/school', req, 'school');
  };

  document.getElementById('commuteBtn').onclick = () => {
    const req = {
      origin_city: document.getElementById('origin_city').value.trim(),
      destination_city: document.getElementById('destination_city').value.trim(),
      departure_time: document.getElementById('departure_time').value,
      transport_mode: document.getElementById('transport_mode').value,
      duration_minutes: parseInt(document.getElementById('duration_minutes').value) || 30,
    };
    if (!req.origin_city || !req.destination_city) return showError('commute', 'Please enter origin and destination.');
    callAPI('/api/commute', req, 'commute');
  };
});
