
def probability_card(label, value, note=""):

    value = max(0.0, min(1.0, float(value)))

    percentage = round(value * 100)

    st.markdown(f"### {label}")

    st.markdown(
        f"<h2 style='color:#22c55e'>{percentage}%</h2>",
        unsafe_allow_html=True
    )

    st.progress(value, text=f"Gol olasılığı: %{percentage}")

    if note:
        st.caption(note)

