# CANLI SKOR
col1, col2, col3 = st.columns([2, 1, 2])

with col1:
    st.metric("EV SAHİBİ", home)

with col2:
    st.metric("SKOR", f"{home_goals} - {away_goals}")

    elapsed = fixture.get("fixture", {}).get("status", {}).get("elapsed")

    if elapsed is not None:
        st.markdown(f"**⏱️ {elapsed}. dakika**")
    else:
        st.caption("Dakika bilgisi alınamadı")

with col3:
    st.metric("DEPLASMAN", away)
