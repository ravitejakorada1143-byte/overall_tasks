
let assets = [
    {
        id: "AST001",
        name: "Dell Laptop",
        category: "Laptop",
        status: "Available",
        assignedTo: "-"
    },
    {
        id: "AST002",
        name: "HP Monitor",
        category: "Monitor",
        status: "Assigned",
        assignedTo: "Rahul"
    },
    {
        id: "AST003",
        name: "Lenovo Laptop",
        category: "Laptop",
        status: "Maintenance",
        assignedTo: "-"
    },
    {
        id: "AST004",
        name: "Logitech Keyboard",
        category: "Accessory",
        status: "Available",
        assignedTo: "-"
    }
];

function displayAssets(data = assets) {
    const table = document.getElementById("assetTable");
    table.innerHTML = "";

    data.forEach(asset => {
        const row = document.createElement("tr");

        [asset.id, asset.name, asset.category,
         asset.status, asset.assignedTo].forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });

        table.appendChild(row);
    });
}

function updateStats() {
    document.getElementById("totalAssets").textContent = assets.length;

    document.getElementById("availableAssets").textContent =
        assets.filter(a => a.status === "Available").length;

    document.getElementById("assignedAssets").textContent =
        assets.filter(a => a.status === "Assigned").length;

    document.getElementById("maintenanceAssets").textContent =
        assets.filter(a => a.status === "Maintenance").length;
}

function searchAssets() {
    const query = document.getElementById("searchInput")
        .value.toLowerCase().trim();

    const filtered = assets.filter(asset =>
        Object.values(asset).some(value =>
            value.toLowerCase().includes(query)
        )
    );

    displayAssets(filtered);
}

function addAsset() {
    const name = prompt("Enter asset name:");
    if (!name || !name.trim()) return;

    const category = prompt("Enter asset category:");
    if (!category || !category.trim()) return;

    assets.push({
        id: "AST" + String(Date.now()).slice(-6),
        name: name.trim(),
        category: category.trim(),
        status: "Available",
        assignedTo: "-"
    });

    displayAssets();
    updateStats();

    alert("Asset added successfully!");
}

function sendMessage() {
    const input = document.getElementById("chatInput");
    const chatBox = document.getElementById("chatBox");

    const message = input.value.trim();

    if (!message) {
        alert("Please enter a message.");
        return;
    }

    const userMessage = document.createElement("p");
    userMessage.className = "user-message";
    userMessage.textContent = "You: " + message;

    chatBox.appendChild(userMessage);

    const botMessage = document.createElement("p");
    botMessage.className = "bot-message";

    if (message.toLowerCase().includes("available")) {
        const available = assets.filter(
            asset => asset.status === "Available"
        );

        botMessage.textContent =
            "Assistant: Found " + available.length +
            " available assets. Check the asset table.";

        displayAssets(available);
    } else {
        botMessage.textContent =
            "Assistant: This is a frontend demo. Actual AI and Reftab API integration will be added in the backend phase.";
    }

    chatBox.appendChild(botMessage);
    input.value = "";
}

displayAssets();
updateStats();
