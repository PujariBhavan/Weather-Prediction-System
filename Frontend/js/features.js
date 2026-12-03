// RenewCast AI — Feature Tabs Logic
// Handles: Single City, Comparison, Household, Industrial, Dataset tabs

// ── Feature tab switching ────────────────────────────────────────────────
document.querySelectorAll(".ftab").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".ftab").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".ftab-panel").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(`panel-${btn.dataset.ftab}`).classList.add("active");
    });
});

// ── Shared UI helpers ────────────────────────────────────────────────────
function setLoading(btn, on) {
    btn.disabled = on;
    btn.textContent = on ? "Loading…" : btn.getAttribute("data-label") || btn.textContent;
}

function showPanelResult(id, html) {
    const el = document.getElementById(id);
    el.innerHTML = html;
    el.style.display = "block";
    el.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function kw(v) { return `<span class="mono">${Number(v).toFixed(2)}</span> kW`; }
function pct(v) { return `${Number(v).toFixed(1)}%`; }

function statusBadge(status) {
    return status === "sufficient"
        ? `<span class="badge-ok">✅ Sufficient</span>`
        : `<span class="badge-warn">⚠️ Insufficient</span>`;
}

function coverageBar(pct_val) {
    const w = Math.min(pct_val, 100);
    const color = w >= 80 ? "#10b981" : w >= 40 ? "#f59e0b" : "#ef4444";
    return `
        <div class="cov-bar-wrap">
            <div class="cov-bar-track">
                <div class="cov-bar-fill" style="width:${w}%;background:${color}"></div>
            </div>
            <span class="cov-pct">${pct(pct_val)}</span>
        </div>`;
}

// ── 1. Single City (panel) ────────────────────────────────────────────────
const singleBtn = document.getElementById("single-btn");
singleBtn.setAttribute("data-label", "Run Forecast →");
singleBtn.addEventListener("click", async () => {
    const city = document.getElementById("single-city").value.trim();
    if (!city) return alert("Please enter a city name.");

    setLoading(singleBtn, true);
    try {
        const res  = await fetch(`${API_BASE}/predict`, {
            method : "POST",
            headers: { "Content-Type": "application/json" },
            body   : JSON.stringify({ city }),
        });
        const d = await res.json();
        if (d.error) throw new Error(d.error);

        const p   = d.current_predictions;
        const cur = d.current_weather;
        showPanelResult("single-result", `
            <div class="result-grid-3">
                <div class="res-card solar-res">
                    <div class="res-ico">☀️</div>
                    <div class="res-label">Solar Power</div>
                    <div class="res-val">${kw(p.solar.predicted_power_kw)}</div>
                    <div class="res-sub">${pct(p.solar.efficiency_pct)} efficiency</div>
                </div>
                <div class="res-card wind-res">
                    <div class="res-ico">💨</div>
                    <div class="res-label">Wind Power</div>
                    <div class="res-val">${kw(p.wind.predicted_power_kw)}</div>
                    <div class="res-sub">${p.wind.wind_regime || "–"}</div>
                </div>
                <div class="res-card total-res">
                    <div class="res-ico">⚡</div>
                    <div class="res-label">Total Output</div>
                    <div class="res-val">${kw(p.total_power_kw)}</div>
                    <div class="res-sub">at ${d.location.name}</div>
                </div>
            </div>
            <div class="weather-strip">
                <span>🌡️ ${cur.temperature}°C</span>
                <span>💧 ${cur.humidity}%</span>
                <span>🌬️ ${cur.wind_speed} m/s</span>
                <span>☁️ ${cur.cloud_cover}%</span>
                <span>🔆 ${cur.solar_irradiance} W/m²</span>
                <span>📊 ${cur.pressure} hPa</span>
            </div>
        `);
    } catch (e) {
        showPanelResult("single-result", `<div class="err-msg">❌ ${e.message}</div>`);
    } finally {
        setLoading(singleBtn, false);
    }
});

// ── 2. City Comparison ────────────────────────────────────────────────────
const compareBtn = document.getElementById("compare-btn");
compareBtn.setAttribute("data-label", "Compare →");
compareBtn.addEventListener("click", async () => {
    const city1 = document.getElementById("city1-input").value.trim();
    const city2 = document.getElementById("city2-input").value.trim();
    if (!city1 || !city2) return alert("Please enter both city names.");

    setLoading(compareBtn, true);
    try {
        const res = await fetch(`${API_BASE}/compare`, {
            method : "POST",
            headers: { "Content-Type": "application/json" },
            body   : JSON.stringify({ city1, city2 }),
        });
        const d = await res.json();
        if (d.error) throw new Error(d.error);

        const p1   = d.city1.current_predictions;
        const p2   = d.city2.current_predictions;
        const cmp  = d.comparison;
        const n1   = d.city1.location.name;
        const n2   = d.city2.location.name;
        const w1   = d.city1.current_weather;
        const w2   = d.city2.current_weather;

        function winnerTag(winner, name) {
            return winner === name
                ? `<span class="winner-tag">🏆 Winner</span>`
                : `<span class="loser-tag">–</span>`;
        }

        showPanelResult("compare-result", `
            <div class="compare-table-wrap">
                <table class="compare-table">
                    <thead>
                        <tr>
                            <th>Metric</th>
                            <th>${n1}</th>
                            <th>${n2}</th>
                            <th>Difference</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>☀️ Solar Power</td>
                            <td>${kw(p1.solar.predicted_power_kw)} ${winnerTag(cmp.solar_winner, n1)}</td>
                            <td>${kw(p2.solar.predicted_power_kw)} ${winnerTag(cmp.solar_winner, n2)}</td>
                            <td class="mono">${cmp.solar_diff_kw.toFixed(2)} kW</td>
                        </tr>
                        <tr>
                            <td>💨 Wind Power</td>
                            <td>${kw(p1.wind.predicted_power_kw)} ${winnerTag(cmp.wind_winner, n1)}</td>
                            <td>${kw(p2.wind.predicted_power_kw)} ${winnerTag(cmp.wind_winner, n2)}</td>
                            <td class="mono">${cmp.wind_diff_kw.toFixed(2)} kW</td>
                        </tr>
                        <tr class="total-row">
                            <td>⚡ Total Output</td>
                            <td>${kw(p1.total_power_kw)} ${winnerTag(cmp.total_winner, n1)}</td>
                            <td>${kw(p2.total_power_kw)} ${winnerTag(cmp.total_winner, n2)}</td>
                            <td class="mono">${cmp.total_diff_kw.toFixed(2)} kW</td>
                        </tr>
                        <tr>
                            <td>🌡️ Temperature</td>
                            <td>${w1.temperature}°C</td>
                            <td>${w2.temperature}°C</td>
                            <td>–</td>
                        </tr>
                        <tr>
                            <td>🌬️ Wind Speed</td>
                            <td>${w1.wind_speed} m/s</td>
                            <td>${w2.wind_speed} m/s</td>
                            <td>–</td>
                        </tr>
                        <tr>
                            <td>☁️ Cloud Cover</td>
                            <td>${w1.cloud_cover}%</td>
                            <td>${w2.cloud_cover}%</td>
                            <td>–</td>
                        </tr>
                    </tbody>
                </table>
            </div>
            <div class="winner-banner">
                🏆 <strong>${cmp.total_winner}</strong> has higher total renewable energy potential
                by <strong>${cmp.total_diff_kw.toFixed(2)} kW</strong>
            </div>
        `);
    } catch (e) {
        showPanelResult("compare-result", `<div class="err-msg">❌ ${e.message}</div>`);
    } finally {
        setLoading(compareBtn, false);
    }
});

// ── 3. Household — build appliance grid ───────────────────────────────────
function buildApplianceGrid() {
    const grid = document.getElementById("appliance-grid");
    grid.innerHTML = "";
    Object.entries(APPLIANCE_CATALOG).forEach(([key, ap]) => {
        const card = document.createElement("div");
        card.className = "appliance-card";
        card.innerHTML = `
            <div class="ap-icon">${ap.icon}</div>
            <div class="ap-name">${ap.label}</div>
            <div class="ap-watts">${ap.watts} W</div>
            <div class="ap-qty">
                <button class="qty-btn" onclick="changeQty('${key}',-1)">−</button>
                <span class="qty-val" id="qty-${key}">0</span>
                <button class="qty-btn" onclick="changeQty('${key}',+1)">+</button>
            </div>
        `;
        grid.appendChild(card);
    });
}

window.changeQty = function(key, delta) {
    const el = document.getElementById(`qty-${key}`);
    const cur = parseInt(el.textContent) || 0;
    el.textContent = Math.max(0, cur + delta);
};

buildApplianceGrid();

const hhBtn = document.getElementById("household-btn");
hhBtn.setAttribute("data-label", "Calculate Coverage →");
hhBtn.addEventListener("click", async () => {
    const city = document.getElementById("hh-city").value.trim();
    if (!city) return alert("Please enter a city name.");

    const appliances = {};
    Object.keys(APPLIANCE_CATALOG).forEach(key => {
        const qty = parseInt(document.getElementById(`qty-${key}`).textContent) || 0;
        if (qty > 0) appliances[key] = qty;
    });
    if (Object.keys(appliances).length === 0) return alert("Please select at least one appliance.");

    const num_houses = parseInt(document.getElementById("hh-num-houses").value) || 1;
    setLoading(hhBtn, true);
    try {
        const res = await fetch(`${API_BASE}/household`, {
            method : "POST",
            headers: { "Content-Type": "application/json" },
            body   : JSON.stringify({ city, appliances, num_houses }),
        });
        const d = await res.json();
        if (d.error) throw new Error(d.error);

        const appRows = d.input_appliances.map(a =>
            `<tr><td>${a.appliance}</td><td>${a.quantity}</td><td>${a.power_w} W</td><td><strong>${a.total_w} W</strong></td></tr>`
        ).join("");

        showPanelResult("household-result", `
            <div class="result-grid-3">
                <div class="res-card solar-res">
                    <div class="res-ico">🏠</div>
                    <div class="res-label">Houses Supported</div>
                    <div class="res-val"><span class="mono">${d.houses_supported}</span></div>
                    <div class="res-sub">out of ${d.num_houses} requested</div>
                </div>
                <div class="res-card wind-res">
                    <div class="res-ico">⚡</div>
                    <div class="res-label">Energy Generated</div>
                    <div class="res-val">${kw(d.total_generated_kw)}</div>
                    <div class="res-sub">Total load: ${kw(d.total_load_kw)}</div>
                </div>
                <div class="res-card total-res">
                    <div class="res-ico">${d.status === "sufficient" ? "✅" : "⚠️"}</div>
                    <div class="res-label">Coverage</div>
                    <div class="res-val">${pct(d.coverage_pct)}</div>
                    <div class="res-sub">${statusBadge(d.status)}</div>
                </div>
            </div>
            ${coverageBar(d.coverage_pct)}
            ${d.surplus_kw > 0 ? `<div class="surplus-msg">✅ Surplus: <strong>${kw(d.surplus_kw)}</strong> — can export to grid</div>` : ""}
            ${d.deficit_kw > 0 ? `<div class="deficit-msg">⚠️ Deficit: <strong>${kw(d.deficit_kw)}</strong> — additional source needed</div>` : ""}
            <h4 class="res-sub-title">Appliance Breakdown (per house)</h4>
            <table class="mini-table">
                <thead><tr><th>Appliance</th><th>Qty</th><th>Unit Load</th><th>Total Load</th></tr></thead>
                <tbody>${appRows}</tbody>
                <tfoot><tr><td colspan="3"><strong>Total per house</strong></td><td><strong>${(d.load_per_house_kw*1000).toFixed(0)} W</strong></td></tr></tfoot>
            </table>
        `);
    } catch (e) {
        showPanelResult("household-result", `<div class="err-msg">❌ ${e.message}</div>`);
    } finally {
        setLoading(hhBtn, false);
    }
});

// ── 4. Industrial ─────────────────────────────────────────────────────────
const indBtn = document.getElementById("industrial-btn");
indBtn.setAttribute("data-label", "Calculate →");
indBtn.addEventListener("click", async () => {
    const city       = document.getElementById("ind-city").value.trim();
    const sector     = document.getElementById("ind-sector").value;
    const num_units  = parseInt(document.getElementById("ind-num-units").value) || 1;
    const shift_hours= parseInt(document.getElementById("ind-shift-hours").value) || 8;
    if (!city) return alert("Please enter a city name.");

    setLoading(indBtn, true);
    try {
        const res = await fetch(`${API_BASE}/industrial`, {
            method : "POST",
            headers: { "Content-Type": "application/json" },
            body   : JSON.stringify({ city, sector, num_units, shift_hours }),
        });
        const d = await res.json();
        if (d.error) throw new Error(d.error);

        showPanelResult("industrial-result", `
            <div class="result-grid-3">
                <div class="res-card solar-res">
                    <div class="res-ico">🏭</div>
                    <div class="res-label">Units Powered</div>
                    <div class="res-val"><span class="mono">${d.units_powered}</span></div>
                    <div class="res-sub">${d.sector_label}</div>
                </div>
                <div class="res-card wind-res">
                    <div class="res-ico">⚡</div>
                    <div class="res-label">Coverage</div>
                    <div class="res-val">${pct(d.coverage_pct)}</div>
                    <div class="res-sub">of ${kw(d.total_load_kw)} demand</div>
                </div>
                <div class="res-card total-res">
                    <div class="res-ico">🌿</div>
                    <div class="res-label">CO₂ Saved</div>
                    <div class="res-val"><span class="mono">${d.co2_saved_kg_hr}</span> <small>kg/hr</small></div>
                    <div class="res-sub">₹${d.daily_saving_inr}/day saved</div>
                </div>
            </div>
            ${coverageBar(d.coverage_pct)}
            ${d.surplus_kw > 0 ? `<div class="surplus-msg">✅ Surplus: <strong>${kw(d.surplus_kw)}</strong> available for other units</div>` : ""}
            ${d.deficit_kw > 0 ? `<div class="deficit-msg">⚠️ Deficit: <strong>${kw(d.deficit_kw)}</strong> — grid backup needed</div>` : ""}
            <div class="ind-details-grid">
                <div class="ind-det"><span>Sector</span><strong>${d.sector_label}</strong></div>
                <div class="ind-det"><span>Unit Load</span><strong>${d.unit_load_kw} kW each</strong></div>
                <div class="ind-det"><span>Total Load</span><strong>${kw(d.total_load_kw)}</strong></div>
                <div class="ind-det"><span>Generated</span><strong>${kw(d.total_generated_kw)}</strong></div>
                <div class="ind-det"><span>Shift Hours</span><strong>${d.shift_hours} h/day</strong></div>
                <div class="ind-det"><span>Daily Energy</span><strong>${d.daily_energy_kwh} kWh</strong></div>
                <div class="ind-det"><span>CO₂ Saved</span><strong>${d.co2_saved_kg_hr} kg/hr</strong></div>
                <div class="ind-det"><span>Daily Saving</span><strong>₹${d.daily_saving_inr}</strong></div>
            </div>
        `);
    } catch (e) {
        showPanelResult("industrial-result", `<div class="err-msg">❌ ${e.message}</div>`);
    } finally {
        setLoading(indBtn, false);
    }
});

// ── 5. Dataset & ML Metrics ───────────────────────────────────────────────
const dsBtn = document.getElementById("dataset-btn");
dsBtn.setAttribute("data-label", "Load Dataset Info →");
dsBtn.addEventListener("click", async () => {
    setLoading(dsBtn, true);
    try {
        const res = await fetch(`${API_BASE}/dataset/info`);
        const d   = await res.json();
        if (d.error) throw new Error(d.error);

        const srcRows = d.dataset_sources.map(s => `
            <div class="ds-src-card">
                <div class="ds-src-name">📦 ${s.name}</div>
                <div class="ds-src-meta">Source: <strong>${s.source}</strong> | License: ${s.license}</div>
                <a class="ds-src-url" href="${s.url}" target="_blank">${s.url}</a>
                <div class="ds-schema">Columns: ${s.schema.join(", ")}</div>
            </div>
        `).join("");

        const solarFeat = d.solar_features.map(f => `<span class="feat-chip">${f}</span>`).join("");
        const windFeat  = d.wind_features.map(f => `<span class="feat-chip">${f}</span>`).join("");
        const counts    = d.record_counts;

        showPanelResult("dataset-result", `
            <div class="ds-section">
                <h4>📦 Dataset Sources (Kaggle)</h4>
                ${srcRows}
            </div>
            <div class="ds-section">
                <h4>📊 Train / Test Split</h4>
                <div class="ds-split-bar">
                    <div class="ds-split-train" style="width:70%">70% Training<br>${(counts.solar_train||0).toLocaleString()} solar / ${(counts.wind_train||0).toLocaleString()} wind rows</div>
                    <div class="ds-split-test"  style="width:30%">30% Testing<br>${(counts.solar_test||0).toLocaleString()} solar / ${(counts.wind_test||0).toLocaleString()} wind rows</div>
                </div>
                <p class="ds-note">Split method: <code>sklearn.model_selection.train_test_split(random_state=42, shuffle=True)</code></p>
            </div>
            <div class="ds-section">
                <h4>🤖 Algorithm</h4>
                <div class="ds-algo-grid">
                    <div class="ds-algo-item"><span>Algorithm</span><strong>Random Forest Regressor</strong></div>
                    <div class="ds-algo-item"><span>n_estimators</span><strong>${d.hyperparameters.n_estimators}</strong></div>
                    <div class="ds-algo-item"><span>max_depth</span><strong>${d.hyperparameters.max_depth}</strong></div>
                    <div class="ds-algo-item"><span>max_features</span><strong>${d.hyperparameters.max_features}</strong></div>
                    <div class="ds-algo-item"><span>min_samples_leaf</span><strong>${d.hyperparameters.min_samples_leaf}</strong></div>
                    <div class="ds-algo-item"><span>random_state</span><strong>42</strong></div>
                </div>
            </div>
            <div class="ds-section">
                <h4>☀️ Solar Model Features (${d.solar_features.length})</h4>
                <div class="feat-chips">${solarFeat}</div>
            </div>
            <div class="ds-section">
                <h4>💨 Wind Model Features (${d.wind_features.length})</h4>
                <div class="feat-chips">${windFeat}</div>
            </div>
            <div class="ds-section">
                <h4>⚙️ Physical Constants</h4>
                <div class="ds-algo-grid">
                    ${Object.entries(d.physical_constants).map(([k,v]) =>
                        `<div class="ds-algo-item"><span>${k}</span><strong>${v}</strong></div>`
                    ).join("")}
                </div>
            </div>
            <div class="ds-note-box">
                ℹ️ Run <code>python backend/generate_dataset.py</code> then <code>python backend/model_trainer.py</code> to generate datasets and train models.
                Trained model metrics (R², MAE, RMSE) are printed to the terminal during training.
            </div>
        `);
    } catch (e) {
        showPanelResult("dataset-result", `<div class="err-msg">❌ ${e.message}</div>`);
    } finally {
        setLoading(dsBtn, false);
    }
});
