import os
import shutil
import time

from pydantic import BaseModel
from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from groq import Groq
import edge_tts

# --------------------------------------------------------
# Environment
# --------------------------------------------------------

load_dotenv()

groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

app = FastAPI(title="Conversational AI Assistant")

# Serve CSS, JS, and Audio files
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/recordings", StaticFiles(directory="recordings"), name="recordings")

# HTML templates
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )

@app.post("/upload")
async def upload_audio(file: UploadFile = File(...)):
    try:
        os.makedirs("recordings", exist_ok=True)
        audio_path = "recordings/input.webm"

        with open(audio_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # -------------------------
        # Whisper STT
        # -------------------------
        with open(audio_path, "rb") as audio:
            transcript = groq_client.audio.transcriptions.create(
                file=audio,
                model="whisper-large-v3-turbo",
                response_format="text",
                language="en",
                temperature=0
            )

        transcript = transcript.strip()

        return JSONResponse({
            "success": True,
            "transcript": transcript
        })

    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        })

# -------------------------
# The Brain & Voice (LLM + TTS)
# -------------------------

class ChatRequest(BaseModel):
    text: str

@app.post("/respond")
async def generate_response(request: ChatRequest):
    try:
        # 1. LLM
        llm_response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are a helpful, concise voice assistant."},
                {"role": "user", "content": request.text}
            ]
        )
        assistant_text = llm_response.choices[0].message.content

        # 2. TTS
        output_path = "recordings/response.mp3"
        communicate = edge_tts.Communicate(assistant_text, "en-US-EmmaMultilingualNeural")
        await communicate.save(output_path)

        # Return JSON containing BOTH the text and the audio link
        return JSONResponse({
            "success": True,
            "answer": assistant_text,
            "audio_url": f"/recordings/response.mp3?t={time.time()}"
        })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)