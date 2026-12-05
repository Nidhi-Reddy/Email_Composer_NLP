# Chrome Browser Extension for Gmail

## 1. Overview & Purpose

The **Smart Email Composer Chrome Extension** brings the context-aware composition engine directly into the Gmail web interface (`https://mail.google.com`). 

> **Important Architectural Principle**: The extension is strictly an **interface and deployment layer**. It does not duplicate the NLP, context retrieval, multi-signal ranking, or factual core logic. All intelligence operations are executed by the existing FastAPI backend.

---

## 2. System Interaction Flow

```
Gmail Webpage (mail.google.com)
       │
       ▼
Floating ✨ Smart Composer Button
       │
       ▼
Injected SaaS Side Panel Drawer
       │
       ▼
Fetch Active Contexts (GET http://127.0.0.1:8000/api/contexts)
       │
       ▼
User Enters Command & Clicks Generate
       │
       ▼
FastAPI Backend (POST http://127.0.0.1:8000/api/compose)
       │
       ▼
Existing 8-Stage Pipeline Execution
       │
       ▼
Return Verified Draft Variants
       │
       ▼
User Clicks "📥 Insert into Gmail Compose"
       │
       ▼
Populates Gmail Subject Box & Message Body Editor
       │
       ▼
User Reviews & Manually Clicks Send in Gmail
```

---

## 3. Strict Safety & Security Boundaries

1. **NO Automatic Email Sending**: The extension **NEVER** clicks Gmail's Send button automatically. It populates draft text into the compose window and displays a toast notification:
   > *"✓ Draft inserted into Gmail. Please review before sending."*
2. **NO Mailbox Indexing or Scraping**: The extension does NOT read, sync, or index the user's Gmail mailbox history.
3. **NO API Key Leakage**: The Gemini API key remains securely stored on the backend server. The extension communicates purely via local backend endpoints.

---

## 4. Key Extension Capabilities

- **Automatic Recipient Detection**: When a Gmail compose window is opened, the content script inspects active DOM recipient chips (`span[email]`, `div[aria-label="To"]`) to auto-populate the recipient name.
- **Dynamic Context Synchronization**: Fetches custom contexts created in the main application directly into the Gmail side panel dropdown.
- **Preserved Formatting**: Formats text with clean HTML line breaks (`<br>`) when writing into Gmail's content-editable message editor (`div[aria-label="Message Body"]`).

---

## 5. Installation Instructions

1. Open Chrome or Edge and go to `chrome://extensions`.
2. Turn on **Developer mode**.
3. Click **Load unpacked**.
4. Select the directory: `c:\Users\cheem\Desktop\NLP\extension`.
5. Open Gmail ([`https://mail.google.com`](https://mail.google.com)) and click the floating **`✨ Smart Composer`** button at the bottom-right corner!
