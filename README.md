# 🤝 Meeting Prep AI — Salesforce + Claude API

An AI-powered meeting preparation tool that pulls live CRM data from Salesforce and generates tailored meeting briefs in seconds. Built for Solutions Engineers, Technical Account Managers, Customer Success Managers, and Account Executives.

---

## What It Does

Before a customer call, search for an account. The app instantly pulls:
- Account details (industry, size, revenue, location)
- Key contacts and their roles
- Open opportunities and deal stages
- Recent support cases and their status
- Latest activity history

Then Claude generates a structured meeting brief with:
- Account snapshot
- Key contacts to focus on
- Deal pipeline health and risks
- Open issues to be aware of
- 5 tailored talking points
- Risk flags
- Recommended asks for the meeting

Briefs are downloadable as `.txt` files.

---

## Tech Stack

- **Python** — core application logic
- **Streamlit** — web UI and deployment
- **simple-salesforce** — Salesforce REST API integration
- **Anthropic Claude API** — AI brief generation
- **OAuth 2.0 Client Credentials** — secure Salesforce authentication

---

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/ComedyKingMihir/salesforce-meeting-prep.git
cd salesforce-meeting-prep
```

### 2. Install dependencies
```bash
pip install streamlit simple-salesforce anthropic requests
```

### 3. Configure credentials

Create `.streamlit/secrets.toml`:
```toml
ANTHROPIC_API_KEY = "sk-ant-..."
SF_CONSUMER_KEY = "your-connected-app-consumer-key"
SF_CONSUMER_SECRET = "your-connected-app-consumer-secret"
```

### 4. Salesforce setup

You need a Salesforce Connected App with:
- OAuth enabled
- Client Credentials Flow enabled
- Scopes: Full access and Manage user data via APIs

### 5. Run
```bash
streamlit run app.py
```

---

## Skills Demonstrated

- Salesforce API integration via OAuth 2.0 Client Credentials flow
- Agentic AI pipeline using the Anthropic Claude API
- Real-time CRM data retrieval and synthesis
- End-to-end Streamlit app development and deployment
- Translating raw CRM data into actionable business insights

---

## Author

**Mihir M. Celly** — Computer Science, University of Maryland
[LinkedIn](https://www.linkedin.com/in/mihir-celly-43064716a/) | [GitHub](https://github.com/ComedyKingMihir)
