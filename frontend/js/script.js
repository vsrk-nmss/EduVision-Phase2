
function openClassroom(subject) {
    alert("Opening " + subject + " classroom!");
}

function joinClass() {
    alert("Live classroom feature will be connected soon!");
}

async function generateStudyAids() {
    const lectureText = document.getElementById("lectureText").value.trim();
    const status = document.getElementById("aiStatus");
    const results = document.getElementById("studyResults");
    const button = document.getElementById("generateStudyBtn");

    if (!lectureText) {
        status.textContent = "Please enter your lecture text first.";
        return;
    }

    button.disabled = true;
    button.textContent = "Generating...";
    status.textContent = "AI is preparing your study materials...";
    results.textContent = "";

    try {
        const response = await fetch("/api/ai/study-aids", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                lecture_text: lectureText
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.details || data.error || "Generation failed.");
        }

        status.textContent = "Study materials generated successfully!";
        results.textContent = data.study_aids;

    } catch (error) {
        status.textContent = "Error: " + error.message;

    } finally {
        button.disabled = false;
        button.textContent = "Generate Study Materials";
    }
}
