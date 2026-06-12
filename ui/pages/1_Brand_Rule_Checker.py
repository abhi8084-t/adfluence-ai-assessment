import streamlit as st

from api_client.compliance_client import scan_transcript
from components.compliance_result_card import render_compliance_result


st.title("🔍 Brand Rule Checker")

transcript = st.text_area(
    "Transcript",
    height=250
)

rules = st.text_area(
    "Brand Rules (comma separated)"
)

if st.button("Check Content"):

    if not transcript.strip():
        st.error("Transcript required")
        st.stop()

    rules_list = [
        x.strip()
        for x in rules.split(",")
        if x.strip()
    ]

    with st.spinner("Analyzing..."):

        result = scan_transcript(
            transcript,
            rules_list
        )

    render_compliance_result(result)
