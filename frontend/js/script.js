async function searchLecture() {
    const keywordInput = document.getElementById("keyword");
    const resultsContainer = document.getElementById("searchResults");

    const keyword = keywordInput.value.trim();

    if (!keyword) {
        resultsContainer.textContent = "Please enter a keyword.";
        return;
    }

    try {
        const response = await fetch("/api/ai/search", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                segments: window.transcriptionSegments || [],
                keyword: keyword
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Search failed");
        }

        resultsContainer.innerHTML = "";

        if (!data.results || data.results.length === 0) {
            resultsContainer.textContent = "No matching results found.";
            return;
        }

        data.results.forEach(result => {
            const item = document.createElement("button");
            item.type = "button";

            item.textContent =
                `[${Number(result.timestamp).toFixed(2)}s] ${result.text}`;

            item.onclick = () => jumpToTimestamp(result.timestamp);

            resultsContainer.appendChild(item);
        });

    } catch (error) {
        resultsContainer.textContent = error.message;
        console.error(error);
    }
}
function jumpToTimestamp(timestamp) {
    const audio = document.getElementById("audioPlayer");

    if (!audio || !audio.src) {
        alert("Please upload and load an audio file first.");
        return;
    }

    audio.currentTime = Number(timestamp);
    audio.play();
}

async function generateWERReport() {
    const reference = document.getElementById("referenceText").value.trim();
    const hypothesis = document.getElementById("hypothesisText").value.trim();
    const reportContainer = document.getElementById("werReport");

    if (!reference || !hypothesis) {
        reportContainer.textContent =
            "Please enter both reference and generated transcripts.";
        return;
    }

    reportContainer.textContent = "Generating WER report...";

    try {
        const response = await fetch("/api/ai/wer", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                reference: reference,
                hypothesis: hypothesis
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Failed to generate WER report.");
        }

        const report = data.report;

        reportContainer.textContent =
            "WER Report\n" +
            "Total Words: " + report.total_words + "\n" +
            "Word Errors: " + report.word_errors + "\n" +
            "Word Error Rate: " + report.wer_percentage + "%";

    } catch (error) {
        reportContainer.textContent = error.message;
    }
}
async function uploadLecture() {
    const fileInput = document.getElementById("audioFile");
    const transcriptDiv = document.getElementById("transcript");

    if (!fileInput.files.length) {
        transcriptDiv.textContent = "Please select an audio file first.";
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    transcriptDiv.textContent = "Transcribing lecture... Please wait.";

    try {
        const response = await fetch("/api/ai/transcribe", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Transcription failed.");
        }

        window.transcriptionSegments = data.segments || [];

        transcriptDiv.textContent =
            window.transcriptionSegments
                .map(segment => segment.text)
                .join(" ");

    } catch (error) {
        transcriptDiv.textContent = "Error: " + error.message;
    }
}
async function createSummary() {
    const transcriptDiv = document.getElementById("transcript");
    const summaryDiv = document.getElementById("summary");

    const lectureText = transcriptDiv.innerText.trim();

    if (!lectureText || lectureText === "Your transcript will appear here.") {
        summaryDiv.textContent = "Please transcribe a lecture first.";
        return;
    }

    summaryDiv.textContent = "Generating summary...";

    try {
        const response = await fetch("/api/ai/summary", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                text: lectureText
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Summary generation failed.");
        }

        summaryDiv.textContent = data.summary;

    } catch (error) {
        summaryDiv.textContent = "Error: " + error.message;
    }
}
async function createQuiz() {
    const transcriptDiv = document.getElementById("transcript");
    const quizDiv = document.getElementById("quiz");

    const lectureText = transcriptDiv.innerText.trim();

    if (!lectureText || lectureText === "Your transcript will appear here.") {
        quizDiv.textContent = "Please transcribe a lecture first.";
        return;
    }

    quizDiv.textContent = "Generating quiz questions...";

    try {
        const response = await fetch("/api/ai/quiz", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: lectureText })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Quiz generation failed.");
        }

        quizDiv.innerHTML = "";

        data.quiz.forEach((item, index) => {
            const card = document.createElement("div");
            card.style.padding = "12px";
            card.style.margin = "15px 0";
            card.style.border = "1px solid #ccc";

            const heading = document.createElement("h4");
            heading.textContent = `${index + 1}. ${item.question}`;
            card.appendChild(heading);

            const feedback = document.createElement("p");
            card.appendChild(feedback);

            item.options.forEach(option => {
                const label = document.createElement("label");
                const radio = document.createElement("input");

                radio.type = "radio";
                radio.name = `question-${index}`;
                radio.value = option;

                label.appendChild(radio);
                label.appendChild(
                    document.createTextNode(" " + option)
                );

                card.appendChild(label);
                card.appendChild(document.createElement("br"));

                radio.addEventListener("change", () => {
                    const correct = option === item.answer;

                    feedback.textContent = correct
                        ? "Correct! Well done."
                        : "Incorrect. Correct answer: " + item.answer;

                    feedback.style.color = correct ? "green" : "red";

                    card.querySelectorAll("input").forEach(input => {
                        input.disabled = true;
                    });
                });
            });

            quizDiv.appendChild(card);
        });

    } catch (error) {
        quizDiv.textContent = "Error: " + error.message;
    }
}

