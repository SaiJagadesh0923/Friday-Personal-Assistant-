import streamlit as st
import time
from google import genai

st.set_page_config(page_title="Friday Personal Assistant")
st.title("Friday Personal Assistant")

api_key = st.text_input(
    "Enter Gemini API Key", type="password"
)

if api_key:
  client = genai.Client(api_key=api_key)
  prompt = st.text_input("How can I help you today?")

  if st.button("Ask") and prompt:
    max_retries = 3

    for attempt in range(max_retries):
      try:
        response = client.models.generate_content_stream(
            model="gemini-1.5-flash",
            contents=prompt,
        )
        st.write_stream(response)
        break
      except Exception as e:
        if "503" in str(e) or "UNAVAILABLE" in str(e):
          if attempt < max_retries - 1:
            st.warning(
                f"సర్వర్ బిజీగా ఉంది... మరో ప్రయత్నం ({attempt+1}"
                f"/{max_retries})"
            )
            time.sleep(2)
          else:
            st.error(
                "సర్వర్ అందుబాటులోకి రాలేదు. దయచేసి కాసేపు ఆగి మళ్ళీ"
                " ప్రయత్నించండి."
            )
        else:
          st.error(f"ఏదో పొరపాటు జరిగింది: {e}")
          break
