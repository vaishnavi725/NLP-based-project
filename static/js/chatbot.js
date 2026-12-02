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

    function createTokenContainer(tokens, extraClass) {
        if (!Array.isArray(tokens) || tokens.length === 0) {
            const empty = document.createElement("span");
            empty.className = "text-muted fst-italic";
            empty.textContent = "(none)";
            return empty;
        }
        const wrap = document.createElement("div");
        wrap.className = "nlp-token-list";
        tokens.forEach(function (tok) {
            const chip = document.createElement("span");
            chip.className = extraClass ? `nlp-token-chip ${extraClass}` : "nlp-token-chip";
            chip.textContent = tok;
            wrap.appendChild(chip);
        });
        return wrap;
    }

    function appendAnalysisRow(grid, labelText, valueNodeOrText) {
        const label = document.createElement("div");
        label.className = "nlp-analysis-label";
        label.textContent = labelText;

        const value = document.createElement("div");
        value.className = "nlp-analysis-value";
        if (typeof valueNodeOrText === "string") {
            value.textContent = valueNodeOrText;
        } else {
            value.appendChild(valueNodeOrText);
        }

        grid.appendChild(label);
        grid.appendChild(value);
    }

    function createNlpAnalysisSection(analysis) {
        const details = document.createElement("details");
        details.className = "nlp-analysis-details mt-2";

        const summary = document.createElement("summary");
        summary.className = "nlp-analysis-summary";
        summary.textContent = "NLP Analysis (Pipeline & Top 3 Matches)";
        details.appendChild(summary);

        const body = document.createElement("div");
        body.className = "nlp-analysis-body";

        const grid = document.createElement("div");
        grid.className = "nlp-analysis-grid";

        appendAnalysisRow(grid, "1. Original Question", analysis.original_question || "");
        appendAnalysisRow(
            grid,
            "2. Preprocessed Question",
            analysis.preprocessed_question || "(empty after preprocessing)"
        );
        appendAnalysisRow(
            grid,
            "3. Tokenized Words",
            createTokenContainer(analysis.tokenized_words, "")
        );
        appendAnalysisRow(
            grid,
            "4. Stopwords Removed",
            createTokenContainer(analysis.stopwords_removed, "stopword")
        );
        appendAnalysisRow(
            grid,
            "5. Lemmatized Words",
            createTokenContainer(analysis.lemmatized_words, "")
        );
        appendAnalysisRow(
            grid,
            "6. Matched FAQ Question",
            analysis.matched_faq_question || "None (no FAQ met threshold)"
        );
        appendAnalysisRow(
            grid,
            "7. TF-IDF Status",
            analysis.tfidf_status || "Unknown"
        );
        appendAnalysisRow(
            grid,
            "8. Cosine Similarity",
            Number(analysis.similarity_score || 0).toFixed(4)
        );
        appendAnalysisRow(
            grid,
            "9. Similarity Threshold",
            Number(analysis.similarity_threshold || 0).toFixed(4)
        );

        const decisionWrap = document.createElement("div");
        const isMatched = analysis.matching_decision === "Matched";
        const decisionBadge = document.createElement("span");
        decisionBadge.className = isMatched
            ? "badge bg-success-subtle text-success-emphasis border border-success-subtle"
            : "badge bg-warning-subtle text-warning-emphasis border border-warning-subtle";
        decisionBadge.textContent = isMatched
            ? "Matched (Above Threshold)"
            : "Fallback (No Match)";
        decisionWrap.appendChild(decisionBadge);

        if (!isMatched && analysis.fallback_reason) {
            const reasonEl = document.createElement("div");
            reasonEl.className = "text-muted mt-1";
            reasonEl.textContent = `Reason: ${analysis.fallback_reason}`;
            decisionWrap.appendChild(reasonEl);
        }
        appendAnalysisRow(grid, "10. Final Decision", decisionWrap);

        body.appendChild(grid);

        if (Array.isArray(analysis.top_matches) && analysis.top_matches.length > 0) {
            const tableTitle = document.createElement("div");
            tableTitle.className = "fw-semibold text-primary mt-3 mb-1";
            tableTitle.textContent = "Top 3 Matching FAQ Questions";
            body.appendChild(tableTitle);

            const tableWrap = document.createElement("div");
            tableWrap.className = "table-responsive";

            const table = document.createElement("table");
            table.className = "table table-sm table-bordered bg-white mb-0";

            const thead = document.createElement("thead");
            thead.className = "table-light";
            thead.innerHTML =
                "<tr><th>#</th><th>FAQ Question</th><th>Category</th><th>Score</th></tr>";
            table.appendChild(thead);

            const tbody = document.createElement("tbody");
            analysis.top_matches.forEach(function (item) {
                const tr = document.createElement("tr");
                if (item.meets_threshold && item.rank === 1) {
                    tr.className = "table-primary";
                }

                const tdRank = document.createElement("td");
                tdRank.textContent = String(item.rank);

                const tdQuestion = document.createElement("td");
                tdQuestion.textContent = item.question;

                const tdCategory = document.createElement("td");
                tdCategory.textContent = item.category;

                const tdScore = document.createElement("td");
                tdScore.textContent = Number(item.similarity_score || 0).toFixed(4);

                tr.appendChild(tdRank);
                tr.appendChild(tdQuestion);
                tr.appendChild(tdCategory);
                tr.appendChild(tdScore);
                tbody.appendChild(tr);
            });

            table.appendChild(tbody);
            tableWrap.appendChild(table);
            body.appendChild(tableWrap);
        }

        details.appendChild(body);
        return details;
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

        if (entry.sender === "bot" && entry.nlpAnalysis) {
            bubble.appendChild(createNlpAnalysisSection(entry.nlpAnalysis));
        }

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
                nlpAnalysis: data.nlp_analysis || null,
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