// Save study material
async function saveMaterial() {
    const title = document.getElementById("materialTitle").value.trim();
    const type = document.getElementById("materialType").value;
    const message = document.getElementById("saveMessage");

    let content = "";

    if (type === "summary") {
        content = document.getElementById("summary").innerText.trim();
    } else {
        content = document.getElementById("quiz").innerText.trim();
    }

    if (!title || !content) {
        message.textContent = "Please enter a title and generate the material first.";
        return;
    }

    try {
        const response = await fetch("/api/ai/materials", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                title: title,
                material_type: type,
                content: content
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Failed to save material.");
        }

        message.textContent = "Submitted successfully! Status: Pending.";

        document.getElementById("materialTitle").value = "";

        loadPendingMaterials();

    } catch (error) {
        message.textContent = error.message;
    }
}


// Load pending materials
async function loadPendingMaterials() {
    const container = document.getElementById("pendingMaterials");

    container.textContent = "Loading pending materials...";

    try {
        const response = await fetch("/api/ai/materials?status=pending");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to load materials.");
        }

        container.innerHTML = "";

        if (!data.materials || data.materials.length === 0) {
            container.textContent = "No pending materials found.";
            return;
        }

        data.materials.forEach(material => {
            const card = document.createElement("div");
            card.style.border = "1px solid #ccc";
            card.style.padding = "15px";
            card.style.margin = "10px 0";

            const heading = document.createElement("h4");
            heading.textContent = material.title;

            const details = document.createElement("p");
            details.textContent =
                "Type: " + material.material_type +
                " | Status: " + material.status;

            const content = document.createElement("p");
            content.textContent = material.content;

            const approve = document.createElement("button");
            approve.textContent = "Approve";
            approve.onclick = () =>
                reviewMaterial(material.id, "approved");

            const reject = document.createElement("button");
            reject.textContent = "Reject";
            reject.onclick = () =>
                reviewMaterial(material.id, "rejected");

            card.appendChild(heading);
            card.appendChild(details);
            card.appendChild(content);
            card.appendChild(approve);
            card.appendChild(reject);

            container.appendChild(card);
        });

    } catch (error) {
        container.textContent = error.message;
    }
}


// Approve or reject material
async function reviewMaterial(id, status) {
    try {
        const response = await fetch(
            `/api/ai/materials/${id}/review`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    status: status,
                    comment: ""
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Review failed.");
        }

        alert("Material " + status + " successfully!");

        loadPendingMaterials();

    } catch (error) {
        alert(error.message);
    }
}

async function loadApprovedMaterials() {
    const container = document.getElementById("approvedMaterials");

    container.textContent = "Loading approved materials...";

    try {
        const response = await fetch("/api/ai/materials?status=approved");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to load approved materials.");
        }

        container.innerHTML = "";

        if (!data.materials || data.materials.length === 0) {
            container.textContent = "No approved materials found.";
            return;
        }

        data.materials.forEach(material => {
            const card = document.createElement("div");
            card.style.border = "1px solid #ccc";
            card.style.padding = "15px";
            card.style.margin = "10px 0";

            const heading = document.createElement("h4");
            heading.textContent = material.title;

            const details = document.createElement("p");
            details.textContent =
                "Type: " + material.material_type +
                " | Status: " + material.status;

            const content = document.createElement("p");
            content.textContent = material.content;

            card.appendChild(heading);
            card.appendChild(details);
            card.appendChild(content);

            container.appendChild(card);
        });

    } catch (error) {
        container.textContent = error.message;
    }
}


