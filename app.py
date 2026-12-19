import io
import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS

st.set_page_config(page_title="Friday Personal Assistant")
st.title("Friday Personal Assistant")

api_key = st.text_input("Enter Gemini API Key", type="password")


def speak_text(text):
  if text:
    tts = gTTS(text=text, lang="en")
    audio_fp = io.BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    st.audio(audio_fp, format="audio/mp3")


if api_key:
  client = genai.Client(api_key=api_key)

  tab1, tab2 = st.tabs(["Text Assistant", "Voice Assistant"])

  with tab1:
    prompt = st.text_input("Ask something...", key="text_input")
    if st.button("Ask") and prompt:
      with st.spinner("Thinking..."):
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
        )
        st.write(response.text)
        speak_text(response.text)

  with tab2:
    audio_value = st.audio_input("Speak to Friday")
    if audio_value:
      with st.spinner("Listening and thinking..."):
        audio_bytes = audio_value.getvalue()
        mime_type = getattr(audio_value, "type", None) or "audio/wav"

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                "Please answer directly and concisely.",
            ],
        )
        st.write(response.text)
        speak_text(response.text)
