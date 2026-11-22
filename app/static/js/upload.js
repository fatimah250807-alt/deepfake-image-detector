/*
 * Image Upload screen (UC-3): quick checks in the browser, a preview of the
 * selected image, a loading indicator, and sending the image to the server
 * with fetch(). The server checks the file again - these checks are only
 * for fast feedback.
 */
(function () {
    "use strict";

    var form = document.getElementById("upload-form");
    if (!form) { return; }

    var input = document.getElementById("image");
    var preview = document.getElementById("preview");
    var errorBox = document.getElementById("upload-error");
    var button = document.getElementById("analyze-btn");
    var loading = document.getElementById("loading");
    var rules = form.dataset;  // values written by the server from config.py

    function showError(message) {
        errorBox.textContent = message;          // textContent: safe against XSS
        errorBox.classList.remove("hidden");
    }

    function clearError() {
        errorBox.textContent = "";
        errorBox.classList.add("hidden");
    }

    function setLoading(isLoading) {
        button.disabled = isLoading;
        input.disabled = isLoading;
        loading.classList.toggle("hidden", !isLoading);
    }

    /* Returns an error message, or null if the file looks valid (FR-09). */
    function checkFile(file) {
        if (!file) { return rules.msgSelect; }
        var extension = file.name.indexOf(".") >= 0 ? file.name.split(".").pop().toLowerCase() : "";
        var extensionOk = rules.extensions.split(",").indexOf(extension) >= 0;
        var typeOk = rules.mimeTypes.split(",").indexOf(file.type) >= 0;
        var sizeOk = file.size > 0 && file.size <= Number(rules.maxBytes);
        return (extensionOk && typeOk && sizeOk) ? null : rules.msgUnsupported;
    }

    /* Show a preview of the chosen image before it is uploaded. */
    input.addEventListener("change", function () {
        clearError();
        var file = input.files[0];
        var error = checkFile(file);
        if (error) {
            preview.classList.add("hidden");
            if (file) { showError(error); }
            return;
        }
        preview.src = URL.createObjectURL(file);
        preview.classList.remove("hidden");
    });

    form.addEventListener("submit", function (event) {
        event.preventDefault();  // we send the form ourselves with fetch()
        clearError();

        var file = input.files[0];
        var error = checkFile(file);
        if (error) { showError(error); return; }

        var data = new FormData();
        data.append("image", file);
        setLoading(true);

        fetch(form.action, {
            method: "POST",
            body: data,
            headers: {
                // CSRF token from the <meta> tag in base.html
                "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content
            },
            credentials: "same-origin"
        })
            .then(function (response) {
                return response.json().then(function (body) {
                    return { ok: response.ok, body: body };
                });
            })
            .then(function (result) {
                if (result.ok) {
                    window.location.href = result.body.result_url;  // go to the Results screen
                } else {
                    setLoading(false);
                    showError(result.body.error || rules.msgFailed);
                }
            })
            .catch(function () {
                setLoading(false);
                showError(rules.msgFailed);  // network problem or unexpected reply
            });
    });
})();
