
const input = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const stopButton = document.getElementById("stop-button");
const chatBox = document.getElementById("chat-box");
const chatHistory = document.getElementById("chat-history");
const newChatButton = document.getElementById("new-chat-button");
const exportTxtButton = document.getElementById("export-txt-button");
const exportPdfButton = document.getElementById("export-pdf-button");

const API_URL = "";

const currentUser = JSON.parse(
    localStorage.getItem("current_user") || "null"
);

let chats = [];
let activeChatId = null;
let isSending = false;
let abortController = null;


// CHECK LOGIN

if (!currentUser || !currentUser.id) {
    window.location.replace("/");
}


// API REQUEST HELPER

async function apiRequest(url, options = {}) {

    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Something went wrong");
    }

    return data;
}


// LOAD CHATS FROM DATABASE

async function loadChats() {

    try {

        const data = await apiRequest(
            `/conversations?user_id=${currentUser.id}`
        );

        const loadedChats = await Promise.all(
            data.map(async (item) => {

                const messages = await apiRequest(
                    `/conversations/${item.id}/messages?user_id=${currentUser.id}`
                );

                return {
                    id: item.id,
                    title: item.title,
                    messages: messages,
                    updatedAt: new Date(item.updated_at).getTime()
                };

            })
        );

        chats = loadedChats;

        chats.sort((a, b) => b.updatedAt - a.updatedAt);

        if (chats.length > 0) {

            activeChatId = chats[0].id;

        } else {

            createNewChat();
            return;

        }

        renderChatHistory();
        renderMessages();

    } catch (error) {

        console.error("Chat history error:", error);

        alert("Could not load chat history: " + error.message);

    }

}


// GET ACTIVE CHAT

function getActiveChat() {

    return chats.find(
        chat => String(chat.id) === String(activeChatId)
    );

}


// CREATE NEW CHAT

function createNewChat() {

    const newChat = {
        id: "new-" + Date.now(),
        title: "New chat",
        messages: [],
        updatedAt: Date.now()
    };

    chats.unshift(newChat);

    activeChatId = newChat.id;

    renderChatHistory();
    renderMessages();

    input.focus();

}


// RENDER CHAT HISTORY

function renderChatHistory() {

    chatHistory.innerHTML = "";

    const sortedChats = [...chats].sort(
        (a, b) => b.updatedAt - a.updatedAt
    );

    sortedChats.forEach(chat => {

        const chatItem = document.createElement("div");

        chatItem.classList.add("sidebar-item", "history-item");

        if (String(chat.id) === String(activeChatId)) {
            chatItem.classList.add("active");
        }

        const title = document.createElement("span");

        title.className = "history-title";
        title.textContent = chat.title;

        const menuButton = document.createElement("button");

        menuButton.className = "history-menu-button";
        menuButton.type = "button";
        menuButton.textContent = "•••";

        const menu = document.createElement("div");

        menu.className = "history-menu";

        const renameButton = document.createElement("button");

        renameButton.type = "button";
        renameButton.textContent = "✏️ Rename";

        const deleteButton = document.createElement("button");

        deleteButton.type = "button";
        deleteButton.textContent = "🗑️ Delete";
        deleteButton.className = "delete-option";

        menu.appendChild(renameButton);
        menu.appendChild(deleteButton);

        chatItem.appendChild(title);
        chatItem.appendChild(menuButton);
        chatItem.appendChild(menu);


        // OPEN CHAT

        title.addEventListener("click", () => {

            if (isSending) return;

            activeChatId = chat.id;

            renderChatHistory();
            renderMessages();

        });


        // MENU BUTTON

        menuButton.addEventListener("click", event => {

            event.stopPropagation();

            document.querySelectorAll(".history-menu.open")
                .forEach(item => item.classList.remove("open"));

            menu.classList.toggle("open");

        });


        // RENAME CHAT

        renameButton.addEventListener("click", async event => {

            event.stopPropagation();

            const newTitle = prompt(
                "Enter new chat name:",
                chat.title
            );

            if (!newTitle || !newTitle.trim()) return;

            try {

                if (typeof chat.id === "number") {

                    await apiRequest(
                        `/conversations/${chat.id}/rename`,
                        {
                            method: "PUT",
                            body: JSON.stringify({
                                user_id: currentUser.id,
                                title: newTitle.trim()
                            })
                        }
                    );

                }

                chat.title = newTitle.trim();

                renderChatHistory();

            } catch (error) {

                alert(error.message);

            }

        });


        // DELETE CHAT

        deleteButton.addEventListener("click", async event => {

            event.stopPropagation();

            if (isSending) return;

            if (!confirm(`Delete "${chat.title}"?`)) return;

            try {

                if (typeof chat.id === "number") {

                    await apiRequest(
                        `/conversations/${chat.id}?user_id=${currentUser.id}`,
                        {
                            method: "DELETE"
                        }
                    );

                }

                chats = chats.filter(
                    item => item.id !== chat.id
                );

                if (String(activeChatId) === String(chat.id)) {
                    activeChatId = null;
                }

                if (!activeChatId) {

                    if (chats.length > 0) {

                        activeChatId = chats[0].id;

                    } else {

                        createNewChat();
                        return;

                    }

                }

                renderChatHistory();
                renderMessages();

            } catch (error) {

                alert(error.message);

            }

        });

        chatHistory.appendChild(chatItem);

    });

}


