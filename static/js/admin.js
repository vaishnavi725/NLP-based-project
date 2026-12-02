/* Admin Dashboard & FAQ Management Frontend Logic */

(function () {
    function showAlert(containerId, message, type) {
        const el = document.getElementById(containerId);
        if (!el) return;
        el.className = `alert alert-${type} py-2 px-3 small`;
        el.textContent = message;
        el.classList.remove("d-none");
    }

    // --- Dashboard: Live NLP Test Form ---
    const testChatForm = document.getElementById("adminTestChatForm");
    if (testChatForm) {
        const testQuestionInput = document.getElementById("testQuestionInput");
        const testThresholdInput = document.getElementById("testThresholdInput");
        const testResultCard = document.getElementById("adminTestResult");

        testChatForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            const question = (testQuestionInput.value || "").trim();
            const threshold = (testThresholdInput.value || "").trim();

            if (!question) {
                showAlert("dashboardAlert", "Please enter a test question.", "warning");
                return;
            }

            try {
                const response = await fetch("/api/admin/test-chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        question: question,
                        threshold: threshold === "" ? null : parseFloat(threshold),
                    }),
                });
                const data = await response.json();
                if (!response.ok || !data.success) {
                    showAlert("dashboardAlert", data.error || "Test failed.", "danger");
                    return;
                }

                document.getElementById("testMatchedBadge").textContent = data.matched
                    ? "Matched"
                    : "Fallback (Below Threshold)";
                document.getElementById("testMatchedBadge").className = data.matched
                    ? "badge bg-success"
                    : "badge bg-warning text-dark";
                document.getElementById("testCategoryVal").textContent =
                    data.matched_category || "N/A";
                document.getElementById("testScoreVal").textContent =
                    Number(data.similarity_score || 0).toFixed(4);
                document.getElementById("testMatchedQuestionVal").textContent =
                    data.matched_question || "None";
                document.getElementById("testProcessedVal").textContent =
                    data.processed_query || "(empty after preprocessing)";
                document.getElementById("testAnswerVal").textContent = data.answer;
                testResultCard.classList.remove("d-none");
            } catch (_err) {
                showAlert("dashboardAlert", "Network error while testing chatbot.", "danger");
            }
        });
    }

    // --- Dashboard: Refresh NLP Model Button ---
    const refreshModelBtn = document.getElementById("refreshModelBtn");
    if (refreshModelBtn) {
        refreshModelBtn.addEventListener("click", async function () {
            refreshModelBtn.disabled = true;
            try {
                const response = await fetch("/api/admin/refresh-model", {
                    method: "POST",
                });
                const data = await response.json();
                if (response.ok && data.success) {
                    showAlert("dashboardAlert", data.message, "success");
                } else {
                    showAlert("dashboardAlert", data.error || "Refresh failed.", "danger");
                }
            } catch (_err) {
                showAlert("dashboardAlert", "Network error refreshing NLP model.", "danger");
            } finally {
                refreshModelBtn.disabled = false;
            }
        });
    }

    // --- Dashboard: Convert Unanswered Query to FAQ Modal ---
    const quickFaqModalEl = document.getElementById("quickFaqModal");
    if (quickFaqModalEl) {
        const quickFaqModal = new bootstrap.Modal(quickFaqModalEl);
        const quickFaqForm = document.getElementById("quickFaqForm");

        document.querySelectorAll(".convert-unanswered-btn").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.getElementById("quickFaqQuestion").value =
                    btn.getAttribute("data-question") || "";
                document.getElementById("quickFaqCategory").value = "";
                document.getElementById("quickFaqAnswer").value = "";
                quickFaqModal.show();
            });
        });

        quickFaqForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            const payload = {
                question: document.getElementById("quickFaqQuestion").value.trim(),
                category: document.getElementById("quickFaqCategory").value.trim(),
                answer: document.getElementById("quickFaqAnswer").value.trim(),
            };

            try {
                const response = await fetch("/api/admin/faqs", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });
                const data = await response.json();
                if (!response.ok || !data.success) {
                    showAlert("quickFaqError", data.error || "Could not add FAQ.", "danger");
                    return;
                }
                quickFaqModal.hide();
                showAlert("dashboardAlert", data.message, "success");
                setTimeout(() => window.location.reload(), 600);
            } catch (_err) {
                showAlert("quickFaqError", "Network error while saving FAQ.", "danger");
            }
        });
    }

    // --- Manage FAQs Page: Add / Edit / Delete ---
    const addFaqForm = document.getElementById("addFaqForm");
    const editFaqForm = document.getElementById("editFaqForm");
    const confirmDeleteBtn = document.getElementById("confirmDeleteBtn");

    if (addFaqForm) {
        const addModal = new bootstrap.Modal(document.getElementById("addFaqModal"));
        addFaqForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            const payload = {
                question: document.getElementById("addQuestion").value.trim(),
                category: document.getElementById("addCategory").value.trim(),
                answer: document.getElementById("addAnswer").value.trim(),
            };
            try {
                const response = await fetch("/api/admin/faqs", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });
                const data = await response.json();
                if (!response.ok || !data.success) {
                    showAlert("addFaqError", data.error || "Failed to create FAQ.", "danger");
                    return;
                }
                addModal.hide();
                window.location.reload();
            } catch (_err) {
                showAlert("addFaqError", "Network error creating FAQ.", "danger");
            }
        });
    }

    if (editFaqForm) {
        const editModal = new bootstrap.Modal(document.getElementById("editFaqModal"));

        document.querySelectorAll(".edit-faq-btn").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.getElementById("editFaqId").value = btn.getAttribute("data-id");
                document.getElementById("editQuestion").value = btn.getAttribute("data-question");
                document.getElementById("editCategory").value = btn.getAttribute("data-category");
                document.getElementById("editAnswer").value = btn.getAttribute("data-answer");
                const errBox = document.getElementById("editFaqError");
                if (errBox) errBox.classList.add("d-none");
                editModal.show();
            });
        });

        editFaqForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            const faqId = document.getElementById("editFaqId").value;
            const payload = {
                question: document.getElementById("editQuestion").value.trim(),
                category: document.getElementById("editCategory").value.trim(),
                answer: document.getElementById("editAnswer").value.trim(),
            };
            try {
                const response = await fetch(`/api/admin/faqs/${faqId}`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });
                const data = await response.json();
                if (!response.ok || !data.success) {
                    showAlert("editFaqError", data.error || "Failed to update FAQ.", "danger");
                    return;
                }
                editModal.hide();
                window.location.reload();
            } catch (_err) {
                showAlert("editFaqError", "Network error updating FAQ.", "danger");
            }
        });
    }

    if (confirmDeleteBtn) {
        const deleteModal = new bootstrap.Modal(document.getElementById("deleteFaqModal"));
        let pendingDeleteId = null;

        document.querySelectorAll(".delete-faq-btn").forEach(function (btn) {
            btn.addEventListener("click", function () {
                pendingDeleteId = btn.getAttribute("data-id");
                document.getElementById("deleteFaqQuestionPreview").textContent =
                    btn.getAttribute("data-question") || "";
                deleteModal.show();
            });
        });

        confirmDeleteBtn.addEventListener("click", async function () {
            if (!pendingDeleteId) return;
            try {
                const response = await fetch(`/api/admin/faqs/${pendingDeleteId}`, {
                    method: "DELETE",
                });
                const data = await response.json();
                if (!response.ok || !data.success) {
                    showAlert("manageFaqAlert", data.error || "Delete failed.", "danger");
                    deleteModal.hide();
                    return;
                }
                deleteModal.hide();
                window.location.reload();
            } catch (_err) {
                showAlert("manageFaqAlert", "Network error deleting FAQ.", "danger");
                deleteModal.hide();
            }
        });
    }
})();
