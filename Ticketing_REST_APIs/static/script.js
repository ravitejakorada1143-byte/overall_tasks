
const ticketForm = document.getElementById("ticketForm");
const message = document.getElementById("message");
const ticketList = document.getElementById("ticketList");
const submitButton = document.getElementById("submitButton");

let allTickets = [];


// Submit a new ticket
ticketForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const ticketData = {
        name: document.getElementById("name").value.trim(),
        email: document.getElementById("email").value.trim(),
        subject: document.getElementById("subject").value.trim(),
        category: document.getElementById("category").value,
        priority: document.getElementById("priority").value,
        description: document.getElementById("description").value.trim()
    };

    if (Object.values(ticketData).some(value => !value)) {
        showMessage("Please fill in all fields.", "red");
        return;
    }

    submitButton.disabled = true;
    submitButton.textContent = "Submitting...";

    try {
        const response = await fetch("/api/tickets", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(ticketData)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Unable to submit ticket");
        }

        showMessage(
            `Ticket created successfully! Your ID is ${result.ticket.ticket_id}`,
            "green"
        );

        ticketForm.reset();

        await loadTickets();

    } catch (error) {
        showMessage(error.message, "red");
    } finally {
        submitButton.disabled = false;
        submitButton.innerHTML = 'Submit Ticket <span>→</span>';
    }
});


// Display messages
function showMessage(text, color) {
    message.textContent = text;
    message.style.color = color;
}


// Load tickets from Flask
async function loadTickets() {
    try {
        const response = await fetch("/api/tickets");

        if (!response.ok) {
            throw new Error("Could not load tickets");
        }

        const result = await response.json();

        allTickets = result.tickets;

        updateDashboard();
        displayTickets(allTickets);

    } catch (error) {
        ticketList.textContent = "Unable to load tickets. Please refresh.";
    }
}


// Update dashboard counts
function updateDashboard() {
    document.getElementById("totalTickets").textContent =
        allTickets.length;

    document.getElementById("openTickets").textContent =
        allTickets.filter(t => t.status === "Open").length;

    document.getElementById("progressTickets").textContent =
        allTickets.filter(t => t.status === "In Progress").length;

    document.getElementById("resolvedTickets").textContent =
        allTickets.filter(t => t.status === "Resolved").length;
}


// Display ticket cards
function displayTickets(tickets) {
    ticketList.replaceChildren();

    if (tickets.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state";

        const heading = document.createElement("h3");
        heading.textContent = "No tickets found";

        const description = document.createElement("p");
        description.textContent = "Submit a ticket to see it here.";

        empty.append(heading, description);
        ticketList.appendChild(empty);
        return;
    }

    tickets.slice().reverse().forEach(ticket => {
        const card = document.createElement("div");
        card.className = "ticket-card";

        const top = document.createElement("div");
        top.className = "ticket-top";

        const id = document.createElement("span");
        id.className = "ticket-id";
        id.textContent = "#" + ticket.ticket_id;

        const status = document.createElement("span");
        status.className = "status";

        const statusClasses = {
            "Open": "status-open",
            "In Progress": "status-progress",
            "Resolved": "status-resolved"
        };

        status.classList.add(statusClasses[ticket.status] || "status-open");
        status.textContent = ticket.status;

        top.append(id, status);

        const subject = document.createElement("h3");
        subject.textContent = ticket.subject;

        const meta = document.createElement("div");
        meta.className = "ticket-meta";

        const category = document.createElement("span");
        category.textContent = ticket.category;

        const priority = document.createElement("span");
        priority.className = "priority";

        const priorityClasses = {
            "High": "priority-high",
            "Medium": "priority-medium",
            "Low": "priority-low"
        };

        priority.classList.add(
            priorityClasses[ticket.priority] || "priority-low"
        );
        priority.textContent = ticket.priority + " Priority";

        meta.append(category, priority);

        const date = document.createElement("p");
        date.className = "ticket-date";
        date.textContent = "Created: " + (ticket.created_at || "Date unavailable");

        card.append(top, subject, meta, date);
        ticketList.appendChild(card);
    });
}


// Search tickets
document.getElementById("searchTicket").addEventListener(
    "input",
    function() {
        const searchText = this.value.toLowerCase().trim();

        const filteredTickets = allTickets.filter(ticket =>
            ticket.ticket_id.toLowerCase().includes(searchText) ||
            ticket.subject.toLowerCase().includes(searchText)
        );

        displayTickets(filteredTickets);
    }
);


// Refresh tickets
document.getElementById("refreshButton").addEventListener(
    "click",
    loadTickets
);


// Load tickets when page opens
loadTickets();
