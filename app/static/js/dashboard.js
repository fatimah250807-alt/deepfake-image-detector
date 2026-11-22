/*
 * Admin Dashboard (UC-6): asks the server for the statistics in JSON and
 * writes each number into its card. Shows "No data yet" when there are no
 * scans, and an error message if the server or database is unavailable.
 */
(function () {
    "use strict";

    var dashboard = document.getElementById("dashboard");
    if (!dashboard) { return; }

    var messageBox = document.getElementById("stats-message");
    var errorBox = document.getElementById("stats-error");
    var loading = document.getElementById("stats-loading");

    function show(box, text) {
        box.textContent = text;              // textContent: safe against XSS
        box.classList.remove("hidden");
    }

    function fillCards(stats) {
        dashboard.querySelectorAll("[data-field]").forEach(function (card) {
            var value = stats[card.dataset.field];
            if (card.dataset.field === "average_confidence") {
                value = value === null ? "-" : value.toFixed(2) + "%";
            }
            card.textContent = value;
        });
    }

    fetch(dashboard.dataset.url, { credentials: "same-origin" })
        .then(function (response) {
            return response.json().then(function (body) {
                return { ok: response.ok, body: body };
            });
        })
        .then(function (result) {
            loading.classList.add("hidden");
            if (!result.ok) {
                show(errorBox, result.body.error);
                return;
            }
            fillCards(result.body);
            if (result.body.message) {
                show(messageBox, result.body.message);   // "No data yet"
            }
        })
        .catch(function () {
            loading.classList.add("hidden");
            show(errorBox, "Could not load statistics. Please try again.");
        });
})();
