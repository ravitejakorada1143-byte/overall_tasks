
const chatBox = document.getElementById("chatBox");
const userInput = document.getElementById("userInput");
const assetTable = document.getElementById("assetTable");


function addMessage(message, className) {
    const messageDiv = document.createElement("div");

    messageDiv.className = className;
    messageDiv.textContent = message;

    chatBox.appendChild(messageDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}


function useExample(message) {
    userInput.value = message;
    sendMessage();
}


async function sendMessage() {
    const message = userInput.value.trim();

    if (!message) {
        alert("Please enter a request.");
        return;
    }

    addMessage(message, "user-message");
    userInput.value = "";

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        let reply = data.result?.message || data.message || "Request completed.";

        if (data.tool_call) {
            reply += "\nSelected tool: " + data.tool_call.name;
        }

        addMessage(reply, "bot-message");

        if (data.result?.assets) {
            data.result.assets.forEach(asset => {
                addMessage(
                    `${asset.asset_tag} - ${asset.name} - ${asset.status}`,
                    "bot-message"
                );
            });
        }

        if (data.result?.asset) {
            const asset = data.result.asset;

            addMessage(
                `${asset.asset_tag} | ${asset.name} | ${asset.status} | ${asset.assigned_to || "Unassigned"}`,
                "bot-message"
            );
        }

        loadAssets();

    } catch (error) {
        addMessage(
            "Unable to connect to the Python server. Please check whether app.py is running.",
            "bot-message"
        );

        console.error("Error:", error);
    }
}


async function loadAssets() {
    try {
        const response = await fetch("/assets");
        const data = await response.json();

        assetTable.innerHTML = "";

        data.assets.forEach(asset => {
            const row = document.createElement("tr");

            const values = [
                asset.asset_tag,
                asset.name,
                asset.status,
                asset.assigned_to || "Unassigned",
                asset.location
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            assetTable.appendChild(row);
        });

    } catch (error) {
        assetTable.innerHTML =
            '<tr><td colspan="5">Unable to load assets.</td></tr>';

        console.error("Asset loading error:", error);
    }
}


userInput.addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
});


loadAssets();
