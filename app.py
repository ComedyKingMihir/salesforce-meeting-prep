import streamlit as st
from simple_salesforce import Salesforce
import anthropic
from datetime import datetime

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Meeting Prep AI",
    page_icon="🤝",
    layout="wide"
)

# ── Connect to Salesforce ───────────────────────────────────────────────────
@st.cache_resource
def get_salesforce():
    import requests
    # Get access token via Client Credentials flow
    token_url = "https://orgfarm-39df853946-dev-ed.develop.my.salesforce.com/services/oauth2/token"
    response = requests.post(token_url, data={
        "grant_type": "client_credentials",
        "client_id": st.secrets["SF_CONSUMER_KEY"],
        "client_secret": st.secrets["SF_CONSUMER_SECRET"]
    })
    token_data = response.json()
    access_token = token_data["access_token"]
    instance_url = token_data["instance_url"]

    return Salesforce(
        instance_url=instance_url,
        session_id=access_token
    )

# ── Connect to Anthropic ────────────────────────────────────────────────────
@st.cache_resource
def get_anthropic():
    return anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

# ── Fetch account data ──────────────────────────────────────────────────────
def fetch_account(sf, account_name):
    results = sf.query(f"""
        SELECT Id, Name, Industry, AnnualRevenue, NumberOfEmployees,
               Phone, Website, BillingCity, BillingState, Description,
               Type, AccountSource
        FROM Account
        WHERE Name LIKE '%{account_name}%'
        LIMIT 5
    """)
    return results['records']

def fetch_contacts(sf, account_id):
    results = sf.query(f"""
        SELECT Name, Title, Email, Phone, Department
        FROM Contact
        WHERE AccountId = '{account_id}'
        LIMIT 10
    """)
    return results['records']

def fetch_opportunities(sf, account_id):
    results = sf.query(f"""
        SELECT Name, StageName, Amount, CloseDate,
               Probability, Description, LeadSource
        FROM Opportunity
        WHERE AccountId = '{account_id}'
        ORDER BY CloseDate DESC
        LIMIT 10
    """)
    return results['records']

def fetch_cases(sf, account_id):
    results = sf.query(f"""
        SELECT Subject, Status, Priority, Description,
               CreatedDate, ClosedDate
        FROM Case
        WHERE AccountId = '{account_id}'
        ORDER BY CreatedDate DESC
        LIMIT 5
    """)
    return results['records']

def fetch_activities(sf, account_id):
    results = sf.query(f"""
        SELECT Subject, ActivityDate, Description, Status, Priority
        FROM Task
        WHERE AccountId = '{account_id}'
        ORDER BY ActivityDate DESC
        LIMIT 5
    """)
    return results['records']

# ── Build context for Claude ────────────────────────────────────────────────
def build_account_context(account, contacts, opportunities, cases, activities):
    revenue = f"${account.get('AnnualRevenue'):,.0f}" if account.get('AnnualRevenue') else 'N/A'
    ctx = f"""
ACCOUNT: {account.get('Name')}
Industry: {account.get('Industry', 'N/A')}
Type: {account.get('Type', 'N/A')}
Employees: {account.get('NumberOfEmployees', 'N/A')}
Annual Revenue: {revenue}
Location: {account.get('BillingCity', '')}, {account.get('BillingState', '')}
Website: {account.get('Website', 'N/A')}
Description: {account.get('Description', 'N/A')}

CONTACTS ({len(contacts)}):
"""
    for c in contacts:
        ctx += f"- {c.get('Name')} | {c.get('Title', 'N/A')} | {c.get('Department', 'N/A')} | {c.get('Email', 'N/A')}\n"

    ctx += f"\nOPPORTUNITIES ({len(opportunities)}):\n"
    for o in opportunities:
        amount = f"${o.get('Amount', 0):,.0f}" if o.get('Amount') else 'N/A'
        ctx += f"- {o.get('Name')} | Stage: {o.get('StageName')} | Amount: {amount} | Close: {o.get('CloseDate')} | Prob: {o.get('Probability')}%\n"

    ctx += f"\nRECENT CASES ({len(cases)}):\n"
    for c in cases:
        ctx += f"- {c.get('Subject')} | Status: {c.get('Status')} | Priority: {c.get('Priority')}\n"

    ctx += f"\nRECENT ACTIVITIES ({len(activities)}):\n"
    for a in activities:
        ctx += f"- {a.get('Subject')} | Date: {a.get('ActivityDate')} | Status: {a.get('Status')}\n"

    return ctx

