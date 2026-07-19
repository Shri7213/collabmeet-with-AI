// =============================
// WebRTC Variables
// =============================

const socket = io();

const room = document.getElementById("roomID").innerText.trim();

let localStream;
let remoteStream;
let peerConnection;

const configuration = {
    iceServers: [
        {
            urls: "stun:stun.l.google.com:19302",
        },
    ],
};

const localVideo = document.getElementById("localVideo");
const remoteVideo = document.getElementById("remoteVideo");

socket.emit("join-room", { room: room });

// =============================
// Camera
// =============================

async function startCamera() {
    if (localStream) return; // already started, don't request it twice

    try {
        localStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: true,
        });
        localVideo.srcObject = localStream;
    } catch (err) {
        console.error("Could not access camera/microphone:", err);
        alert("Camera/microphone access is required to join the call.");
        throw err;
    }
}

// =============================
// Peer connection
// =============================

function createPeer() {
    if (peerConnection) {
        peerConnection.close();
    }

    peerConnection = new RTCPeerConnection(configuration);

    remoteStream = new MediaStream();
    remoteVideo.srcObject = remoteStream;

    localStream.getTracks().forEach((track) => {
        peerConnection.addTrack(track, localStream);
    });

    peerConnection.ontrack = (event) => {
        event.streams[0].getTracks().forEach((track) => {
            remoteStream.addTrack(track);
        });
    };

    peerConnection.onicecandidate = (event) => {
        if (event.candidate) {
            socket.emit("ice-candidate", {
                room: room,
                candidate: event.candidate,
            });
        }
    };
}

// =============================
// Offer / Answer flow
// =============================

async function createOffer() {
    createPeer();

    const offer = await peerConnection.createOffer();
    await peerConnection.setLocalDescription(offer);

    socket.emit("offer", {
        room: room,
        offer: offer,
    });
}

socket.on("offer", async (data) => {
    await startCamera();
    createPeer();

    await peerConnection.setRemoteDescription(new RTCSessionDescription(data.offer));

    const answer = await peerConnection.createAnswer();
    await peerConnection.setLocalDescription(answer);

    socket.emit("answer", {
        room: room,
        answer: answer,
    });
});

socket.on("answer", async (data) => {
    if (!peerConnection) return;
    await peerConnection.setRemoteDescription(new RTCSessionDescription(data.answer));
});

socket.on("ice-candidate", async (data) => {
    if (!peerConnection) return;
    try {
        await peerConnection.addIceCandidate(new RTCIceCandidate(data.candidate));
    } catch (err) {
        console.error("Error adding received ICE candidate:", err);
    }
});

// =============================
// Join button
// =============================

document.getElementById("joinBtn").addEventListener("click", async () => {
    await startCamera();
    await createOffer();
});
