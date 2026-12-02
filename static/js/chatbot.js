/* Student Chatbot Frontend Logic */

(function () {
    const STORAGE_KEY = "college_faq_chat_history_v1";
    const WELCOME_TEXT =
        "Hello! Welcome to the Sample Institute of Technology & Management Helpdesk. Ask me anything about admissions, courses, fees, scholarships, exams, hostel, library, placements, or campus facilities.";

    const chatMessages = document.getElementById("chatMessages");
    const chatForm = document.getElementById("chatForm");
    const questionInput = document.getElementById("questionInput");
    const sendBtn = document.getElementById("sendBtn");
    const clearChatBtn = document.getElementById("clearChatBtn");
    const errorBanner = document.getElementById("chatErrorBanner");
    const suggestedButtons = document.querySelectorAll(".suggested-question-btn");

    if (!chatMessages || !chatForm || !questionInput) {
        return;
    }

    function formatTime(isoString) {
        const date = isoString ? new Date(isoString) : new Date();
        return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }

    function showError(message) {
        if (!errorBanner) return;
        errorBanner.textContent = message;
        errorBanner.classList.remove("d-none");
    }

    function hideError() {
        if (!errorBanner) return;
        errorBanner.classList.add("d-none");
        errorBanner.textContent = "";
    }

    function loadHistory() {
        try {
            const raw = sessionStorage.getItem(STORAGE_KEY);
            if (!raw) return [];
            const parsed = JSON.parse(raw);
            return Array.isArray(parsed) ? parsed : [];
        } catch (_err) {
            return [];
        }
    }

    function saveHistory(messages) {
        try {
            sessionStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
        } catch (_err) {
            // Ignore storage quota issues gracefully.
        }
    }

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function createMessageElement(entry) {
        const row = document.createElement("div");
        row.className = `chat-row ${entry.sender === "user" ? "user" : "bot"}`;

        const bubble = document.createElement("div");
        bubble.className = `chat-bubble ${entry.sender === "user" ? "user" : "bot"}`;
        if (entry.isError) {
            bubble.classList.add("error");
        }

        const textEl = document.createElement("div");
        textEl.textContent = entry.text;
        bubble.appendChild(textEl);

        const meta = document.createElement("div");
        meta.className = "chat-meta";

        if (entry.sender === "bot" && entry.category) {
            const badge = document.createElement("span");
            badge.className = "badge bg-primary-subtle text-primary-emphasis border border-primary-subtle";
            badge.textContent = entry.category;
            meta.appendChild(badge);
        }

        const timeSpan = document.createElement("span");
        timeSpan.textContent = formatTime(entry.timestamp);
        meta.appendChild(timeSpan);

        bubble.appendChild(meta);
        row.appendChild(bubble);
        return row;
    }

    function renderAllMessages() {
        chatMessages.innerHTML = "";
        const history = loadHistory();

        if (history.length === 0) {
            const welcomeEntry = {
                sender: "bot",
                text: WELCOME_TEXT,
                category: "Welcome",
                timestamp: new Date().toISOString(),
            };
            chatMessages.appendChild(createMessageElement(welcomeEntry));
            scrollToBottom();
            return;
        }

        for (const entry of history) {
            chatMessages.appendChild(createMessageElement(entry));
        }
        scrollToBottom();
    }

    function appendMessage(entry) {
        const history = loadHistory();
        if (history.length === 0) {
            history.push({
                sender: "bot",
                text: WELCOME_TEXT,
                category: "Welcome",
                timestamp: new Date().toISOString(),
            });
        }
        history.push(entry);
        saveHistory(history);
        chatMessages.appendChild(createMessageElement(entry));
        scrollToBottom();
    }

    function showTypingIndicator() {
        const row = document.createElement("div");
        row.className = "chat-row bot";
        row.id = "typingIndicatorRow";

        const bubble = document.createElement("div");
        bubble.className = "chat-bubble bot";

        const dots = document.createElement("div");
        dots.className = "typing-dots";
        dots.innerHTML = "<span></span><span></span><span></span>";
        bubble.appendChild(dots);

        row.appendChild(bubble);
        chatMessages.appendChild(row);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById("typingIndicatorRow");
        if (indicator) {
            indicator.remove();
        }
    }

    async function sendQuestion(questionText) {
        const trimmed = (questionText || "").trim();
        if (!trimmed) {
            showError("Please type a question before sending.");
            questionInput.focus();
            return;
        }

        hideError();
        appendMessage({
            sender: "user",
            text: trimmed,
            timestamp: new Date().toISOString(),
        });

        questionInput.value = "";
        questionInput.disabled = true;
        sendBtn.disabled = true;
        showTypingIndicator();

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ question: trimmed }),
            });

            const data = await response.json().catch(() => ({}));
            removeTypingIndicator();

            if (!response.ok || !data.success) {
                const errMsg =
                    data.error ||
                    "Unable to process your question right now. Please try again later.";
                appendMessage({
                    sender: "bot",
                    text: errMsg,
                    isError: true,
                    timestamp: new Date().toISOString(),
                });
                return;
            }

            appendMessage({
                sender: "bot",
                text: data.answer,
                category: data.matched ? data.matched_category : "Unmatched",
                similarity: data.similarity_score,
                timestamp: new Date().toISOString(),
            });
        } catch (_err) {
            removeTypingIndicator();
            showError("Network error: Could not connect to the chatbot server.");
            appendMessage({
                sender: "bot",
                text: "Connection error. Please verify the Flask server is running and try again.",
                isError: true,
                timestamp: new Date().toISOString(),
            });
        } finally {
            questionInput.disabled = false;
            sendBtn.disabled = false;
            questionInput.focus();
        }
    }

    chatForm.addEventListener("submit", function (event) {
        event.preventDefault();
        sendQuestion(questionInput.value);
    });

    questionInput.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendQuestion(questionInput.value);
        }
    });

    suggestedButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
            const q = btn.getAttribute("data-question") || btn.textContent;
            sendQuestion(q);
        });
    });

    if (clearChatBtn) {
        clearChatBtn.addEventListener("click", function () {
            sessionStorage.removeItem(STORAGE_KEY);
            hideError();
            renderAllMessages();
            questionInput.focus();
        });
    }

    renderAllMessages();
})();
