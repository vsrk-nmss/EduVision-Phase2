
// =====================================
// EduStream - Live Classroom
// Jitsi + PostgreSQL Attendance
// + Low-Bandwidth Mode + Slides
// =====================================

const liveStatus = document.getElementById("liveStatus");
const participantCount = document.getElementById("participantCount");
const participantList = document.getElementById("participantList");
const handQueue = document.getElementById("handQueue");
const chatMessages = document.getElementById("chatMessages");

let jitsiApi = null;
let isMuted = false;
let isCameraOff = false;
let isHandRaised = false;

// =====================================
// LOW-BANDWIDTH MODE
// =====================================

let lowBandwidthMode = false;
let poorConnectionCount = 0;
let goodConnectionCount = 0;
let cameraWasOnBeforeFallback = false;

const POOR_QUALITY_THRESHOLD = 30;
const GOOD_QUALITY_THRESHOLD = 70;
const REQUIRED_POOR_READINGS = 3;
const REQUIRED_GOOD_READINGS = 3;

function enableLowBandwidthMode() {
    if (lowBandwidthMode || !jitsiApi) return;

    lowBandwidthMode = true;
    cameraWasOnBeforeFallback = !isCameraOff;

    if (cameraWasOnBeforeFallback) {
        jitsiApi.executeCommand("toggleVideo");
    }

    const slidesPanel = document.getElementById("slidesPanel");
    const slidesStatus = document.getElementById("slidesStatus");
    const status = document.getElementById("bandwidthStatus");

    if (slidesPanel) slidesPanel.hidden = false;

    if (slidesStatus) {
        slidesStatus.textContent = "Low-bandwidth presentation mode";
    }

    if (status) {
        status.textContent =
            "Low-bandwidth mode ON: Camera disabled. Audio and slides available.";
    }

    console.log("Low-bandwidth mode enabled");
}

function disableLowBandwidthMode() {
    if (!lowBandwidthMode || !jitsiApi) return;

    lowBandwidthMode = false;

    if (cameraWasOnBeforeFallback && isCameraOff) {
        jitsiApi.executeCommand("toggleVideo");
    }

    cameraWasOnBeforeFallback = false;

    const slidesPanel = document.getElementById("slidesPanel");
    const slidesStatus = document.getElementById("slidesStatus");
    const status = document.getElementById("bandwidthStatus");

    if (slidesPanel) slidesPanel.hidden = true;

    if (slidesStatus) {
        slidesStatus.textContent = "Waiting for slides";
    }

    if (status) {
        status.textContent = "Normal connection mode restored.";
    }

    console.log("Low-bandwidth mode disabled");
}

function handleConnectionQuality(quality) {
    if (typeof quality !== "number") return;

    const status = document.getElementById("networkStatus");

    if (status) {
        status.textContent = "Connection quality: " + quality + "%";
    }

    if (quality <= POOR_QUALITY_THRESHOLD) {
        poorConnectionCount++;
        goodConnectionCount = 0;

        if (poorConnectionCount >= REQUIRED_POOR_READINGS) {
            enableLowBandwidthMode();
        }
    } else if (quality >= GOOD_QUALITY_THRESHOLD) {
        goodConnectionCount++;
        poorConnectionCount = 0;

        if (goodConnectionCount >= REQUIRED_GOOD_READINGS) {
            disableLowBandwidthMode();
        }
    } else {
        poorConnectionCount = 0;
        goodConnectionCount = 0;
    }
}

// =====================================
// ATTENDANCE TRACKING
// =====================================

let attendanceId = null;
let attendanceClosed = false;
let attendanceLeavePromise = null;

// =====================================
// MEETING DETAILS
// =====================================

const ROOM_NAME = "EduStream-R1-Classroom-Demo";
const PARTICIPANT_NAME = "EduStream Student";

// =====================================
// UNIQUE PARTICIPANT ID
// =====================================

let participantId = sessionStorage.getItem("edustream_participant_id");

if (!participantId) {
    const uniqueId = (
        window.crypto &&
        typeof window.crypto.randomUUID === "function"
    )
        ? window.crypto.randomUUID()
        : Date.now().toString(36) + "-" +
          Math.random().toString(36).substring(2, 12);

    participantId = "student-" + uniqueId;

    sessionStorage.setItem("edustream_participant_id", participantId);
}

const participants = new Map();
const raisedHands = new Map();

// =====================================
// POSTGRESQL ATTENDANCE - JOIN
// =====================================

async function recordAttendanceJoin(displayName) {
    try {
        const response = await fetch("/api/classroom/attendance/join", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                participant_id: participantId,
                participant_name: displayName || PARTICIPANT_NAME,
                room_name: ROOM_NAME
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Attendance join failed");
        }

        attendanceId = result.attendance_id;
        attendanceClosed = false;

        console.log("Attendance JOIN recorded:", result);

    } catch (error) {
        console.error("Attendance JOIN error:", error);
        liveStatus.textContent = "● Connected - Attendance sync issue";
    }
}

