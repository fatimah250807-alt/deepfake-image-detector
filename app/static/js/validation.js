/*
 * Client-side checks for the Login and Registration forms.
 * They give instant feedback only - the server checks everything again
 * (app/validators.py), because browser checks can be switched off.
 * Messages are added with textContent (never innerHTML) to prevent XSS.
 */
(function () {
    "use strict";

    function showErrors(list, errors) {
        list.textContent = "";
        errors.forEach(function (message) {
            var item = document.createElement("li");
            item.textContent = message;
            list.appendChild(item);
        });
    }

    // ----- Registration form (same rules as validate_registration) -----
    var registerForm = document.getElementById("register-form");
    if (registerForm) {
        registerForm.addEventListener("submit", function (event) {
            var rules = registerForm.dataset;
            var username = registerForm.username.value.trim();
            var email = registerForm.email.value.trim();
            var password = registerForm.password.value;
            var errors = [];

            if (!username) {
                errors.push("Username is required.");
            } else if (username.length < Number(rules.usernameMin) || username.length > Number(rules.usernameMax)) {
                errors.push("Username must be " + rules.usernameMin + "-" + rules.usernameMax + " characters long.");
            } else if (!/^[A-Za-z0-9_]+$/.test(username)) {
                errors.push("Username may contain only letters, digits and underscores.");
            }

            if (!email) {
                errors.push("E-mail is required.");
            } else if (email.length > Number(rules.emailMax) || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
                errors.push("Please enter a valid e-mail address.");
            }

            if (!password) {
                errors.push("Password is required.");
            } else if (password.length < Number(rules.passwordMin) || password.length > Number(rules.passwordMax) ||
                       !/[A-Za-z]/.test(password) || !/[0-9]/.test(password)) {
                errors.push("Password must be at least " + rules.passwordMin +
                            " characters and contain both letters and digits.");
            }

            if (errors.length > 0) {
                event.preventDefault();  // stop the form from being sent
                showErrors(document.getElementById("client-errors"), errors);
            }
        });
    }

    // ----- Login form: username and password must not be blank -----
    var loginForm = document.getElementById("login-form");
    if (loginForm) {
        loginForm.addEventListener("submit", function (event) {
            if (!loginForm.username.value.trim() || !loginForm.password.value) {
                event.preventDefault();
                showErrors(document.getElementById("client-errors"),
                           ["Please enter your username and password."]);
            }
        });
    }
})();
