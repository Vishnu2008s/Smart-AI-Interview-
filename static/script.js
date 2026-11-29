/* ==========================================================================
   ADAPTIVE AI INTERVIEW & PERFORMANCE ANALYZER - CLIENT SCRIPT
   ========================================================================== */

let currentTimer = null;
let timerSeconds = 300; // 5 minutes per question
let currentQuestionData = null;
let recognition = null;
let isRecording = false;

document.addEventListener("DOMContentLoaded", function() {
    // Word counter listener
    const answerInput = document.getElementById("answerInput");
    if (answerInput) {
        answerInput.addEventListener("input", updateWordCount);
    }

    // Initialize Web Speech API if supported
    initSpeechRecognition();

    // If on interview page, fetch the first question automatically
    if (document.getElementById("chatFeed")) {
        fetchNextQuestion();
    }
});

/* --- SPEECH RECOGNITION (WEB SPEECH API) --- */
function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = 'en-US';

        recognition.onresult = function(event) {
            let transcript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }
            const answerInput = document.getElementById("answerInput");
            if (answerInput) {
                answerInput.value = transcript;
                updateWordCount();
            }
        };

        recognition.onerror = function(event) {
            console.warn("Speech recognition error:", event.error);
            stopRecording();
        };

        recognition.onend = function() {
            if (isRecording) {
                stopRecording();
            }
        };
    } else {
        const micBtn = document.getElementById("micBtn");
        if (micBtn) {
            micBtn.style.opacity = "0.5";
            micBtn.title = "Speech Recognition not supported in this browser. Please type your answer.";
        }
    }
}

function toggleSpeechRecognition() {
    if (!recognition) {
        alert("Web Speech API is not supported in your browser. Please use Chrome, Edge, or Safari, or type your answer.");
        return;
    }

    if (isRecording) {
        stopRecording();
    } else {
        startRecording();
    }
}

function startRecording() {
    try {
        recognition.start();
        isRecording = true;
        const micBtn = document.getElementById("micBtn");
        const micLabel = document.getElementById("micLabel");
        const speechStatus = document.getElementById("speechStatus");

        if (micBtn) micBtn.classList.add("recording");
        if (micLabel) micLabel.innerText = "Stop Recording";
        if (speechStatus) speechStatus.style.display = "flex";
    } catch (e) {
        console.error("Error starting speech recognition:", e);
    }
}

function stopRecording() {
    if (recognition && isRecording) {
        recognition.stop();
    }
    isRecording = false;
    const micBtn = document.getElementById("micBtn");
    const micLabel = document.getElementById("micLabel");
    const speechStatus = document.getElementById("speechStatus");

    if (micBtn) micBtn.classList.remove("recording");
    if (micLabel) micLabel.innerText = "Voice Record (Speech-to-Text)";
    if (speechStatus) speechStatus.style.display = "none";
}

/* --- WORD COUNTER --- */
function updateWordCount() {
    const text = document.getElementById("answerInput").value.trim();
    const count = text ? text.split(/\s+/).length : 0;
    const wordCountEl = document.getElementById("wordCount");
    if (wordCountEl) {
        wordCountEl.innerText = count;
    }
}

/* --- COUNTDOWN TIMER --- */
function startTimer() {
    clearInterval(currentTimer);
    timerSeconds = 300; // 5 minutes
    updateTimerDisplay();

    currentTimer = setInterval(function() {
        timerSeconds--;
        updateTimerDisplay();

        if (timerSeconds <= 0) {
            clearInterval(currentTimer);
            alert("⏰ 5-Minute Timer expired for this question! Auto-submitting your response now...");
            submitAnswer();
        }
    }, 1000);
}