// WELCOME SCREEN

function showWelcomeScreen() {

    chatBox.innerHTML = `
        <div class="welcome-screen">

            <div class="welcome-icon">✦</div>

            <h1>How can I help you today?</h1>

            <p>
                I'm your AI assistant. Ask me anything,
                explore ideas, or get help with your work.
            </p>

            <div class="suggestion-grid">

                <div class="suggestion-card">
                    <span>💡</span>
                    <strong>Generate ideas</strong>
                    <p>Brainstorm creative ideas</p>
                </div>

                <div class="suggestion-card">
                    <span>💻</span>
                    <strong>Write code</strong>
                    <p>Build and debug your code</p>
                </div>

                <div class="suggestion-card">
                    <span>📚</span>
                    <strong>Learn something</strong>
                    <p>Understand new topics</p>
                </div>

                <div class="suggestion-card">
                    <span>✍️</span>
                    <strong>Write anything</strong>
                    <p>Create and improve content</p>
                </div>

            </div>

        </div>
    `;

}


// RENDER MESSAGES

function renderMessages() {

    const activeChat = getActiveChat();

    chatBox.innerHTML = "";

    if (!activeChat || !activeChat.messages.length) {

        showWelcomeScreen();
        return;

    }

    activeChat.messages.forEach(message => {

        addMessage(message.content, message.role);

    });

    chatBox.scrollTop = chatBox.scrollHeight;

}


// ADD MESSAGE

function addMessage(message, type) {

    const messageDiv = document.createElement("div");

    messageDiv.classList.add("message");

    if (type === "user") {

        messageDiv.classList.add("user-message");
        messageDiv.textContent = message;

    } else {

        messageDiv.classList.add("ai-message");

        if (
            typeof marked !== "undefined" &&
            typeof DOMPurify !== "undefined"
        ) {

            const rawHTML = marked.parse(message);

            messageDiv.innerHTML = DOMPurify.sanitize(rawHTML);

            messageDiv.querySelectorAll("pre").forEach(block => {

                const copyButton = document.createElement("button");

                copyButton.type = "button";
                copyButton.className = "copy-code-button";
                copyButton.textContent = "Copy";

                copyButton.addEventListener("click", async () => {

                    const code = block.querySelector("code");

                    try {

                        await navigator.clipboard.writeText(
                            code ? code.innerText : block.innerText
                        );

                        copyButton.textContent = "Copied!";

                        setTimeout(() => {
                            copyButton.textContent = "Copy";
                        }, 1500);

                    } catch (error) {

                        console.error("Copy failed:", error);

                    }

                });

                block.appendChild(copyButton);

            });

        } else {

            messageDiv.textContent = message;

        }

    }

    chatBox.appendChild(messageDiv);

    chatBox.scrollTop = chatBox.scrollHeight;

}


// LOADING

