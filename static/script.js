/**
 * LeetCode Interview Prep - Frontend JavaScript
 * Handles dynamic subtopic selection, code editor tab indentation, and clipboard actions.
 */

// Dynamic Subtopics Dropdown based on chosen Topic
function updateSubtopics(selectedSubtopic = null) {
    const topicSelect = document.getElementById("topic");
    const subtopicSelect = document.getElementById("subtopic");

    if (!topicSelect || !subtopicSelect) return;

    const chosenTopic = topicSelect.value;
    subtopicSelect.innerHTML = "";

    const topicsMap = window.TOPICS_MAP || {};
    const subtopics = topicsMap[chosenTopic] || ["General"];

    subtopics.forEach((sub) => {
        const opt = document.createElement("option");
        opt.value = sub;
        opt.textContent = sub;
        if (selectedSubtopic && sub === selectedSubtopic) {
            opt.selected = true;
        }
        subtopicSelect.appendChild(opt);
    });
}

// Toggle collapsible Add Problem card on problems list page
function toggleAddForm() {
    const formCard = document.getElementById("add-form");
    const toggleIcon = document.getElementById("toggle-icon");
    const toggleText = document.getElementById("toggle-text");

    if (!formCard) return;

    if (formCard.style.display === "none") {
        formCard.style.display = "block";
        if (toggleIcon) toggleIcon.textContent = "✕";
        if (toggleText) toggleText.textContent = "Close Form";
        formCard.scrollIntoView({ behavior: "smooth", block: "start" });
    } else {
        formCard.style.display = "none";
        if (toggleIcon) toggleIcon.textContent = "+";
        if (toggleText) toggleText.textContent = "Add New Problem";
    }
}

function openAddForm() {
    const formCard = document.getElementById("add-form");
    if (!formCard) return;
    formCard.style.display = "block";
    const toggleIcon = document.getElementById("toggle-icon");
    const toggleText = document.getElementById("toggle-text");
    if (toggleIcon) toggleIcon.textContent = "✕";
    if (toggleText) toggleText.textContent = "Close Form";
    formCard.scrollIntoView({ behavior: "smooth", block: "start" });
    const leetcodeNoInput = document.getElementById("leetcode_no");
    if (leetcodeNoInput) leetcodeNoInput.focus();
}

// Toggle Add New Submission section on detail page
function toggleAddSubmissionForm() {
    const section = document.getElementById("add-submission-section");
    if (!section) return;

    if (section.classList.contains("hidden-section")) {
        section.classList.remove("hidden-section");
        section.scrollIntoView({ behavior: "smooth", block: "start" });
        const codeInput = document.getElementById("sub-code");
        if (codeInput) codeInput.focus();
    } else {
        section.classList.add("hidden-section");
    }
}

// Copy Code to Clipboard
function copyCode(btn, elementId) {
    const codeElement = document.getElementById(elementId);
    if (!codeElement) return;

    const textToCopy = codeElement.textContent;
    navigator.clipboard.writeText(textToCopy).then(() => {
        const originalHtml = btn.innerHTML;
        btn.innerHTML = '<span>✓</span> Copied!';
        btn.classList.add("btn-primary");
        btn.classList.remove("btn-secondary");

        setTimeout(() => {
            btn.innerHTML = originalHtml;
            btn.classList.remove("btn-primary");
            btn.classList.add("btn-secondary");
        }, 2000);
    }).catch(err => {
        console.error("Failed to copy code: ", err);
    });
}

// Loading indicator on Explain form submit
function handleExplainSubmit(form) {
    const btn = form.querySelector(".explain-btn");
    if (btn) {
        btn.classList.add("btn-loading");
        btn.innerHTML = '<span class="spinner-inline">⏳</span> <span>Analyzing with Coach...</span>';
        btn.style.opacity = "0.75";
        btn.style.cursor = "wait";
    }
}

// Enable 4-space Tab indentation inside code textareas
document.addEventListener("DOMContentLoaded", () => {
    const codeEditors = document.querySelectorAll(".code-editor");

    codeEditors.forEach((textarea) => {
        textarea.addEventListener("keydown", function (e) {
            if (e.key === "Tab") {
                e.preventDefault();
                const start = this.selectionStart;
                const end = this.selectionEnd;
                const tabSpaces = "    "; // 4 spaces

                // Set textarea value to: text before caret + tab + text after caret
                this.value = this.value.substring(0, start) + tabSpaces + this.value.substring(end);

                // Put caret after inserted tab
                this.selectionStart = this.selectionEnd = start + tabSpaces.length;
            }
        });
    });

    // Check if URL has hash #add-form or pre-filled topic parameters
    const urlParams = new URLSearchParams(window.location.search);
    const paramTopic = urlParams.get("topic");
    const paramSubtopic = urlParams.get("subtopic");
    if (paramTopic) {
        const topicSelect = document.getElementById("topic");
        if (topicSelect) {
            topicSelect.value = paramTopic;
            updateSubtopics(paramSubtopic);
        }
    }

    if (window.location.hash === "#add-form" || paramTopic) {
        openAddForm();
    }
});