function updateTimerDisplay() {
    const timerText = document.getElementById("timerText");
    if (timerText) {
        const mins = Math.floor(timerSeconds / 60);
        const secs = timerSeconds % 60;
        timerText.innerText = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
}

/* --- FETCH & DISPLAY NEXT QUESTION --- */
function fetchNextQuestion() {
    stopRecording();
    const answerInput = document.getElementById("answerInput");
    if (answerInput) answerInput.value = "";
    updateWordCount();

    fetch('/get_next_question')
        .then(response => response.json())
        .then(data => {
            if (data.finished) {
                finishInterviewSession();
                return;
            }

            currentQuestionData = data;
            
            // Update Badges & Step Counter
            document.getElementById("stepText").innerText = `Question ${data.step_number} of ${data.total_steps}`;
            const pct = (data.step_number / data.total_steps) * 100;
            document.getElementById("stepProgress").style.width = `${pct}%`;

            document.getElementById("difficultyBadge").innerText = data.difficulty_badge;
            document.getElementById("categoryBadge").innerText = `Category: ${data.category}`;

            // Follow-up indicator
            const followUpAlert = document.getElementById("followUpAlert");
            if (data.follow_up_note) {
                document.getElementById("followUpText").innerText = data.follow_up_note;
                followUpAlert.style.display = "block";
            } else {
                followUpAlert.style.display = "none";
            }

            // Show typing indicator in chat
            appendTypingIndicator();

            setTimeout(() => {
                removeTypingIndicator();
                appendAiMessage(data.question);
                startTimer();
            }, 800);
        })
        .catch(err => {
            console.error("Error fetching next question:", err);
        });
}

/* --- CHAT FEED UI HELPERS --- */
function appendAiMessage(text) {
    const chatFeed = document.getElementById("chatFeed");
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble ai";
    bubble.innerHTML = `
        <div class="avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="bubble-content">${text}</div>
    `;
    chatFeed.appendChild(bubble);
    scrollChatToBottom();
}

function appendUserMessage(text) {
    const chatFeed = document.getElementById("chatFeed");
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble user";
    bubble.innerHTML = `
        <div class="avatar"><i class="fa-solid fa-user"></i></div>
        <div class="bubble-content">${text || "<em>(No answer provided)</em>"}</div>
    `;
    chatFeed.appendChild(bubble);
    scrollChatToBottom();
}

function appendTypingIndicator() {
    const chatFeed = document.getElementById("chatFeed");
    const indicator = document.createElement("div");
    indicator.className = "chat-bubble ai";
    indicator.id = "typingIndicator";
    indicator.innerHTML = `
        <div class="avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="bubble-content typing-indicator">
            <span></span><span></span><span></span>
        </div>
    `;
    chatFeed.appendChild(indicator);
    scrollChatToBottom();
}

function removeTypingIndicator() {
    const indicator = document.getElementById("typingIndicator");
    if (indicator) {
        indicator.remove();
    }
}

function scrollChatToBottom() {
    const chatViewport = document.getElementById("chatViewport");
    if (chatViewport) {
        chatViewport.scrollTop = chatViewport.scrollHeight;
    }
}

/* --- SUBMIT SINGLE ANSWER --- */
function submitAnswer() {
    clearInterval(currentTimer);
    stopRecording();

    const answerInput = document.getElementById("answerInput");
    const answerText = answerInput ? answerInput.value.trim() : "";
    const submitBtn = document.getElementById("submitBtn");

    if (submitBtn) submitBtn.disabled = true;

    // Show user message in chat
    appendUserMessage(answerText);

    const timeTaken = 300 - timerSeconds;

    fetch('/submit_single_answer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            question: currentQuestionData ? currentQuestionData.question : "",
            answer: answerText,
            is_intro: currentQuestionData ? currentQuestionData.is_intro : false,
            time_taken: timeTaken
        })
    })
    .then(res => res.json())
    .then(data => {
        if (submitBtn) submitBtn.disabled = false;
        fetchNextQuestion();
    })
    .catch(err => {
        console.error("Error submitting answer:", err);
        if (submitBtn) submitBtn.disabled = false;
    });
}

/* --- FINISH INTERVIEW SESSION --- */
function finishInterviewSession() {
    clearInterval(currentTimer);
    const finishModal = document.getElementById("finishModal");
    if (finishModal) finishModal.style.display = "flex";

    fetch('/finish_interview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success && data.redirect) {
            window.location.href = data.redirect;
        } else {
            window.location.href = '/result';
        }
    })
    .catch(err => {
        console.error("Error finishing interview:", err);
        window.location.href = '/result';
    });
}
