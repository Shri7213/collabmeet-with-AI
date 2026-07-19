// =============================
// In-call controls
// Relies on `localStream` and `peerConnection`, which are declared as
// top-level `let`/`const` in webrtc.js. Since neither file uses ES modules,
// both share the same global scope in the browser - webrtc.js must be
// loaded before this file (see meeting.html).
// =============================

const toggleCameraBtn = document.getElementById("toggleCamera");
const micBtn = document.getElementById("micBtn");
const endCallBtn = document.getElementById("endCall");

let cameraOn = true;
let micOn = true;

toggleCameraBtn.addEventListener("click", () => {
    if (!localStream) return;

    cameraOn = !cameraOn;
    localStream.getVideoTracks().forEach((track) => {
        track.enabled = cameraOn;
    });

    toggleCameraBtn.textContent = cameraOn ? "📷 Camera OFF" : "📷 Camera ON";
});

micBtn.addEventListener("click", () => {
    if (!localStream) return;

    micOn = !micOn;
    localStream.getAudioTracks().forEach((track) => {
        track.enabled = micOn;
    });

    micBtn.textContent = micOn ? "🎤 Mute" : "🎤 Unmute";
});

endCallBtn.addEventListener("click", () => {
    if (localStream) {
        localStream.getTracks().forEach((track) => track.stop());
    }
    if (peerConnection) {
        peerConnection.close();
    }
    if (typeof socket !== "undefined") {
        socket.disconnect();
    }

    window.location.href = "/";
});
