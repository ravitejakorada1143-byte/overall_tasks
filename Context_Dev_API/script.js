
const scrapeForm = document.getElementById("scrapeForm");
const websiteUrl = document.getElementById("websiteUrl");
const scrapeBtn = document.getElementById("scrapeBtn");
const message = document.getElementById("message");
const results = document.getElementById("results");
const downloadBtn = document.getElementById("downloadBtn");

let scrapedData = null;

// Handle website scraping
scrapeForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const url = websiteUrl.value.trim();

    if (!url) {
        showMessage("Please enter a website URL.", "error");
        return;
    }

    scrapeBtn.disabled = true;
    scrapeBtn.textContent = "Scraping...";
    showMessage("Connecting to Context.dev...", "success");

    results.innerHTML = `
        <div class="empty-state">
            <h3>Scraping in progress...</h3>
            <p>Please wait while the website is being processed.</p>
        </div>
    `;

    downloadBtn.disabled = true;

    try {
        const response = await fetch("/scrape", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ url: url })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Scraping failed.");
        }

        scrapedData = data;

        displayResults(data);
        updateStatistics(data);

        downloadBtn.disabled = false;
        showMessage("Website scraped successfully!", "success");

    } catch (error) {
        results.innerHTML = `
            <div class="empty-state">
                <h3>Scraping failed</h3>
                <p>${escapeHTML(error.message)}</p>
            </div>
        `;

        showMessage(error.message, "error");

    } finally {
        scrapeBtn.disabled = false;
        scrapeBtn.textContent = "Scrape Website";
    }
});

// Display scraped website information
function displayResults(data) {
    const pages = data.results || [];

    if (pages.length === 0) {
        results.innerHTML = `
            <div class="empty-state">
                <h3>No pages found</h3>
                <p>The API did not return any scraped pages.</p>
            </div>
        `;
        return;
    }

    results.innerHTML = "";

    pages.forEach((page, index) => {
        const metadata = page.metadata || {};
        const item = document.createElement("div");

        item.className = "result-item";

        const heading = document.createElement("h3");
        heading.textContent = `Page ${index + 1}: ${
            metadata.title || "Untitled"
        }`;

        const url = document.createElement("p");
        url.textContent = `URL: ${
            metadata.finalUrl || metadata.url || ""
        }`;

        const content = document.createElement("div");
        content.className = "result-content";
        content.textContent = page.markdown || "No content available.";

        item.append(heading, url, content);
        results.appendChild(item);
    });
}

// Update statistics
function updateStatistics(data) {
    const stats = data.metadata || {};

    document.getElementById("successCount").textContent =
        stats.numSucceeded ?? (data.results || []).length;

    document.getElementById("failedCount").textContent =
        stats.numFailed ?? 0;

    document.getElementById("totalCount").textContent =
        stats.numUrls ?? (data.results || []).length;
}

// Show messages
function showMessage(text, type) {
    message.textContent = text;
    message.className = `message ${type}`;
}

// Download JSON response
downloadBtn.addEventListener("click", function () {
    if (!scrapedData) return;

    const blob = new Blob(
        [JSON.stringify(scrapedData, null, 4)],
        { type: "application/json" }
    );

    const link = document.createElement("a");
    const fileUrl = URL.createObjectURL(blob);

    link.href = fileUrl;
    link.download = "scraped_data.json";
    link.click();

    URL.revokeObjectURL(fileUrl);
});

// Escape error text before displaying it in HTML
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}
