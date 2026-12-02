const apiStatus = document.getElementById("apiStatus");
const forecastButton = document.getElementById("forecastButton");
const message = document.getElementById("message");
const forecastTable = document.getElementById("forecastTable");

let forecastChart = null;

// Check API status
async function checkAPI() {
    try {
        const response = await fetch("/health");

        if (!response.ok) {
            throw new Error("API is unavailable");
        }

        const data = await response.json();

        apiStatus.textContent = data.model_loaded
            ? "Server online - Model loaded"
            : "Server online - Model not loaded";

    } catch (error) {
        apiStatus.textContent = "Server connection failed";
        console.error(error);
    }
}

// Generate 24-hour forecast
async function generateForecast() {
    forecastButton.disabled = true;
    message.textContent = "Generating forecast...";
    forecastTable.innerHTML = "";

    try {
        const response = await fetch("/forecast");

        if (!response.ok) {
            throw new Error("Forecast request failed");
        }

        const data = await response.json();

        const labels = [];
        const values = [];

        data.forecast.forEach(item => {
            const date = new Date(item.datetime);

            labels.push(date.toLocaleString());
            values.push(item.predicted_global_active_power);

            const row = document.createElement("tr");

            const dateCell = document.createElement("td");
            dateCell.textContent = date.toLocaleString();

            const valueCell = document.createElement("td");
            valueCell.textContent =
                item.predicted_global_active_power.toFixed(4);

            row.appendChild(dateCell);
            row.appendChild(valueCell);

            forecastTable.appendChild(row);
        });

        // Update chart
        if (forecastChart) {
            forecastChart.destroy();
        }

        const ctx = document.getElementById("forecastChart");

        forecastChart = new Chart(ctx, {
            type: "line",
            data: {
                labels: labels,
                datasets: [{
                    label: "Predicted Consumption (kW)",
                    data: values,
                    borderColor: "#2563eb",
                    backgroundColor: "rgba(37, 99, 235, 0.15)",
                    fill: true,
                    tension: 0.3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: "Consumption (kW)"
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: "Date and Time"
                        }
                    }
                }
            }
        });

        message.textContent = "Forecast generated successfully!";

    } catch (error) {
        message.textContent = "Error: " + error.message;
        console.error(error);

    } finally {
        forecastButton.disabled = false;
    }
}

forecastButton.addEventListener("click", generateForecast);

checkAPI();
