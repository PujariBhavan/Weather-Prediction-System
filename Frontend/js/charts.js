// RenewCast AI — Chart rendering
let forecastChartInst = null;
let solarChartInst    = null;
let windChartInst     = null;

function renderForecastChart(fore) {
    const labels = fore.timestamps.map(t => {
        const d = new Date(t);
        return `${d.getMonth()+1}/${d.getDate()} ${String(d.getHours()).padStart(2,'0')}:00`;
    });
    const solarData = fore.solar.map(f => f.predicted_power_kw);
    const windData  = fore.wind.map(f  => f.predicted_power_kw);
    const totalData = solarData.map((s, i) => +(s + windData[i]).toFixed(3));

    // Main 48-h chart
    const ctx1 = document.getElementById("forecastChart").getContext("2d");
    if (forecastChartInst) forecastChartInst.destroy();
    forecastChartInst = new Chart(ctx1, {
        type: "line",
        data: {
            labels,
            datasets: [
                {
                    label: "Solar Power (kW)",
                    data: solarData,
                    borderColor: "#f59e0b",
                    backgroundColor: "rgba(245,158,11,0.12)",
                    fill: true, tension: 0.4, pointRadius: 3,
                },
                {
                    label: "Wind Power (kW)",
                    data: windData,
                    borderColor: "#06b6d4",
                    backgroundColor: "rgba(6,182,212,0.10)",
                    fill: true, tension: 0.4, pointRadius: 3,
                },
                {
                    label: "Total (kW)",
                    data: totalData,
                    borderColor: "#6366f1",
                    backgroundColor: "transparent",
                    borderDash: [6,3], tension: 0.4, pointRadius: 0,
                },
            ],
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { position: "top" } },
            scales: {
                x: { grid: { color: "rgba(0,0,0,0.05)" } },
                y: { grid: { color: "rgba(0,0,0,0.05)" }, title: { display: true, text: "Power (kW)" } },
            },
        },
    });

    // Solar mini chart
    const ctx2 = document.getElementById("solarChart").getContext("2d");
    if (solarChartInst) solarChartInst.destroy();
    solarChartInst = new Chart(ctx2, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                label: "Solar (kW)",
                data: solarData,
                backgroundColor: "rgba(245,158,11,0.7)",
                borderRadius: 4,
            }],
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { display: false }, y: { grid: { color: "rgba(0,0,0,0.05)" } } },
        },
    });

    // Wind mini chart
    const ctx3 = document.getElementById("windChart").getContext("2d");
    if (windChartInst) windChartInst.destroy();
    windChartInst = new Chart(ctx3, {
        type: "line",
        data: {
            labels,
            datasets: [{
                label: "Wind (kW)",
                data: windData,
                borderColor: "#06b6d4",
                backgroundColor: "rgba(6,182,212,0.15)",
                fill: true, tension: 0.4, pointRadius: 2,
            }],
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { display: false }, y: { grid: { color: "rgba(0,0,0,0.05)" } } },
        },
    });
}
