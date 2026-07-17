const recordButton = document.getElementById("recordButton");

const stopButton = document.getElementById("stopButton");

const statusText = document.getElementById("statusText");

const userAudio = document.getElementById("userAudio");

const aiAudio = document.getElementById("aiAudio");

const logs = document.getElementById("logs");

let mediaRecorder;

let audioChunks = [];

recordButton.onclick = async () => {

    const stream = await navigator.mediaDevices.getUserMedia({

        audio:true

    });

    mediaRecorder = new MediaRecorder(stream);

    audioChunks = [];

    mediaRecorder.ondataavailable = event=>{

        audioChunks.push(event.data);

    };

    mediaRecorder.onstop = async ()=>{

    const blob = new Blob(audioChunks,{
        type:"audio/webm"
    });

    userAudio.src = URL.createObjectURL(blob);

    statusText.innerText = "Uploading...";

    const formData = new FormData();

    formData.append(
        "file",
        blob,
        "input.webm"
    );

    const response = await fetch("/upload",{

        method:"POST",

        body:formData

    });

    const result = await response.json();

if (result.success) {
        statusText.innerText = "Whisper Complete. Thinking...";
        
        // ─── NEW: Add User text to the chat log ───
        logs.innerHTML += `<div class="msg user-msg"><strong>You:</strong> ${result.transcript}</div>`;

        try {
            const aiResponse = await fetch("/respond", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: result.transcript })
            });

            // ─── NEW: Parse the JSON response ───
            const aiData = await aiResponse.json();

            if (aiData.success) {
                // Point the audio player to the URL provided by the server
                aiAudio.src = aiData.audio_url;
                aiAudio.play();
                
                // ─── NEW: Add AI text to the chat log ───
                logs.innerHTML += `<div class="msg ai-msg"><strong>AI:</strong> ${aiData.answer}</div>`;
                
                // Auto-scroll to the bottom of the chat
                logs.scrollTop = logs.scrollHeight;
                
                statusText.innerText = "Speaking...";
                
                aiAudio.onended = () => {
                    statusText.innerText = "Ready";
                };
            } else {
                statusText.innerText = "Error: " + aiData.error;
            }
        } catch (err) {
            statusText.innerText = "Network Error during AI response.";
        }

    } else {
        statusText.innerText = "Error";
        logs.innerHTML += `<div class="msg error-msg"><strong>Error:</strong> ${result.error}</div>`;
    }
};

    mediaRecorder.start();

    recordButton.disabled = true;

    stopButton.disabled = false;

    statusText.innerText = "Recording...";
};

stopButton.onclick = ()=>{

    mediaRecorder.stop();

    stopButton.disabled = true;

    recordButton.disabled = false;

};