# ── Generate meeting prep with Claude ───────────────────────────────────────
def generate_meeting_prep(client, account_context, meeting_type, your_role, notes):
    prompt = f"""You are an expert sales and account management coach preparing someone for a customer meeting.

Here is the full account data from Salesforce:

{account_context}

Meeting type: {meeting_type}
Your role: {your_role}
Additional notes: {notes if notes else 'None'}

Generate a comprehensive meeting prep brief including:

1. ACCOUNT SNAPSHOT (3-4 sentences summarizing who they are)
2. KEY CONTACTS (who to focus on and why)
3. DEAL STATUS (current pipeline health and risks)
4. OPEN ISSUES (any cases or concerns to be aware of)
5. TALKING POINTS (5 specific, tailored talking points for this meeting)
6. RISK FLAGS (anything that could derail the meeting or relationship)
7. RECOMMENDED ASKS (what to ask for or move forward in this meeting)

Be specific, practical, and concise. Use the actual data provided."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text

# ── UI ───────────────────────────────────────────────────────────────────────
st.title("🤝 Meeting Prep AI")
st.markdown(
    "Pull live Salesforce data and generate AI-powered meeting briefs in seconds."
)

# Sidebar
with st.sidebar:
    st.header("Meeting details")
    meeting_type = st.selectbox("Meeting type", [
        "Discovery call",
        "Demo",
        "Quarterly business review",
        "Renewal discussion",
        "Executive briefing",
        "Support escalation",
        "Upsell conversation"
    ])
    your_role = st.selectbox("Your role", [
        "Account Executive",
        "Solutions Engineer",
        "Customer Success Manager",
        "Technical Account Manager",
        "Implementation Consultant"
    ])
    notes = st.text_area(
        "Additional context",
        placeholder="e.g. They mentioned budget concerns last call...",
        height=100
    )
    st.divider()
    st.caption("Connected to Salesforce")

# Main content
account_name = st.text_input(
    "Search for an account",
    placeholder="e.g. Acme Corp",
    help="Searches your Salesforce org for matching accounts"
)

if account_name:
    try:
        sf = get_salesforce()
        client = get_anthropic()

        with st.spinner("Searching Salesforce..."):
            accounts = fetch_account(sf, account_name)

        if not accounts:
            st.warning(f"No accounts found matching '{account_name}'")
        else:
            # Account selector if multiple results
            if len(accounts) > 1:
                account_names = [a['Name'] for a in accounts]
                selected_name = st.selectbox("Multiple accounts found — select one:", account_names)
                account = next(a for a in accounts if a['Name'] == selected_name)
            else:
                account = accounts[0]

            st.success(f"Found: **{account['Name']}**")

            # Fetch all related data
            with st.spinner("Pulling account data..."):
                account_id = account['Id']
                contacts   = fetch_contacts(sf, account_id)
                opps       = fetch_opportunities(sf, account_id)
                cases      = fetch_cases(sf, account_id)
                activities = fetch_activities(sf, account_id)

            # Show raw data in expanders
            col1, col2 = st.columns(2)
            with col1:
                with st.expander(f"Contacts ({len(contacts)})"):
                    for c in contacts:
                        st.write(f"**{c.get('Name')}** — {c.get('Title', 'N/A')}")
                        st.caption(f"{c.get('Email', '')} | {c.get('Department', '')}")

                with st.expander(f"Open opportunities ({len(opps)})"):
                    for o in opps:
                        amount = f"${o.get('Amount', 0):,.0f}" if o.get('Amount') else 'N/A'
                        st.write(f"**{o.get('Name')}**")
                        st.caption(f"{o.get('StageName')} | {amount} | Close: {o.get('CloseDate')}")

            with col2:
                with st.expander(f"Recent cases ({len(cases)})"):
                    for c in cases:
                        st.write(f"**{c.get('Subject')}**")
                        st.caption(f"{c.get('Status')} | {c.get('Priority')} priority")

                with st.expander(f"Recent activities ({len(activities)})"):
                    for a in activities:
                        st.write(f"**{a.get('Subject')}**")
                        st.caption(f"{a.get('ActivityDate')} | {a.get('Status')}")

            st.divider()

            # Generate meeting prep
            if st.button("Generate meeting brief", type="primary", use_container_width=True):
                with st.spinner("Generating your meeting brief..."):
                    context = build_account_context(account, contacts, opps, cases, activities)
                    brief = generate_meeting_prep(client, context, meeting_type, your_role, notes)

                st.markdown("## Meeting brief")
                st.markdown(brief)

                st.download_button(
                    label="Download brief",
                    data=brief,
                    file_name=f"meeting_brief_{account['Name'].replace(' ','_')}_{datetime.today().strftime('%Y%m%d')}.txt",
                    mime="text/plain"
                )

    except Exception as e:
        st.error(f"Error connecting to Salesforce: {str(e)}")
        st.info("Check your credentials in .streamlit/secrets.toml")
