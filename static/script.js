const chat = document.getElementById("chat");
const form = document.getElementById("chatForm");
const input = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");

function addMessage(text, sender, meta = "") {
    const row = document.createElement("div");
    row.className = `message ${sender}`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = sender === "bot" ? "AI" : "YOU";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;

    if (meta) {
        const detail = document.createElement("span");
        detail.className = "match";
        detail.textContent = meta;
        bubble.appendChild(detail);
    }

    row.appendChild(avatar);
    row.appendChild(bubble);
    chat.appendChild(row);
    chat.scrollTop = chat.scrollHeight;
}

async function sendQuestion(question) {
    const cleanQuestion = question.trim();
    if (!cleanQuestion) return;

    addMessage(cleanQuestion, "user");
    input.value = "";
    sendButton.disabled = true;

    const loadingRow = document.createElement("div");
    loadingRow.className = "message bot";
    loadingRow.id = "loadingMessage";
    loadingRow.innerHTML = '<div class="avatar">AI</div><div class="bubble">Thinking...</div>';
    chat.appendChild(loadingRow);
    chat.scrollTop = chat.scrollHeight;

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: cleanQuestion })
        });

        if (!response.ok) throw new Error("The server could not process your question.");

        const data = await response.json();
        loadingRow.remove();

        let meta = "";
        if (data.matched_question) {
            meta = `Matched FAQ: ${data.matched_question} · Similarity: ${data.confidence}%`;
        }
        addMessage(data.answer, "bot", meta);
    } catch (error) {
        loadingRow.remove();
        addMessage(error.message || "Something went wrong. Please try again.", "bot");
    } finally {
        sendButton.disabled = false;
        input.focus();
    }
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    sendQuestion(input.value);
});

document.querySelectorAll(".suggestions button").forEach((button) => {
    button.addEventListener("click", () => sendQuestion(button.textContent));
});
