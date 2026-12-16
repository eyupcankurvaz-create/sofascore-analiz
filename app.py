
def show_bar(label, probability):
    probability = max(0.0, min(1.0, float(probability)))
    percent = round(probability * 100)

    st.markdown(
        f"""
        <div style="margin: 12px 0 20px 0;">
            <div style="font-size:17px; font-weight:bold; margin-bottom:8px;">
                {label} — %{percent}
            </div>
            <div style="
                width:100%;
                height:22px;
                background-color:#263238;
                border-radius:12px;
                overflow:hidden;
            ">
                <div style="
                    width:{percent}%;
                    height:22px;
                    background-color:#00c853;
                    border-radius:12px;
                "></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
