import streamlit as st


def render_compliance_result(result):
    semantic_result = result.get("semantic_result", {})
    reason = result.get("reason") or semantic_result.get("reason", "No reason returned")

    if result["is_compliant"]:
        st.success("✅ Content Approved")
    else:
        st.error("❌ Content Rejected")

    st.subheader("Reason")
    st.write(reason)

    st.subheader("Keyword Violations")

    violations = result.get("keyword_violations", [])

    if violations:
        for item in violations:
            if isinstance(item, dict):
                st.warning(
                    f"{item.get('rule')} matched '{item.get('matched_token')}' "
                    f"at position {item.get('position')}: {item.get('context')}"
                )
            else:
                st.warning(item)
    else:
        st.info("No keyword violations found")
