const input = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const chatBox = document.getElementById("chat-box");


function addMessage(message, type) {

    const messageDiv = document.createElement("div");

    messageDiv.classList.add("message");

    if (type === "user") {
        messageDiv.classList.add("user-message");
    } else {
        messageDiv.classList.add("ai-message");
    }

    messageDiv.textContent = message;

    chatBox.appendChild(messageDiv);

    chatBox.scrollTop = chatBox.scrollHeight;
}


async function sendMessage() {

    const message = input.value.trim();

    if (!message) {
        return;
    }


    // Show user message
    addMessage(message, "user");

    // Clear input
    input.value = "";

    // Disable button
    sendButton.disabled = true;
    sendButton.textContent = "Thinking...";


    try {

        console.log("Sending message:", message);


        const response = await fetch(
            "/chat",    
            {
                // http://127.0.0.1:8000  this link will only work on my system only
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    message: message
                })
            }
        );


        console.log("Response status:", response.status);


        if (!response.ok) {
            throw new Error(
                `Server returned ${response.status}`
            );
        }


        const data = await response.json();

        console.log("AI response:", data);


        addMessage(
            data.response,
            "ai"
        );


    } catch (error) {

        console.error("Error:", error);

        addMessage(
            "Could not connect to the AI agent.",
            "ai"
        );

    }


    sendButton.disabled = false;
    sendButton.textContent = "Send";

    input.focus();
}


// Send button
sendButton.addEventListener(
    "click",
    sendMessage
);


// Press Enter
input.addEventListener(
    "keydown",
    function(event) {

        if (event.key === "Enter") {
            sendMessage();
        }

    }
);