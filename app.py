import streamlit as st
from google import genai

st.set_page_config(page_title="Friday Personal Assistant")
st.title("Friday Personal Assistant")

api_key = st.text_input("Enter Gemini API Key", type="password")

if api_key:
    client = genai.Client(api_key=api_key)
    prompt = st.text_input("How can I help you today?")

    if st.button("Ask") and prompt:
        response = client.models.generate_content_stream(
            model="gemini-1.5-flash",
            contents=prompt,
        )
        st.write(response)
