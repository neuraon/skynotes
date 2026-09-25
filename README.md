# ☁ Skynotes by Neuraon

> **100% Offline Desktop Word Processor & Note-Taking App with Local GGUF AI Intelligence**  
> Built entirely with **Python & PyQt6**. Zero cloud dependencies, zero external APIs, and zero telemetry.

---

## 🌟 Features

- 📝 **Word-Class Document Editor & Floating Formatting Bubble:**
  - **Floating Selection Bubble**: Highlight any text in your document to immediately see a floating Notion/Word-style mini-bar:
    - **`B`**: Instant Bold toggle.
    - **`I`**: Instant Italic toggle.
    - **`U`**: Instant Underline toggle.
    - **`🔗`**: Quick Hyperlink insertion.
  - Realistic clean document paper canvas with title input and auto-calculated stats.
  - Full Word-style formatting ribbon with font family, size, bold, italic, underline, strikethrough.
  - Text foreground colors and highlighter palettes.
  - **Compact 4-Box Square Grids**:
    - **Text Formatting Square**: Bold (`B`), Italic (`I`), Underline (`U`), Strikethrough (`S`).
    - **Alignment Square**: Left (`⇤`), Center (`≡`), Right (`⇥`), Justify (`≣`).
    - **Lists Square**: Bulleted (`•`), Numbered (`1.`), Checklist (`☑`), Alphabetical (`a.`).
  - **Table Insertion** (custom rows and columns).
  - Realistic document page canvas with auto-calculated stats and Word-style Zoom controls (50%–200%, slider, Ctrl+Wheel, shortcuts).

- 🗂 **Local Notes & Folder Management:**
  - Fast SQLite-backed offline storage.
  - Hierarchical folder navigation & "All Notes" view.
  - Live instant search across titles and note contents.
  - Pin important notes to the top.
  - Automatic background saving as you type.

- 🤖 **100% Offline Local GGUF AI Assistant:**
  - Powered by `llama-cpp-python`.
  - Runs any quantized `.gguf` model file directly on your local CPU or GPU.
  - **Non-blocking streaming generation**: UI never freezes while the model generates text.
  - **Document Context Awareness**: AI reads your current note to answer questions or generate content.
  - **One-Click Smart Presets**:
    - ⚡ *Summarize Note*
    - ✍️ *Continue Writing*
    - 📝 *Fix Grammar & Polish*
    - 💡 *Extract Action Items*
  - **Insert into Document**: Append or insert AI answers straight into your document with one click.

- 📄 **Export Options:**
  - Export to formatted vector **PDF**.
  - Export to standalone styled **HTML**.
  - Export to plain text.

---

## 🚀 Quick Start

### 1. Install Dependencies

Open PowerShell or Command Prompt in this folder and install:

```bash
pip install -r requirements.txt
```

> **Note for GGUF Acceleration:**  
> If you wish to install pre-built wheels for `llama-cpp-python`:
> - **CPU only:**
>   ```bash
>   pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
>   ```
> - **NVIDIA CUDA (GPU accelerated):**
>   ```bash
>   pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121
>   ```

### 2. Launch Skynotes

```bash
python main.py
```

---

## 🧠 Recommended GGUF Models (100% Free & Offline)

You can use any `.gguf` model downloaded from Hugging Face. Here are top recommended lightweight models for smooth CPU/GPU performance:

1. **Llama-3.2-3B-Instruct (Q4_K_M)** (~2.0 GB) — Fast, intelligent, and low RAM usage.
2. **Qwen2.5-3B-Instruct (Q4_K_M)** (~2.1 GB) — Outstanding multilingual reasoning and writing capabilities.
3. **Phi-3.5-mini-instruct (Q4_K_M)** (~2.2 GB) — Exceptional code and analytical performance from Microsoft.
4. **Mistral-7B-Instruct-v0.3 (Q4_K_M)** (~4.3 GB) — Flagship 7B quality for higher memory systems.

Simply download the `.gguf` file to your computer, click **"⚙️ Model"** in Skynotes, and select the file!

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl + N` | Create a new note |
| `Ctrl + S` | Force save current note |
| `Ctrl + P` | Export note to PDF |
| `Ctrl + M` | Open GGUF Model Manager |
| `Ctrl + Shift + A` | Toggle AI Assistant sidebar |
| `Ctrl + B` | Bold selected text |
| `Ctrl + I` | Italic selected text |
| `Ctrl + U` | Underline selected text |
| `Ctrl + Z` | Undo |
| `Ctrl + Y` | Redo |
| `Ctrl + +` / `Ctrl + =` | Zoom In (Symmetrical centered zoom) |
| `Ctrl + -` | Zoom Out |
| `Ctrl + 0` | Reset Zoom to 100% |
| `Ctrl + Wheel` | Smooth Zoom In / Out |

---

## 🔒 Privacy & Offline Guarantee

Skynotes makes **zero network requests**. All note data is stored locally in `~/.skynotes/skynotes.db` on your computer, and the AI model runs strictly in-memory using local hardware.

---

Crafted by **[Neuraon](https://github.com/neuraon)**
