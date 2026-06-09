"""Generate PRESENTATION.pdf describing the project for a presentation."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, black
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, KeepTogether
)
from reportlab.lib.enums import TA_LEFT
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "PRESENTATION.pdf")

styles = getSampleStyleSheet()
ACCENT = HexColor("#7c5cff")
DIM = HexColor("#4b5563")

H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=22, leading=28,
                   textColor=ACCENT, spaceAfter=12, spaceBefore=6)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=15, leading=20,
                   textColor=black, spaceAfter=8, spaceBefore=14)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=12, leading=16,
                   textColor=ACCENT, spaceAfter=4, spaceBefore=8)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10.5, leading=15,
                      textColor=black, spaceAfter=6, alignment=TA_LEFT)
BULLET = ParagraphStyle("Bullet", parent=BODY, leftIndent=14, bulletIndent=2)
SMALL = ParagraphStyle("Small", parent=BODY, fontSize=9, textColor=DIM)
TITLE = ParagraphStyle("Title", parent=styles["Title"], fontSize=34, leading=40,
                       textColor=ACCENT, spaceAfter=8)
SUBTITLE = ParagraphStyle("Subtitle", parent=BODY, fontSize=14, textColor=DIM,
                          alignment=TA_LEFT, spaceAfter=4)


def p(text, style=BODY): return Paragraph(text, style)


def bullets(items):
    return [Paragraph(f"• {it}", BULLET) for it in items]


def section(title, body_blocks):
    return [p(title, H2), *body_blocks, Spacer(1, 6)]


def tool_table(rows):
    data = [["Tool", "Role", "Why this one"]]
    data.extend(rows)
    t = Table(data, colWidths=[3.6*cm, 4.6*cm, 8.6*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), ACCENT),
        ("TEXTCOLOR", (0,0), (-1,0), HexColor("#ffffff")),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 6),
        ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [HexColor("#f5f6fa"), HexColor("#ffffff")]),
        ("GRID", (0,0), (-1,-1), 0.4, HexColor("#dddddd")),
    ]))
    return t


story = []

# --- Cover ---
story += [
    Spacer(1, 4*cm),
    p("Lumen", TITLE),
    p("AI Video Summarizer — Project Presentation", SUBTITLE),
    Spacer(1, 0.6*cm),
    p("A local-first web app that turns any video or audio file into five different "
      "AI-generated summaries — meeting minutes, podcast notes, lecture notes, "
      "interview highlights, and a general overview — using only open-source models "
      "running on the user's own machine.", BODY),
    PageBreak(),
]

# --- 1. What it does ---
story += [
    p("1. What the project does", H1),
    p("Lumen is a self-contained web application. The user drops a video or audio "
      "file into the browser, and the system:", BODY),
    *bullets([
        "Transcribes the audio track using a local Whisper model (no internet required).",
        "Sends the transcript to a local Llama LLM five times, each with a different prompt, to produce five distinct summary styles.",
        "Saves every output as a .md file plus the raw transcript, packaged into a downloadable .zip.",
        "Shows the summaries inline in a tabbed UI with copy and individual-download buttons.",
    ]),
    p("Nothing leaves the machine. There are no API keys, no cloud accounts, "
      "no per-token costs.", BODY),
    Spacer(1, 0.4*cm),
    p("The five summary types", H3),
    *bullets([
        "<b>Overview</b> — a concise, general summary of the main points.",
        "<b>Meeting Minutes</b> — structured minutes with decisions and action items.",
        "<b>Podcast Summary</b> — episode highlights and key discussion points.",
        "<b>Lecture Notes</b> — organized notes with concepts and examples.",
        "<b>Interview Highlights</b> — notable quotes and main insights.",
    ]),
    PageBreak(),
]

# --- 2. Architecture ---
story += [
    p("2. How it works (architecture)", H1),
    p("The app is split cleanly into three local processes:", BODY),
    p("Frontend (browser)", H3),
    *bullets([
        "Built with SvelteKit + TypeScript, served by Vite at http://localhost:5173.",
        "Single page: drag-and-drop upload, live progress bar, tabbed summary viewer, "
        "dark/light theme toggle, copy-to-clipboard, individual file downloads, full .zip download.",
    ]),
    p("Backend (FastAPI server, port 8000)", H3),
    *bullets([
        "<b>POST /upload</b> — receives the file, kicks off background processing, returns immediately.",
        "<b>GET /status</b> — polled by the frontend; reports {status, progress, message}.",
        "<b>GET /results</b> — returns the transcript and all five summaries as JSON when ready.",
        "<b>GET /download</b> — streams the final .zip archive.",
    ]),
    p("Processing pipeline", H3),
    *bullets([
        "1. File saved to /tmp.",
        "2. <b>faster-whisper</b> transcribes the file locally on CPU (int8 quantized, base model).",
        "3. The transcript is sent to <b>Ollama</b> running <b>llama3.2:1b</b> five times — once per summary type — each with a tailored system prompt.",
        "4. Each summary is written to a .md file in an output folder, alongside the raw transcript.",
        "5. The folder is zipped and exposed via /download.",
    ]),
    PageBreak(),
]

# --- 3. Tools used ---
story += [
    p("3. Tools used", H1),
    tool_table([
        ["faster-whisper", "Speech-to-text (transcription)",
         "CTranslate2-based reimplementation of OpenAI Whisper. ~4× faster than the reference implementation on CPU, supports int8 quantization, runs offline. Drop-in replacement for the cloud-based WhisperX the project originally used."],
        ["Ollama + llama3.2:1b", "Local LLM for summarization",
         "Ollama provides a one-command server that hosts open-weight LLMs over a local HTTP API. llama3.2:1b is Meta's 1.3 GB instruction-tuned model — small enough to run on a CPU-only laptop, capable enough to write structured summaries."],
        ["FastAPI", "Backend HTTP framework",
         "Async-first Python framework with built-in OpenAPI docs, dependency injection, and BackgroundTasks. Minimal boilerplate; ideal for an internal-tool style API."],
        ["Uvicorn", "ASGI server",
         "Standard production-grade ASGI server for FastAPI. Handles concurrent requests so progress polling doesn't block the upload pipeline."],
        ["SvelteKit + Vite", "Frontend framework + dev server",
         "Svelte compiles components to plain JS at build time — no virtual DOM overhead, smaller bundles, simpler state model than React. Vite gives instant HMR during development."],
        ["FFmpeg", "Media decoding",
         "Industry-standard media library; faster-whisper uses it internally to decode arbitrary video/audio formats into PCM."],
        ["PyYAML", "Configuration",
         "Human-editable config file (config/config.yaml) for model names and ports — no recompilation needed to change settings."],
        ["reportlab", "PDF generation (for this document)",
         "Pure-Python PDF library, no external binaries. Used to generate this presentation file from a script."],
    ]),
    PageBreak(),
]

# --- 4. Why these and not the alternatives ---
story += [
    p("4. Design choices: why these tools, not alternatives", H1),

    p("Transcription: faster-whisper vs the alternatives", H3),
    *bullets([
        "<b>OpenAI Whisper API (cloud)</b> — fast but requires an API key, internet, and per-minute payment. Privacy-hostile for sensitive recordings.",
        "<b>Original Whisper (openai/whisper, PyTorch)</b> — works offline but is 3–4× slower than faster-whisper on the same model, and uses more RAM.",
        "<b>WhisperX (Replicate)</b> — what this project originally used. Required AWS S3 + Replicate API key + HuggingFace token. Removed entirely because it added three cloud dependencies for no quality gain on short videos.",
        "<b>Vosk / Coqui</b> — fully offline but noticeably less accurate than Whisper on real-world audio.",
        "<b>Chosen: faster-whisper</b> — best accuracy/speed tradeoff for a CPU-only local app.",
    ]),

    p("Summarization: Ollama + Llama vs the alternatives", H3),
    *bullets([
        "<b>Anthropic Claude API</b> — highest quality, but paid, online, requires a key. The project originally used this; replaced because the user wanted zero-cost.",
        "<b>OpenAI GPT-4 API</b> — same drawbacks as Claude (paid, online).",
        "<b>llama.cpp directly</b> — works, but you have to manage model files, server lifecycle, and prompt formatting yourself. Ollama is a thin wrapper around llama.cpp that handles all of that with one command.",
        "<b>LM Studio</b> — GUI-only; hard to script.",
        "<b>vLLM / TGI</b> — production-grade GPU inference servers; overkill for a single-user laptop app.",
        "<b>Chosen: Ollama with llama3.2:1b</b> — one-command install, REST API on localhost:11434, smallest capable Meta model that fits in ~1.3 GB.",
    ]),

    p("Backend: FastAPI vs the alternatives", H3),
    *bullets([
        "<b>Flask</b> — simpler, but synchronous by default. Long-running transcription jobs would block other requests without manual threading.",
        "<b>Django</b> — far too heavy; built for full CRUD apps with ORM and admin.",
        "<b>Node.js (Express)</b> — would force splitting language ecosystems; faster-whisper and Ollama Python clients are first-class in Python.",
        "<b>Chosen: FastAPI</b> — async, type-checked, BackgroundTasks built in, swagger docs free.",
    ]),

    p("Frontend: SvelteKit vs the alternatives", H3),
    *bullets([
        "<b>React (Next.js)</b> — most popular, but more boilerplate, larger bundles, and a less ergonomic state model for a single-page tool.",
        "<b>Vue</b> — comparable to Svelte, but Vue still ships a runtime; Svelte compiles it away.",
        "<b>Plain HTML + vanilla JS</b> — viable for something this small, but reactive UI (live progress, tabs, toggles) is much more readable in Svelte.",
        "<b>Chosen: SvelteKit</b> — already configured in the upstream project; smallest, fastest output for a UI of this size.",
    ]),
    PageBreak(),
]

# --- 5. UI features ---
story += [
    p("5. Frontend features", H1),
    *bullets([
        "<b>Drag-and-drop upload</b> with hover state and file preview (name, size).",
        "<b>Live progress card</b> — polls /status every 1.5s, animated gradient progress bar, elapsed timer.",
        "<b>Five-tab result viewer</b> — switch between summaries instantly; transcript shown in monospace for readability.",
        "<b>Per-summary actions</b> — copy to clipboard, download as .md, or download the entire bundle as .zip.",
        "<b>Theme toggle</b> — dark/light mode with persistence in localStorage.",
        "<b>Responsive design</b> — works on phones and ultrawide monitors.",
        "<b>Subtle gradient backdrop</b> — radial-gradient accents in dark mode for a modern feel without sacrificing legibility.",
    ]),
    PageBreak(),
]

# --- 6. Limitations + future ---
story += [
    p("6. Limitations & possible improvements", H1),
    p("Current limitations", H3),
    *bullets([
        "CPU-only inference — a 10-minute video takes a few minutes to fully process.",
        "llama3.2:1b is a small model; output quality is below GPT-4 / Claude. Larger models (8B+) would help if RAM allows.",
        "Single-job at a time — the current design uses module-level globals to track state, so concurrent uploads would clobber each other.",
        "No persistence — results are lost when the server restarts.",
        "Clip generation (auto-cutting key moments with FFmpeg) was disabled to keep processing fast; could be re-enabled with a flag.",
    ]),
    p("Possible improvements", H3),
    *bullets([
        "GPU acceleration via CUDA-enabled faster-whisper and Ollama (5–20× speedup).",
        "Job queue (Redis + RQ or simple SQLite) to support multiple concurrent users.",
        "Speaker diarization (already supported by WhisperX) for multi-speaker recordings.",
        "Export to PDF/DOCX, not just .md.",
        "Browser-based recording (record audio in-page, send to backend) — no upload needed.",
        "Re-enable AI clip cutting using LLM topic-extraction + FFmpeg.",
    ]),
    PageBreak(),
]

# --- 7. How to run ---
story += [
    p("7. How to run the project", H1),
    p("Prerequisites", H3),
    *bullets([
        "Python 3.10+, Node.js 18+, FFmpeg installed system-wide.",
        "Ollama installed (curl -fsSL https://ollama.com/install.sh | sh) and the model pulled (ollama pull llama3.2:1b).",
    ]),
    p("Steps", H3),
    *bullets([
        "1. Activate the venv: <font face='Courier'>source .venv/bin/activate</font>",
        "2. Start the backend: <font face='Courier'>python backend/server.py</font> (port 8000).",
        "3. Start the frontend: <font face='Courier'>cd frontend && npm run dev</font> (port 5173).",
        "4. Make sure Ollama is running: <font face='Courier'>curl localhost:11434</font> should respond.",
        "5. Open <font face='Courier'>http://localhost:5173</font> in a browser.",
    ]),
    Spacer(1, 0.5*cm),
    p("Configuration", H3),
    p("Edit <font face='Courier'>config/config.yaml</font> to change the Whisper model size "
      "(<font face='Courier'>tiny</font>/<font face='Courier'>base</font>/<font face='Courier'>small</font>"
      "/<font face='Courier'>medium</font>) or the Ollama model.", BODY),
    Spacer(1, 1*cm),
    p("— End of document —", SMALL),
]

doc = SimpleDocTemplate(OUT, pagesize=A4,
                        leftMargin=2*cm, rightMargin=2*cm,
                        topMargin=1.8*cm, bottomMargin=1.8*cm,
                        title="Lumen — Project Presentation")
doc.build(story)
print(f"Wrote {OUT}")
