import streamlit as st
from google import genai

st.set_page_config(
    page_title="FRIDAY Personal Assistant",
    page_icon="🤖",
    layout="centered"
)

st.title("🤖 FRIDAY Personal Assistant")
st.caption("Your personal AI assistant")

api_key = st.text_input(
    "Enter Gemini API Key",
    type="password"
)

if api_key:
    client = genai.Client(api_key=api_key)

    prompt = st.text_area(
        "How can I help you today?"
    )

    if st.button("Ask FRIDAY", type="primary"):
        if prompt.strip():

            def generate_response():
                response = client.models.generate_content_stream(
                    model="gemini-3.1-flash-lite",
                    contents=prompt
                )

                for chunk in response:
                    if chunk.text:
                        yield chunk.text

            try:
                with st.spinner("FRIDAY is thinking..."):
                    st.write_stream(generate_response())

            except Exception as e:
                st.error(
                    "FRIDAY is temporarily unavailable. "
                    "Please try again."
                )
                st.caption(f"Technical details: {e}")

        else:
            st.warning("Please enter a question.")
