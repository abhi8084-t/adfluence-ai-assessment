import streamlit as st

from api_client.optimizer_client import run_optimizer
from components.creator_card import render_creator_result


st.title("📈 Influencer Team Selector")

topics = st.text_input(
    "Target Topics (comma separated)"
)

budget = st.number_input(
    "Maximum Budget",
    min_value=0,
    value=14000
)

if st.button("Select Team"):
    with st.spinner("Optimizing..."):

        result = run_optimizer(
            topics,
            budget
        )

    render_creator_result(result)