// =====================================
// POSTGRESQL ATTENDANCE - LEAVE
// =====================================

async function recordAttendanceLeave() {
    if (attendanceClosed || !attendanceId) {
        return;
    }

    if (attendanceLeavePromise) {
        return attendanceLeavePromise;
    }

    attendanceLeavePromise = (async () => {
        try {
            const response = await fetch("/api/classroom/attendance/leave", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    attendance_id: attendanceId
                })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Attendance leave failed");
            }

            attendanceClosed = true;
            console.log("Attendance LEAVE recorded:", result);

        } catch (error) {
            console.error("Attendance LEAVE error:", error);
        }
    })();

    return attendanceLeavePromise;
}

// =====================================
// START JITSI MEETING
// =====================================

function startMeeting() {
    if (typeof JitsiMeetExternalAPI === "undefined") {
        liveStatus.textContent = "● Meeting service unavailable";
        console.error("Jitsi External API script did not load.");
        return;
    }

    const container = document.getElementById("jitsi-container");

    if (!container) {
        liveStatus.textContent = "● Meeting container unavailable";
        return;
    }

    try {
        jitsiApi = new JitsiMeetExternalAPI("meet.jit.si", {
            roomName: ROOM_NAME,
            parentNode: container,
            width: "100%",
            height: "100%",

            configOverwrite: {
                prejoinPageEnabled: false,
                startWithAudioMuted: false,
                startWithVideoMuted: false
            },

            interfaceConfigOverwrite: {
                SHOW_JITSI_WATERMARK: false,
                SHOW_BRAND_WATERMARK: false,
                MOBILE_APP_PROMO: false
            },

            userInfo: {
                displayName: PARTICIPANT_NAME
            }
        });

        // Meeting joined
        jitsiApi.addEventListener("videoConferenceJoined", async event => {
            liveStatus.textContent = "● Connected";
            liveStatus.style.color = "#8df0b0";

            participants.set(
                event.id,
                event.displayName || PARTICIPANT_NAME
            );

            updateParticipants();

            await recordAttendanceJoin(
                event.displayName || PARTICIPANT_NAME
            );
        });

        // Meeting left
        jitsiApi.addEventListener("videoConferenceLeft", async () => {
            liveStatus.textContent = "● Disconnected";
            await recordAttendanceLeave();
        });

        // Participant joined
        jitsiApi.addEventListener("participantJoined", event => {
            participants.set(event.id, event.displayName || "Student");
            updateParticipants();
        });

        // Participant left
        jitsiApi.addEventListener("participantLeft", event => {
            participants.delete(event.id);
            raisedHands.delete(event.id);

            updateParticipants();
            updateHandQueue();
        });

        // Raise hand updates
        jitsiApi.addEventListener("raiseHandUpdated", event => {
            if (event.handRaised) {
                raisedHands.set(
                    event.id,
                    participants.get(event.id) || "Participant"
                );
            } else {
                raisedHands.delete(event.id);
            }

            updateHandQueue();
        });

        // Microphone status
        jitsiApi.addEventListener("audioMuteStatusChanged", event => {
            isMuted = event.muted;

            document.getElementById("micBtn").textContent =
                isMuted ? "🔇 Unmute" : "🎤 Mute";
        });

        // Camera status
        jitsiApi.addEventListener("videoMuteStatusChanged", event => {
            isCameraOff = event.muted;

            document.getElementById("cameraBtn").textContent =
                isCameraOff ? "📷 Camera On" : "📷 Camera Off";
        });

        // Receive messages
        jitsiApi.addEventListener("incomingMessage", event => {
            if (event.message) {
                addChatMessage(
                    event.nick || "Participant",
                    event.message
                );
            }
        });

        // Connection quality and low-bandwidth fallback
        jitsiApi.addEventListener("connectionQualityChanged", event => {
            handleConnectionQuality(event.quality);
        });

    } catch (error) {
        console.error("Jitsi initialization error:", error);
        liveStatus.textContent = "● Unable to start meeting";
    }
}

// =====================================
// PARTICIPANT LIST
// =====================================

function updateParticipants() {
    participantCount.textContent = participants.size;
    participantList.replaceChildren();

    if (participants.size === 0) {
        participantList.textContent = "Waiting for participants...";
        return;
    }

    participants.forEach(name => {
        const item = document.createElement("p");
        item.textContent = "● " + name + " - Connected";
        participantList.appendChild(item);
    });
}

// =====================================
// RAISE HAND
// =====================================

document.getElementById("raiseHandBtn").addEventListener("click", () => {
    if (!jitsiApi) return;

    jitsiApi.executeCommand("toggleRaiseHand");

    isHandRaised = !isHandRaised;

    document.getElementById("raiseHandBtn").textContent =
        isHandRaised ? "✋ Lower Hand" : "✋ Raise Hand";
});

