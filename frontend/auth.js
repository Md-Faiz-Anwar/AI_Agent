
const API_URL = "";


// SHOW MESSAGE

function showMessage(message, success = false) {

    const messageBox = document.getElementById("auth-message");

    messageBox.textContent = message;
    messageBox.style.color = success ? "green" : "red";

}


// SWITCH LOGIN / SIGNUP

const loginForm = document.getElementById("login-form");
const signupForm = document.getElementById("signup-form");

const switchButton = document.getElementById("switch-button");
const switchText = document.getElementById("switch-text");

const formTitle = document.getElementById("form-title");
const formSubtitle = document.getElementById("form-subtitle");

let showingSignup = false;

switchButton.addEventListener("click", () => {

    showingSignup = !showingSignup;

    loginForm.classList.toggle("hidden", showingSignup);
    signupForm.classList.toggle("hidden", !showingSignup);

    formTitle.textContent = showingSignup
        ? "Create Account"
        : "Welcome Back";

    formSubtitle.textContent = showingSignup
        ? "Create your AI Agent account"
        : "Login to continue to your AI Agent";

    switchText.textContent = showingSignup
        ? "Already have an account?"
        : "Don't have an account?";

    switchButton.textContent = showingSignup
        ? "Login"
        : "Sign up";

    showMessage("");

});


// SIGNUP

signupForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    const name = document.getElementById("signup-name").value.trim();
    const email = document.getElementById("signup-email").value.trim();
    const password = document.getElementById("signup-password").value;

    try {

        const response = await fetch(`${API_URL}/auth/signup`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                name,
                email,
                password
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Signup failed");
        }

        signupForm.reset();

        showingSignup = false;

        loginForm.classList.remove("hidden");
        signupForm.classList.add("hidden");

        formTitle.textContent = "Welcome Back";
        formSubtitle.textContent = "Login to continue to your AI Agent";

        switchText.textContent = "Don't have an account?";
        switchButton.textContent = "Sign up";

        document.getElementById("login-email").value = email;

        showMessage("Account created successfully! Please login.", true);

    } catch (error) {

        showMessage(error.message);

    }

});


// LOGIN

loginForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;

    try {

        const response = await fetch(`${API_URL}/auth/login`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                email,
                password
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Login failed");
        }

        localStorage.setItem(
            "current_user",
            JSON.stringify(data.user)
        );

        showMessage("Login successful! Opening dashboard...", true);

        window.location.href = "/dashboard";

    } catch (error) {

        showMessage(error.message);

    }

});


// SHOW / HIDE PASSWORD

document.querySelectorAll(".toggle-password").forEach(button => {

    button.addEventListener("click", () => {

        const target = document.getElementById(button.dataset.target);

        if (target.type === "password") {
            target.type = "text";
            button.textContent = "Hide";
        } else {
            target.type = "password";
            button.textContent = "Show";
        }

    });

});


// GOOGLE LOGIN PLACEHOLDER

document.getElementById("google-login").addEventListener("click", () => {

    showMessage("Google login is not configured yet.");

});