function showLoading() {

    const loadingDiv = document.createElement("div");

    loadingDiv.classList.add("message", "ai-message");
    loadingDiv.id = "loading-message";
    loadingDiv.textContent = "Thinking...";

    chatBox.appendChild(loadingDiv);

    chatBox.scrollTop = chatBox.scrollHeight;

}


function removeLoading() {

    const loadingMessage = document.getElementById("loading-message");

    if (loadingMessage) {
        loadingMessage.remove();
    }

}


// SEND MESSAGE


async function sendMessage() {

    if (isSending) return;

    const message = input.value.trim();

    if (!message) return;

    let activeChat = getActiveChat();

    if (!activeChat) {
        createNewChat();
        activeChat = getActiveChat();
    }

    if (!activeChat) return;

    const isNewChat = typeof activeChat.id !== "number";

    if (activeChat.messages.length === 0) {
        activeChat.title = message.length > 35
            ? message.substring(0, 35) + "..."
            : message;
    }

    activeChat.messages.push({
        role: "user",
        content: message
    });

    activeChat.updatedAt = Date.now();

    renderChatHistory();
    renderMessages();

    input.value = "";

    isSending = true;

    sendButton.disabled = true;
    sendButton.style.display = "none";

    stopButton.style.display = "flex";

    abortController = new AbortController();

    let assistantMessage = null;

    try {

        const response = await fetch("/chat/stream", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            signal: abortController.signal,

            body: JSON.stringify({
                user_id: currentUser.id,
                message: message,
                conversation_id: isNewChat ? null : activeChat.id
            })

        });

        if (!response.ok) {

            let errorMessage = "Something went wrong.";

            try {
                const errorData = await response.json();
                errorMessage = errorData.detail || errorMessage;
            } catch (error) {
                // Keep default error message
            }

            throw new Error(errorMessage);
        }

        // GET DATABASE CONVERSATION ID

        const conversationId = response.headers.get(
            "X-Conversation-ID"
        );

        if (conversationId) {

            activeChat.id = Number(conversationId);
            activeChatId = Number(conversationId);

        }

        activeChat.updatedAt = Date.now();

        renderChatHistory();

        // REMOVE OLD LOADING MESSAGE

        removeLoading();

        // CREATE EMPTY AI MESSAGE

        assistantMessage = {
            role: "assistant",
            content: ""
        };

        activeChat.messages.push(assistantMessage);

        renderMessages();

        // READ STREAM

        const reader = response.body.getReader();

        const decoder = new TextDecoder();

        let messageDiv = chatBox.lastElementChild;

        while (true) {

            const { value, done } = await reader.read();

            if (done) break;

            const chunk = decoder.decode(value, {
                stream: true
            });

            assistantMessage.content += chunk;

            if (
                typeof marked !== "undefined" &&
                typeof DOMPurify !== "undefined"
            ) {

                const rawHTML = marked.parse(
                    assistantMessage.content
                );

                messageDiv.innerHTML = DOMPurify.sanitize(rawHTML);

            } else {

                messageDiv.textContent = assistantMessage.content;

            }

            chatBox.scrollTop = chatBox.scrollHeight;

        }

        // PROCESS REMAINING DECODER DATA

        const remaining = decoder.decode();

        if (remaining) {

            assistantMessage.content += remaining;

            if (
                typeof marked !== "undefined" &&
                typeof DOMPurify !== "undefined"
            ) {

                messageDiv.innerHTML = DOMPurify.sanitize(
                    marked.parse(assistantMessage.content)
                );

            } else {

                messageDiv.textContent = assistantMessage.content;

            }

        }

        // ADD COPY BUTTONS TO CODE BLOCKS

        if (assistantMessage.content) {

            renderMessages();

        }

    } catch (error) {

        console.error("Streaming Error:", error);

        removeLoading();

        if (error.name === "AbortError") {

            if (assistantMessage) {

                assistantMessage.content += "\n\n*Generation stopped.*";

            } else {

                activeChat.messages.push({
                    role: "assistant",
                    content: "Generation stopped."
                });

            }

        } else {

            const errorText = "Sorry, something went wrong. " + error.message;

            if (assistantMessage) {

                assistantMessage.content += "\n\n" + errorText;

            } else {

                activeChat.messages.push({
                    role: "assistant",
                    content: errorText
                });

            }

        }

        renderMessages();
        renderChatHistory();

    } finally {

        isSending = false;
        abortController = null;

        stopButton.style.display = "none";

        sendButton.style.display = "flex";
        sendButton.disabled = false;
        sendButton.innerHTML = "<span>↑</span>";

        input.focus();

    }

}