function updateHandQueue() {
    handQueue.replaceChildren();

    if (raisedHands.size === 0) {
        handQueue.textContent = "No raised hands yet.";
        return;
    }

    raisedHands.forEach(name => {
        const item = document.createElement("p");
        item.textContent = "✋ " + name;
        handQueue.appendChild(item);
    });
}

// =====================================
// MICROPHONE
// =====================================

document.getElementById("micBtn").addEventListener("click", () => {
    if (!jitsiApi) return;
    jitsiApi.executeCommand("toggleAudio");
});

// =====================================
// CAMERA
// =====================================

document.getElementById("cameraBtn").addEventListener("click", () => {
    if (!jitsiApi) return;
    jitsiApi.executeCommand("toggleVideo");
});

// =====================================
// CLASS CHAT
// =====================================

function addChatMessage(sender, message) {
    const paragraph = document.createElement("p");

    const strong = document.createElement("strong");
    strong.textContent = sender + ": ";

    paragraph.appendChild(strong);
    paragraph.appendChild(document.createTextNode(message));

    chatMessages.appendChild(paragraph);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

document.getElementById("chatForm").addEventListener("submit", event => {
    event.preventDefault();

    const input = document.getElementById("chatInput");
    const message = input.value.trim();

    if (!message || !jitsiApi) return;

    jitsiApi.executeCommand("sendChatMessage", message);
    addChatMessage("You", message);

    input.value = "";
});

// =====================================
// CLASS POLL - FOUR OPTIONS
// =====================================

const pollOptions = [
    "HTML and CSS",
    "JavaScript",
    "Python",
    "Database Management"
];

const pollContainer = document.getElementById("pollOptions");

pollOptions.forEach(option => {
    const label = document.createElement("label");
    label.className = "poll-option";

    const input = document.createElement("input");
    input.type = "radio";
    input.name = "classPoll";
    input.value = option;

    label.appendChild(input);
    label.appendChild(document.createTextNode(option));

    pollContainer.appendChild(label);
});

// Show or hide poll
document.getElementById("pollBtn").addEventListener("click", () => {
    const panel = document.getElementById("pollPanel");
    panel.hidden = !panel.hidden;
});

// Submit poll
document.getElementById("submitPollBtn").addEventListener("click", () => {
    const selected = document.querySelector(
        'input[name="classPoll"]:checked'
    );

    const message = document.getElementById("pollMessage");

    if (!selected) {
        message.textContent = "Please select an option.";
        return;
    }

    message.textContent =
        "Your selected answer: " + selected.value;
});

// =====================================
// LEAVE CLASS
// =====================================

document.getElementById("leaveBtn").addEventListener("click", async () => {
    if (!confirm("Are you sure you want to leave the classroom?")) {
        return;
    }

    await recordAttendanceLeave();

    if (jitsiApi) {
        jitsiApi.dispose();
        jitsiApi = null;
    }

    window.location.href = "/";
});


let currentSlide = 1;
let classStartTime = Date.now();
const totalSlides = 10;

const slideNumberElement = document.getElementById("slideNumber");
const slideContentElement = document.getElementById("slideContent");
const nextSlideBtn = document.getElementById("nextSlideBtn");
const previousSlideBtn = document.getElementById("previousSlideBtn");

function updateSlideDisplay() {
    if (!slideNumberElement || !slideContentElement) return;

    slideNumberElement.textContent = `Slide ${currentSlide}`;

    slideContentElement.innerHTML = `
        <h2>Chapter ${currentSlide}</h2>
        <p>EduStream presentation slide ${currentSlide}</p>
    `;
}

async function saveChapter() {
    const timestampSeconds = Math.floor(
        (Date.now() - classStartTime) / 1000
    );

    try {
        const response = await fetch("/api/classroom/chapters", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                room_name: ROOM_NAME,
                chapter_title: `Chapter ${currentSlide}`,
                slide_number: currentSlide,
                timestamp_seconds: timestampSeconds
            })
        });

        if (!response.ok) {
            throw new Error("Chapter save failed");
        }

        console.log("Chapter saved:", currentSlide);

    } catch (error) {
        console.error("Chapter tracking error:", error);
    }
}

if (nextSlideBtn) {
    nextSlideBtn.addEventListener("click", async () => {
        if (currentSlide >= totalSlides) return;

        currentSlide++;
        updateSlideDisplay();
        await saveChapter();
    });
}

if (previousSlideBtn) {
    previousSlideBtn.addEventListener("click", async () => {
        if (currentSlide <= 1) return;

        currentSlide--;
        updateSlideDisplay();
        await saveChapter();
    });
}

updateSlideDisplay();

// =====================================
// INITIALIZE CLASSROOM
// =====================================

startMeeting();