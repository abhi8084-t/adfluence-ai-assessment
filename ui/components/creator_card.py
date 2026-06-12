import streamlit as st


def render_creator_result(result):

    st.subheader("Selected Creators")

    for creator in result["selected_creator_ids"]:
        st.success(creator)

    st.metric(
        "Campaign Cost",
        f"{result['total_actual_cost']:,.2f}"
    )

    st.metric(
        "Campaign Score",
        f"{result['optimized_synergy_score']:,.2f}"
    )