// STOP GENERATING

stopButton.addEventListener("click", () => {

    if (abortController) {

        abortController.abort();

    }

});


// LOGOUT

function logout() {

    localStorage.removeItem("current_user");

    window.location.replace("/");

}


// EVENT LISTENERS

sendButton.addEventListener("click", sendMessage);

input.addEventListener("keydown", function(event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendMessage();

    }

});

newChatButton.addEventListener("click", () => {

    if (isSending) return;

    createNewChat();

});


// START APPLICATION

stopButton.style.display = "none";

if (currentUser && currentUser.id) {

    loadChats();

}


function getChatForExport() {
    const activeChat = getActiveChat();

    if (!activeChat || !activeChat.messages || activeChat.messages.length === 0) {
        alert("There are no messages to export.");
        return null;
    }

    return activeChat;
}

function getSafeFilename(name) {
    return (name || "AI-Agent-Chat")
        .replace(/[<>:"/\\|?*\x00-\x1F]/g, "-")
        .trim() || "AI-Agent-Chat";
}

// EXPORT CHAT AS TXT
function exportChatAsTXT() {
    const activeChat = getChatForExport();

    if (!activeChat) return;

    const lines = [
        `AI Agent - ${activeChat.title || "Conversation"}`,
        `Exported: ${new Date().toLocaleString()}`,
        "",
        "========================================",
        ""
    ];

    activeChat.messages.forEach(message => {
        const role = message.role === "user" ? "You" : "AI Agent";

        lines.push(
            `${role}:`,
            message.content || "",
            "",
            "----------------------------------------",
            ""
        );
    });

    const blob = new Blob(
        [lines.join("\n")],
        { type: "text/plain;charset=utf-8" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = `${getSafeFilename(activeChat.title)}.txt`;

    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);
}

// ESCAPE HTML FOR PDF
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// EXPORT CHAT AS PDF
function exportChatAsPDF() {
    const activeChat = getChatForExport();

    if (!activeChat) return;

    const printWindow = window.open("", "_blank");

    if (!printWindow) {
        alert("Please allow pop-ups to export PDF.");
        return;
    }

    const messagesHTML = activeChat.messages.map(message => {
        const role = message.role === "user" ? "You" : "AI Agent";

        const content = escapeHTML(message.content || "")
            .replace(/\n/g, "<br>");

        return `
            <section class="message">
                <h3>${role}</h3>
                <div>${content}</div>
            </section>
        `;
    }).join("");

    printWindow.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
            <title>${escapeHTML(activeChat.title || "AI Agent Chat")}</title>

            <style>
                body {
                    font-family: Arial, sans-serif;
                    padding: 30px;
                    color: #222;
                    line-height: 1.6;
                }

                h1 {
                    border-bottom: 2px solid #ddd;
                    padding-bottom: 12px;
                }

                .date {
                    color: #777;
                    font-size: 13px;
                    margin-bottom: 25px;
                }

                .message {
                    margin-bottom: 22px;
                    padding-bottom: 15px;
                    border-bottom: 1px solid #ddd;
                    overflow-wrap: anywhere;
                }

                .message h3 {
                    margin-bottom: 8px;
                    color: #333;
                }

                @media print {
                    body {
                        padding: 10px;
                    }

                    .message {
                        break-inside: avoid;
                    }
                }
            </style>
        </head>

        <body>
            <h1>${escapeHTML(activeChat.title || "AI Agent Chat")}</h1>

            <div class="date">
                Exported: ${new Date().toLocaleString()}
            </div>

            ${messagesHTML}
        </body>
        </html>
    `);

    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
}

// EXPORT BUTTON EVENTS
if (exportTxtButton) {
    exportTxtButton.addEventListener("click", exportChatAsTXT);
}

if (exportPdfButton) {
    exportPdfButton.addEventListener("click", exportChatAsPDF);
}

