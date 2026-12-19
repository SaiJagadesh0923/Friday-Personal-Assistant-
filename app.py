import streamlit as st
from google import genai

st.set_page_config(page_title="Friday Voice Assistant")
st.title("Friday Voice Assistant")

api_key = st.text_input(
    "Enter Gemini API Key", type="password"
)

if api_key:
  client = genai.Client(api_key=api_key)

  audio_value = st.audio_input("Speak to Friday")

  if audio_value:
    st.write("Processing...")
    try:
      response = client.models.generate_content(
          model="gemini-3.1-flash-lite",
          contents=[
              audio_value.getvalue(),
              (
                  "Please answer the user's spoken question directly and"
                  " concisely."
              ),
          ],
      )
      st.write(response.text)
    except Exception as e:
      st.error(f"Error: {e}")
