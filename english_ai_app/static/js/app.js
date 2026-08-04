function startSpeechRecognition() {
    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    const status = document.getElementById("speech-status");
    const answer = document.getElementById("answer");

    if (!SpeechRecognition) {
        status.textContent =
            "このブラウザは音声認識に対応していません。Chromeなどで試してください。";
        return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    status.textContent = "話してください…";
    recognition.start();

    recognition.onresult = function (event) {
        answer.value = event.results[0][0].transcript;
        status.textContent = "音声を入力しました。";
    };

    recognition.onerror = function (event) {
        status.textContent = "音声認識エラー: " + event.error;
    };

    recognition.onend = function () {
        if (status.textContent === "話してください…") {
            status.textContent = "音声入力が終了しました。";
        }
    };
}

function speakQuestionAnswer(text) {
    if (!("speechSynthesis" in window)) {
        alert("このブラウザは音声読み上げに対応していません。");
        return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";
    utterance.rate = 0.82;
    utterance.pitch = 1;

    window.speechSynthesis.speak(utterance);
}
