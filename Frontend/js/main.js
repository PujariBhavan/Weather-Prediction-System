// RenewCast AI — Main forecast (hero card)
const API_BASE_URL = "http://127.0.0.1:5000/api";

// ── Tab switching (hero card) ────────────────────────────────────────────
document.querySelectorAll(".forecast-card .itab").forEach(btn => {
    btn.addEventListener("click", () => {
        const tab = btn.dataset.tab;
        document.querySelectorAll(".forecast-card .itab").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        document.querySelectorAll(".forecast-card .tab-content").forEach(c => c.classList.remove("active"));
        document.getElementById(`${tab}-tab`).classList.add("active");
        if (tab === "city") {
            document.getElementById("lat-input").value = "";
            document.getElementById("lon-input").value = "";
        } else {
            document.getElementById("city-input").value = "";
        }
    });
});

// ── Helpers ──────────────────────────────────────────────────────────────
function showLoading()  { document.getElementById("loading").style.display = "flex"; }
function hideLoading()  { document.getElementById("loading").style.display = "none"; }
function showError(msg) {
    document.getElementById("error").style.display = "flex";
    document.getElementById("error-message").textContent = msg;
}
function closeError()   { document.getElementById("error").style.display = "none"; }

// ── Weather icon helper ───────────────────────────────────────────────────
function weatherIcon(desc) {
    desc = (desc || "").toLowerCase();
    if (desc.includes("thunder")) return "⛈️";
    if (desc.includes("drizzle")) return "🌦️";
    if (desc.includes("rain"))    return "🌧️";
    if (desc.includes("snow"))    return "❄️";
    if (desc.includes("mist") || desc.includes("fog")) return "🌫️";
    if (desc.includes("overcast")) return "☁️";
    if (desc.includes("cloud"))   return "⛅";
    return "☀️";
}

// ── Render main results ───────────────────────────────────────────────────
function renderResults(data) {
    document.getElementById("results").style.display = "block";
    document.getElementById("results").scrollIntoView({ behavior: "smooth" });

    const loc   = data.location;
    const cur   = data.current_weather;
    const pred  = data.current_predictions;
    const fore  = data.forecast;

    // Location
    document.getElementById("location-name").textContent   = loc.name;
    document.getElementById("location-coords").textContent = `${loc.lat}°N, ${loc.lon}°E`;
    document.getElementById("weather-icon").textContent    = weatherIcon(cur.weather_desc);

    // Power cards
    document.getElementById("solar-current").textContent = pred.solar.predicted_power_kw.toFixed(2);
    document.getElementById("wind-current").textContent  = pred.wind.predicted_power_kw.toFixed(2);
    document.getElementById("total-current").textContent = pred.total_power_kw.toFixed(2);
    document.getElementById("solar-trend").querySelector("span").textContent = `${pred.solar.efficiency_pct}% efficiency`;
    document.getElementById("wind-trend").querySelector("span").textContent  = pred.wind.wind_regime || "";
    document.getElementById("efficiency-fill").style.width = Math.min(
        (pred.total_power_kw / 2535) * 100, 100
    ) + "%";
    document.getElementById("efficiency-value").textContent =
        ((pred.total_power_kw / 2535) * 100).toFixed(1) + "%";

    // Weather conditions
    document.getElementById("temp-value").textContent      = `${cur.temperature}°C`;
    document.getElementById("humidity-value").textContent  = `${cur.humidity}%`;
    document.getElementById("wind-speed-value").textContent= `${cur.wind_speed} m/s`;
    document.getElementById("cloud-value").textContent     = `${cur.cloud_cover}%`;
    document.getElementById("irradiance-value").textContent= `${cur.solar_irradiance} W/m²`;
    document.getElementById("pressure-value").textContent  = `${cur.pressure} hPa`;

    // Charts
    if (typeof renderForecastChart === "function") renderForecastChart(fore);
    if (typeof renderMap          === "function") renderMap(loc.lat, loc.lon, loc.name);
}

// ── Hero predict button ───────────────────────────────────────────────────
document.getElementById("predict-btn").addEventListener("click", async () => {
    const city = document.getElementById("city-input").value.trim();
    const lat  = parseFloat(document.getElementById("lat-input").value);
    const lon  = parseFloat(document.getElementById("lon-input").value);

    if (!city && (isNaN(lat) || isNaN(lon))) {
        showError("Please enter a city name or valid coordinates.");
        return;
    }

    showLoading();
    closeError();
    document.getElementById("results").style.display = "none";

    try {
        const body = city ? { city } : { lat, lon };
        const res  = await fetch(`${API_BASE_URL}/predict`, {
            method : "POST",
            headers: { "Content-Type": "application/json" },
            body   : JSON.stringify(body),
        });
        const data = await res.json();
        if (data.error) throw new Error(data.error);
        renderResults(data);
    } catch (err) {
        showError(err.message);
    } finally {
        hideLoading();
    }
});

// Allow pressing Enter
document.getElementById("city-input").addEventListener("keydown", e => {
    if (e.key === "Enter") document.getElementById("predict-btn").click();
});
