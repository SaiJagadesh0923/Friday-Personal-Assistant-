import google.generativeai as genai

st.set_page_config(page_title="Friday Personal Assistant")
st.title("Friday Personal Assistant")

api_key = st.text_input("Enter Gemini API Key", type="password")

if api_key:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-pro')

    prompt = st.text_input("How can I help you today?")
    if st.button("Ask"):
        if prompt:
            response = model.generate_content(prompt)
            st.write(response.text)
