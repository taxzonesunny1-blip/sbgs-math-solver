import streamlit as st
from streamlit_drawable_canvas import st_canvas
from PIL import Image
import os
import hashlib
from google import genai
import speech_recognition as sr

# Page Setup
st.set_page_config(page_title="SBGS MATHS SOLVER SMART AI", layout="wide")

# Header with School Logo
col1, col2 = st.columns([1, 5])
with col1:
    if os.path.exists("logo.png"):
        st.image("logo.png", width=110)
with col2:
    st.title("SBGS MATHS SOLVER SMART AI")
    st.caption("Draw on the touchscreen or speak your math problem — it solves automatically.")

# Put your Gemini API Key directly here
api_key = st.secretsAQ.Ab8RN6KBe90V7oFza0HTTdSuYa8njlnesZaYN6BvA_gUaXSD0Q

client = genai.Client(api_key=api_key)

# Sidebar for Mode Selection
st.sidebar.header("Settings")
mode = st.sidebar.radio("Choose Input Mode:", ["Touchscreen Drawing Mode", "Voice Recognition Mode"])

# MODE 1: TOUCHSCREEN DRAWING (AUTO-SOLVE)
if mode == "Touchscreen Drawing Mode":
    st.subheader("Draw Your Math Problem Below")
    stroke_width = st.sidebar.slider("Pen Thickness:", 2, 15, 5)

    # Create a side-by-side layout: Canvas on left, Live Solution on right
    board_col, answer_col = st.columns([3, 2])

    with board_col:
        canvas_result = st_canvas(
            fill_color="rgba(255, 255, 255, 1)",
            stroke_width=stroke_width,
            stroke_color="#000000",
            background_color="#FFFFFF",
            height=400,
            width=650,
            drawing_mode="freedraw",
            update_streamlit=True,
            key="canvas",
        )

    with answer_col:
        st.markdown("### Live AI Solution")
        # Check if user has drawn anything on the canvas
        if canvas_result.json_data is not None and len(canvas_result.json_data["objects"]) > 0:
            img = Image.fromarray(canvas_result.image_data.astype("uint8"), "RGBA").convert("RGB")
            
            # Avoid calling Gemini repeatedly if the drawing hasn't changed
            img_hash = hashlib.md5(img.tobytes()).hexdigest()
            if st.session_state.get("last_hash") != img_hash:
                with st.spinner("Reading & solving..."):
                    prompt = (
                        "Read the handwritten math problem in this image carefully. "
                        "If the equation looks incomplete (for example, ends with '+' or '=' with nothing after it), "
                        "say 'Keep writing...' and show what you see so far. "
                        "Otherwise, state the recognized problem and give a clear step-by-step solution."
                    )
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=[img, prompt]
                    )
                    st.session_state["last_hash"] = img_hash
                    st.session_state["last_answer"] = response.text

            if "last_answer" in st.session_state:
                st.markdown(st.session_state["last_answer"])
        else:
            st.session_state.pop("last_hash", None)
            st.session_state.pop("last_answer", None)
            st.info("Start writing any math problem on the board — the solution will appear here automatically.")

# MODE 2: VOICE RECOGNITION
elif mode == "Voice Recognition Mode":
    st.subheader("Speak Your Math Problem")
    st.write("Click the microphone icon below, clearly say your math question (e.g., 'Solve 2x plus 5 equals 15'), and stop recording.")
    
    audio_file = st.audio_input("Record your voice")
    
    if audio_file is not None:
        with st.spinner("Converting voice to text and solving..."):
            with open("temp_audio.wav", "wb") as f:
                f.write(audio_file.getbuffer())
            
            recognizer = sr.Recognizer()
            with sr.AudioFile("temp_audio.wav") as source:
                audio_data = recognizer.record(source)
                try:
                    spoken_text = recognizer.recognize_google(audio_data)
                    st.info(f"**Recognized Question:** {spoken_text}")
                    
                    prompt = (
                        f"Solve this spoken math problem step-by-step in simple language: {spoken_text}"
                    )
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt
                    )
                    st.success("Solution Ready!")
                    st.markdown(response.text)
                except sr.UnknownValueError:
                    st.error("Could not understand the audio. Please speak clearly and try again.")
                except sr.RequestError:
                    st.error("Could not connect to the speech recognition service. Check your internet.")
