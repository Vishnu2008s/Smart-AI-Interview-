// --- INTERVIEW LOGIC ---
const chatBox = document.getElementById('chat-box');

if (chatBox) {
    let currentQuestionData = null;
    let TIME_LIMIT = 300;
    let timeRemaining = TIME_LIMIT;
    let timerInterval = null;
    let questionStartTime = 0;
    
    // Elements
    const qNumElem = document.getElementById('current-q-num');
    const inputElem = document.getElementById('answer-input');
    const timerElem = document.getElementById('timer');
    const progressElem = document.getElementById('progress-bar');
    const difficultyBadge = document.getElementById('difficulty-badge');
    
    const standardZone = document.getElementById('standard-input-zone');
    const voiceOnlyZone = document.getElementById('voice-only-zone');
    const voiceBtn = document.getElementById('voice-btn');
    const voiceOnlyBtn = document.getElementById('voice-only-btn');
    const submitVoiceBtn = document.getElementById('submit-voice-btn');
    const nextBtn = document.getElementById('next-btn');
    const voiceStatusText = document.getElementById('voice-status-text');
    const audioWaves = document.getElementById('audio-waves');
    
    // Voice API Setup
    let isRecording = false;
    let recognition = null;
    let activeInputTime = 0;
    let inputStart = null;
    let introTranscriptBuffer = "";
    
    if ('webkitSpeechRecognition' in window) {
        recognition = new webkitSpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        
        recognition.onresult = function(event) {
            let finalTranscript = '';
            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    finalTranscript += event.results[i][0].transcript + ' ';
                }
            }
            if (finalTranscript !== '') {
                if (currentQuestionData && currentQuestionData.is_intro) {
                    introTranscriptBuffer += finalTranscript;
                    const introTranscriptElem = document.getElementById('intro-transcript');
                    if (introTranscriptElem) introTranscriptElem.innerText = introTranscriptBuffer;
                    voiceStatusText.innerText = "Listening... " + introTranscriptBuffer.substring(0, 30) + "...";
                } else {
                    const currentVal = inputElem.value;
                    inputElem.value = currentVal + (currentVal.endsWith(' ') || currentVal === '' ? '' : ' ') + finalTranscript;
                }
            }
        };

        recognition.onend = function() {
            if (isRecording) {
                recognition.start(); // Auto-restart if still toggled
            }
        };
    } else {
        voiceBtn.style.display = 'none';
        console.log("Speech Recognition API not supported.");
    }
    
    function addChatBubble(sender, text) {
        const bubbleWrap = document.createElement('div');
        bubbleWrap.className = `chat-wrapper ${sender}`;
        
        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${sender}`;
        bubble.innerHTML = text;
        
        bubbleWrap.appendChild(bubble);
        chatBox.appendChild(bubbleWrap);
        chatBox.scrollTop = chatBox.scrollHeight;
        return bubble;
    }
    
    function showTyping() {
        const bubbleWrap = document.createElement('div');
        bubbleWrap.className = `chat-wrapper interviewer typing-indicator-wrap`;
        
        const bubble = document.createElement('div');
        bubble.className = `chat-bubble interviewer typing-indicator`;
        bubble.innerHTML = '<span class="dot"></span><span class="dot"></span><span class="dot"></span>';
        
        bubbleWrap.appendChild(bubble);
        chatBox.appendChild(bubbleWrap);
        chatBox.scrollTop = chatBox.scrollHeight;
        return bubbleWrap;
    }

    function fetchNextQuestion() {
        // Disable inputs while fetching
        standardZone.style.pointerEvents = 'none';
        voiceOnlyZone.style.pointerEvents = 'none';
        introTranscriptBuffer = "";
        const introTranscriptElem = document.getElementById('intro-transcript');
        if (introTranscriptElem) introTranscriptElem.innerText = "";
        
        const typingBlock = showTyping();
        
        fetch('/get_next_question')
            .then(res => res.json())
            .then(data => {
                setTimeout(() => {
                    typingBlock.remove();
                    
                    if (data.finished) {
                        finishInterview();
                        return;
                    }
                    
                    currentQuestionData = data;
                    qNumElem.innerText = data.question_number;
                    
                    // Update progress
                    const progress = ((data.question_number - 1) / totalQuestions) * 100;
                    progressElem.style.width = `${progress}%`;
                    
                    if (data.difficulty_msg) {
                        difficultyBadge.innerText = data.difficulty_msg;
                        difficultyBadge.style.opacity = 1;
                        setTimeout(() => difficultyBadge.style.opacity = 0, 3000);
                    }
                    
                    addChatBubble('interviewer', data.question);
                    
                    // Setup UI based on Intro rules
                    if (data.is_intro) {
                        standardZone.style.display = 'none';
                        voiceOnlyZone.style.display = 'flex';
                        voiceStatusText.innerText = "Click to Start Introduction";
                        submitVoiceBtn.style.display = 'none';
                    } else {
                        voiceOnlyZone.style.display = 'none';
                        standardZone.style.display = 'block';
                        inputElem.value = '';
                        inputElem.focus();
                    }
                    
                    standardZone.style.pointerEvents = 'auto';
                    voiceOnlyZone.style.pointerEvents = 'auto';
                    
                    questionStartTime = Date.now();
                    activeInputTime = 0;
                    resetTimer();
                    
                    if (data.question_number === totalQuestions) {
                        nextBtn.innerHTML = '<i class="fas fa-check"></i>';
                        nextBtn.title = "Finish Interview";
                    }
                    
                }, 1800); // Simulate realistic typing delay
            })
            .catch(err => console.error(err));
    }

    function resetTimer() {
        clearInterval(timerInterval);
        timeRemaining = TIME_LIMIT;
        updateTimerDisplay();
        
        timerInterval = setInterval(() => {
            timeRemaining--;
            updateTimerDisplay();
            
            if (timeRemaining <= 0) {
                clearInterval(timerInterval);
                nextQuestion(); // Auto advance if time runs out
            }
        }, 1000);
    }

    function updateTimerDisplay() {
        const mins = Math.floor(timeRemaining / 60);
        const secs = timeRemaining % 60;
        timerElem.innerText = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }

    window.nextQuestion = function() {
        if (!currentQuestionData) return;
        
        let ansText = "";
        
        if (currentQuestionData.is_intro) {
            ansText = introTranscriptBuffer.trim();
            if (ansText === '') {
                alert("Please click the microphone and dictate your introduction.");
                return;
            }
        } else {
            ansText = inputElem.value.trim();
            if (ansText === '') {
                alert("Please provide an answer.");
                return;
            }
        }
        
        clearInterval(timerInterval);
        if (isRecording) {
            toggleRecording(); // Will properly append activeInputTime
        }
        
        let timeTaken = (Date.now() - questionStartTime) / 1000;
        if (currentQuestionData.is_intro && activeInputTime > 0) {
            timeTaken = activeInputTime; // More accurate bounds for intro speech rate
        }
        
        addChatBubble('user', ansText);
        
        if (currentQuestionData.is_intro) {
            voiceOnlyZone.style.pointerEvents = 'none';
        } else {
            inputElem.value = '';
            standardZone.style.pointerEvents = 'none';
        }
        
        const postData = {
            answer: ansText,
            time_taken: timeTaken,
            question: currentQuestionData.question,
            is_intro: currentQuestionData.is_intro
        };
        
        fetch('/submit_single_answer', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(postData)
        }).then(res => res.json())
          .then(data => {
              if (data.success) {
                  fetchNextQuestion();
              }
          });
    }

    window.toggleRecording = function() {
        if (!recognition) return;
        
        isRecording = !isRecording;
        
        const isIntro = currentQuestionData && currentQuestionData.is_intro;
        
        if (isRecording) {
            recognition.start();
            inputStart = Date.now();
            
            if (isIntro) {
                voiceOnlyBtn.classList.add('recording-active');
                audioWaves.style.display = 'flex';
                voiceStatusText.innerText = "Listening...";
                submitVoiceBtn.style.display = 'block';
            } else {
                voiceBtn.classList.add('recording-active');
            }
        } else {
            recognition.stop();
            if (inputStart) {
                activeInputTime += (Date.now() - inputStart) / 1000;
                inputStart = null;
            }
            
            if (isIntro) {
                voiceOnlyBtn.classList.remove('recording-active');
                audioWaves.style.display = 'none';
                if (introTranscriptBuffer.trim().length > 0) {
                    voiceStatusText.innerText = "Done Speaking. Ready to submit?";
                } else {
                    voiceStatusText.innerText = "Click to Start Introduction";
                }
            } else {
                voiceBtn.classList.remove('recording-active');
            }
        }
    }

    function finishInterview() {
        progressElem.style.width = '100%';
        standardZone.style.display = 'none';
        voiceOnlyZone.style.display = 'none';
        
        addChatBubble('interviewer', "Thank you! Everything looks great. We are calculating your results now...");
        
        // Let user read for a second before redirect
        setTimeout(() => {
            fetch('/finish_interview', { method: 'POST' })
                .then(res => res.json())
                .then(data => {
                    if (data.redirect) {
                        window.location.href = data.redirect;
                    }
                });
        }, 2500);
    }

    // Start Sequence
    setTimeout(fetchNextQuestion, 500);
}
