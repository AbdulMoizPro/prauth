import streamlit as st
from google import genai
from google.genai import types
from datetime import datetime

# ================= PAGE CONFIG =================
st.set_page_config(
    page_title="Prior Authorization Tool",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Prior Authorization Assistant")
st.caption("Generate prior authorization drafts, checklists, and missing-information summaries.")

# ================= SETTINGS =================
MODEL_NAME = "gemini-2.5-flash-lite"
MAX_OUTPUT_TOKENS = 1200

# ================= API KEY FROM SIDEBAR =================
st.sidebar.header("🔑 API Settings")

user_api_key = st.sidebar.text_input(
    "Enter Gemini API Key",
    type="password"
)

api_key = user_api_key.strip()

if not api_key:
    st.sidebar.warning("Enter your Gemini API key to use the tool.")

# ================= SAFETY NOTICE =================
st.warning(
    "Do not enter real patient information unless your deployment, API usage, "
    "and organization policies allow it. This tool drafts administrative content "
    "and does not provide medical, legal, or insurance coverage decisions."
)

# ================= SIDEBAR OPTIONS =================
st.sidebar.header("⚙️ Tool Options")

request_type = st.sidebar.selectbox(
    "Select request type",
    [
        "Medication Prior Authorization",
        "Procedure Prior Authorization",
        "Imaging Prior Authorization",
        "DME Prior Authorization",
        "Appeal Letter"
    ]
)

tone = st.sidebar.selectbox(
    "Writing style",
    [
        "Professional",
        "Concise",
        "Detailed",
        "Urgent"
    ]
)

include_checklist = st.sidebar.checkbox("Include checklist", value=True)
include_missing_info = st.sidebar.checkbox("Identify missing information", value=True)
include_letter = st.sidebar.checkbox("Generate authorization letter", value=True)

# ================= INPUT FORM =================
st.subheader("📋 Prior Authorization Details")

with st.form("prior_auth_form"):
    col1, col2 = st.columns(2)

    with col1:
        patient_identifier = st.text_input(
            "Patient identifier",
            placeholder="Example: Patient initials or chart ID"
        )

        payer_name = st.text_input(
            "Insurance / Payer name",
            placeholder="Example: Aetna, UnitedHealthcare, Medicaid"
        )

        provider_name = st.text_input(
            "Provider / Facility name",
            placeholder="Example: Dr. Smith / ABC Clinic"
        )

        diagnosis = st.text_input(
            "Diagnosis",
            placeholder="Example: Type 2 diabetes mellitus"
        )

        icd_code = st.text_input(
            "ICD-10 code",
            placeholder="Example: E11.9"
        )

    with col2:
        requested_service = st.text_input(
            "Requested medication / procedure / service",
            placeholder="Example: Ozempic, MRI lumbar spine, CPAP machine"
        )

        cpt_hcpcs_ndc = st.text_input(
            "CPT / HCPCS / NDC code",
            placeholder="Optional"
        )

        urgency = st.selectbox(
            "Urgency",
            [
                "Routine",
                "Urgent",
                "Expedited"
            ]
        )

        date_needed = st.date_input(
            "Date needed",
            value=datetime.today()
        )

        previous_auth = st.text_input(
            "Previous authorization / reference number",
            placeholder="Optional"
        )

    clinical_summary = st.text_area(
        "Clinical summary / medical necessity",
        height=160,
        placeholder="Describe symptoms, severity, duration, functional impact, and why the service is medically necessary."
    )

    tried_failed = st.text_area(
        "Tried and failed treatments",
        height=120,
        placeholder="List prior medications, therapies, dates, outcomes, side effects, or contraindications."
    )

    supporting_docs = st.text_area(
        "Supporting documentation available",
        height=100,
        placeholder="Example: progress notes, lab results, imaging report, medication history, specialist consult."
    )

    payer_criteria = st.text_area(
        "Payer policy criteria",
        height=160,
        placeholder="Paste payer requirements here if available. Example: step therapy, lab thresholds, diagnosis requirements."
    )

    extra_notes = st.text_area(
        "Extra notes",
        height=100,
        placeholder="Any additional instructions or context."
    )

    submitted = st.form_submit_button("Generate Prior Authorization Draft")

# ================= PROMPT BUILDER =================
def build_prompt():
    sections = []

    sections.append("1. Prior Authorization Summary")
    sections.append("2. Medical Necessity Rationale")

    if include_checklist:
        sections.append("3. Required Documentation Checklist")

    if include_missing_info:
        sections.append("4. Missing Information")

    if include_letter:
        sections.append("5. Draft Prior Authorization Letter")

    requested_sections = "\n".join(sections)

    return f"""
You are an administrative prior authorization assistant.

Important rules:
- Do not make final medical decisions.
- Do not guarantee approval.
- Do not invent clinical facts.
- If required information is missing, clearly say it is missing.
- Use the information provided only.
- Write in a {tone.lower()} tone.

Request type:
{request_type}

Patient identifier:
{patient_identifier}

Payer:
{payer_name}

Provider / Facility:
{provider_name}

Diagnosis:
{diagnosis}

ICD-10:
{icd_code}

Requested medication / procedure / service:
{requested_service}

CPT / HCPCS / NDC:
{cpt_hcpcs_ndc}

Urgency:
{urgency}

Date needed:
{date_needed}

Previous authorization / reference number:
{previous_auth}

Clinical summary / medical necessity:
{clinical_summary}

Tried and failed treatments:
{tried_failed}

Supporting documentation:
{supporting_docs}

Payer policy criteria:
{payer_criteria}

Extra notes:
{extra_notes}

Generate only these sections:
{requested_sections}

For the letter, if included:
- Address it to the payer.
- Include provider, diagnosis, requested service, urgency, and rationale.
- Use clear administrative language.
- End with a request for approval or expedited review when appropriate.
"""

# ================= GENERATE OUTPUT =================
if submitted:
    if not api_key:
        st.error("Please enter your Gemini API key in the sidebar.")
        st.stop()

    if not requested_service.strip():
        st.error("Please enter the requested medication, procedure, or service.")
        st.stop()

    if not diagnosis.strip():
        st.error("Please enter the diagnosis.")
        st.stop()

    client = genai.Client(api_key=api_key)

    prompt = build_prompt()

    st.subheader("🤖 Generated Prior Authorization Draft")

    output_box = st.empty()
    output_box.markdown("🤖 **Thinking...**")

    final_answer = ""

    try:
        stream = client.models.generate_content_stream(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=MAX_OUTPUT_TOKENS,
                temperature=0.3
            )
        )

        for chunk in stream:
            if chunk.text:
                final_answer += chunk.text
                output_box.markdown(final_answer)

        if not final_answer.strip():
            final_answer = "No response received."
            output_box.write(final_answer)

        st.download_button(
            label="⬇️ Download Draft as TXT",
            data=final_answer,
            file_name="prior_authorization_draft.txt",
            mime="text/plain"
        )

    except Exception as e:
        output_box.error(f"Error: {e}")