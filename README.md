# Skynotes by Neuraon

<p align="center">
  <img src="app/ui/assets/skynotes-app-icon.png" alt="Skynotes Logo" width="128" height="128" />
</p>

<p align="center">
  <strong>100% Offline Desktop Word Processor and Note-Taking System with Embedded Local GGUF AI</strong>
</p>

<p align="center">
  <a href="#features"><img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-blue?style=flat-square" alt="Platform" /></a>
  <a href="#system-requirements"><img src="https://img.shields.io/badge/Python-3.10%20--%203.13-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python Version" /></a>
  <a href="#project-architecture"><img src="https://img.shields.io/badge/UI-PyQt6-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PyQt6" /></a>
  <a href="#local-ai-engine"><img src="https://img.shields.io/badge/AI%20Engine-llama--cpp--python-orange?style=flat-square" alt="llama-cpp-python" /></a>
  <a href="#privacy-and-security"><img src="https://img.shields.io/badge/Privacy-100%25%20Local%20%26%20Zero%20Telemetry-success?style=flat-square" alt="Zero Telemetry" /></a>
</p>

---

## Download Pre-built Windows Installer (.exe)

Download the pre-built Windows installer directly:

- **[Download SkyNotes for Windows (.exe)](https://drive.google.com/uc?export=download&id=1sLL4aOifWkh_tp7_x6fmpc94u_-BTBS4)**

---

## Table of Contents

- [Overview](#overview)
- [Key Differentiators](#key-differentiators)
- [Features](#features)
  - [Word-Class Document Canvas](#word-class-document-canvas)
  - [Notion-Style Selection Bubble](#notion-style-selection-bubble)
  - [Rich-Text Ribbon & Formatting Grids](#rich-text-ribbon--formatting-grids)
  - [Offline Predictive Typing & Autocomplete](#offline-predictive-typing--autocomplete)
  - [Hierarchical Notebook & SQLite Storage](#hierarchical-notebook--sqlite-storage)
  - [Native Document Format (.nt) & Vector Export](#native-document-format-nt--vector-export)
  - [Local GGUF AI Writing Assistant](#local-gguf-ai-writing-assistant)
- [UI Architecture](#ui-architecture)
- [Privacy and Security Guarantees](#privacy-and-security-guarantees)
- [System Requirements](#system-requirements)
- [Installation and Setup](#installation-and-setup)
  - [Prerequisites](#prerequisites)
  - [Step 1: Clone Repository](#step-1-clone-repository)
  - [Step 2: Virtual Environment](#step-2-virtual-environment)
  - [Step 3: Install Core Dependencies](#step-3-install-core-dependencies)
  - [Step 4: Configure Hardware-Accelerated GGUF Wheels](#step-4-configure-hardware-accelerated-gguf-wheels)
  - [Step 5: Run Skynotes](#step-5-run-skynotes)
- [Local GGUF AI Configuration](#local-gguf-ai-configuration)
  - [Recommended Models](#recommended-models)
  - [Configuring the Model](#configuring-the-model)
  - [Document-Aware Prompt Actions](#document-aware-prompt-actions)
- [Keyboard Shortcuts](#keyboard-shortcuts)
- [Project Architecture](#project-architecture)
- [Development Guide](#development-guide)
  - [Environment Setup](#environment-setup)
  - [Running Unit Tests](#running-unit-tests)
  - [Code Quality & Linting](#code-quality--linting)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License and Acknowledgments](#license-and-acknowledgments)

---

## Overview

**Skynotes by Neuraon** is a privacy-first, offline desktop word processor and note management platform built with **Python 3** and **PyQt6**. It bridges the gap between conventional desktop office suites and modern AI-powered writing environments.

Mainstream document software frequently demands continuous internet connectivity, uploads confidential drafts to remote cloud servers, and relies on proprietary, paid API endpoints for intelligent features. Skynotes provides a distraction-free writing environment that operates **100% locally on your machine**. All notes, folder structures, configurations, and large language model inferences execute entirely on your local hardware.

### Target Audience
- **Researchers and Technical Writers**: Author comprehensive reports with rich formatting, mathematical sub/superscripts, custom page borders, and vector PDF exports.
- **Privacy-Conscious Professionals**: Draft contracts, medical records, proprietary business strategies, and private notes without data ever leaving the workstation.
- **Students and Creators**: Take advantage of distraction-free writing, hierarchical folder management, and an on-device AI partner that does not require an active Wi-Fi connection.

---

## Key Differentiators

| Feature | Skynotes | Cloud Note Apps (Notion, Google Docs) | Conventional Word Processors |
| :--- | :---: | :---: | :---: |
| **Data Residency** | **100% Local (SQLite & .nt)** | Remote Cloud / Proprietary DB | Local Filesystem |
| **Telemetry & Tracking** | **Zero / None** | Extensive Analytics & Logging | Vendor Telemetry |
| **AI Intelligence** | **Local GGUF (CPU/GPU)** | Cloud APIs (Vendor Data Usage) | None / Cloud Copilots |
| **Network Requirement** | **None (Fully Offline)** | Mandatory Internet | Offline Capable |
| **Document Portability** | **Self-Contained `.nt` ZIP** | Proprietary Exports | `.docx` / `.odt` |
| **Predictive Completion** | **Sub-millisecond SymSpell** | Remote Suggestions | Basic Spellcheck |

---

## Features

### Word-Class Document Canvas
- **Realistic A4 Page Viewport**: Content is rendered within a scaled A4 page canvas ($210 \times 297\text{ mm}$) featuring standardized $25\text{ mm}$ ($1\text{ in}$) document margins.
- **Dynamic Centered Zoom Engine**: Scale the document canvas from **50% to 200%** with sub-pixel precision. Zooming is anchored to the document center using mouse wheel gestures (<kbd>Ctrl</kbd> + <kbd>Scroll</kbd>), keyboard shortcuts (<kbd>Ctrl</kbd> + <kbd>+</kbd>, <kbd>Ctrl</kbd> + <kbd>-</kbd>, <kbd>Ctrl</kbd> + <kbd>0</kbd>), or the status bar slider.
- **Document Page Borders**: Configurable decorative and structural borders supporting Solid, Dotted, Dashed, Double, and Dash-Dot patterns with custom hex colors and stroke weights.
- **Document Metadata & Statistics**: Live character count, word count, reading time estimation, and pagination status displayed continuously in the footer.

### Notion-Style Selection Bubble
- Highlighting any text block immediately invokes an interactive floating mini-toolbar directly adjacent to the cursor:
  - **`B`**: Toggle bold formatting
  - **`I`**: Toggle italic formatting
  - **`U`**: Toggle underline formatting
  - **`🔗`**: Insert or edit hyperlink with safe protocol validation
  - **Text & Highlight Colors**: Instant palette dropdown for foreground and background marks
  - **✨ AI Actions**: Direct shortcut to polish, humanize, rewrite, or summarize the highlighted text

### Rich-Text Ribbon & Formatting Grids
- **Typography & Font Control**: Full access to installed system typefaces, standard point sizes (6 pt to 72 pt), and real-time font family previewing.
- **Structured 4-Box Square Grids**:
  - **Text Styling Box**: Bold (<kbd>B</kbd>), Italic (<kbd>I</kbd>), Underline (<kbd>U</kbd>), Strikethrough (<kbd>S</kbd>), Subscript ($X_2$), and Superscript ($X^2$).
  - **Alignment Box**: Align Left (<kbd>⇤</kbd>), Center (<kbd>≡</kbd>), Align Right (<kbd>⇥</kbd>), and Full Justify (<kbd>≣</kbd>).
  - **Lists Box**: Bulleted lists (<kbd>•</kbd>), Numbered lists (<kbd>1.</kbd>), Interactive Checklists (<kbd>☑</kbd>), and Alpha lists (<kbd>a.</kbd>).
- **Tabular Data Insertion**: Native rich-text tables with custom row and column configurations, background zebra striping, and cell padding.

### Offline Predictive Typing & Autocomplete
- Powered by a local **SymSpell** 82,000+ word English frequency corpus (`app/core/word_suggestions.py`).
- Operates at sub-millisecond prefix-completion lookup speeds.
- As you type, inline suggestions appear non-intrusively. Press <kbd>Tab</kbd> or <kbd>Enter</kbd> to accept completions, minimizing repetitive typing fatigue completely offline.

### Hierarchical Notebook & SQLite Storage
- **Transactional SQLite Database**: Notes and folders persist to `~/.skynotes/skynotes.db` using foreign-key constraints and ACID transactions.
- **Infinite Folder Hierarchy**: Organize thoughts into nested folders with parent-child inheritance.
- **Note Pinning**: Pin critical reference documents to the top of folder views for instant access.
- **Full-Text Live Search**: Sub-string filtering across note titles and raw HTML/text bodies with instant highlighting.
- **Non-Blocking Background Auto-Save**: Configurable 5-second automatic save loop ensures zero data loss during power outages or unexpected application shutdowns.

### Native Document Format (.nt) & Vector Export
- **`.nt` Portable Document Package**: Skynotes implements a transparent, versioned ZIP container (`application/vnd.neuraon.skynotes`) containing document HTML, manifest specifications, and sanitized metadata. Documents can be shared as standalone files across systems.
- **Vector PDF Export**: Generates publication-ready vector PDF documents via Qt's high-resolution print engine, faithfully retaining layout geometry, page borders, custom fonts, and embedded tables.
- **Clean HTML & Plain Text**: Export structured HTML with stripped desktop styles or export plain UTF-8 text for terminal pipelines.

### Local GGUF AI Writing Assistant
- **In-Process Inference**: Interfaces directly with `llama-cpp-python` to execute quantized `.gguf` language models locally on CPU or GPU.
- **Non-Blocking Token Streaming**: UI responsiveness is maintained via Qt worker threads (`QThread`), streaming incoming tokens in real-time into the AI panel.
- **Document Context Awareness**: Automatically supplies the active note content, cursor position, and highlighted selection to the local model.
- **One-Click Insert / Replace**: AI completions can be appended to the note, substituted for the active selection, or copied to the clipboard with one click.
- **Optional Web Research**: Strictly opt-in search worker (`app/ai/web_search.py`) that executes bounded DuckDuckGo public searches with SSRF protection only when explicitly requested (e.g., *"search the web for..."*).

---

## UI Architecture

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│  Desktop Menu Bar: File   Edit   View   Format   Insert   Tools   AI   Help      │
├──────────────────────────────────────────────────────────────────────────────────┤
│  Ribbon Toolbar: [Fonts ▼] [Size ▼]  [B][I][U][S]  [≡][≣]  [•][1.][☑]  [Table]   │
├───────────────────┬──────────────────────────────────────────┬───────────────────┤
│  Notes Sidebar    │  Document Canvas Viewport                │  AI Copilot Panel │
│                   │                                          │                   │
│  📁 All Notes     │      ┌────────────────────────────┐      │  Model: 3B Q4_K_M │
│  📁 Research      │      │ Document Title             │      │  Status: Ready    │
│    📄 Draft v1    │      │ ────────────────────────── │      │                   │
│    📄 Outline     │      │ Lorem ipsum dolor sit      │      │  [✨ Polish Text] │
│                   │      │ amet, consectetur...       │      │  [✍️ Continue]    │
│  [+ New Note]     │      │                            │      │  [📝 Humanize]    │
│  [🔍 Search...]   │      └────────────────────────────┘      │                   │
│                   │               A4 Page (100%)             │  Prompt Input...  │
├───────────────────┴──────────────────────────────────────────┴───────────────────┤
│  Status Bar: Words: 420 | Chars: 2,680 | Zoom: 100% [───●───] | Mode: Ruled A4   │
└──────────────────────────────────────────────────────────────────────────────────┘
```

---

## Privacy and Security Guarantees

Skynotes was engineered to guarantee absolute user privacy and data sovereignty:

1. **Local Data Residency**: All notes, folder trees, and configurations are saved locally in `~/.skynotes/`. Nothing is uploaded to remote servers.
2. **Zero Telemetry**: The codebase contains **zero** tracking SDKs, analytics beacons, telemetry pings, crash uploaders, or identifiers.
3. **In-Memory Local AI**: Large language models load into local RAM or VRAM. Prompts and document context never leave your machine.
4. **Strict Network Isolation**: The application functions seamlessly in an air-gapped environment with network adapters disabled.
5. **SSRF-Protected Web Lookups**: The optional web search feature strictly validates URLs (`app/core/rich_text_security.py`) to block loopback addresses (`127.0.0.1`, `localhost`) and private subnet traversal (`10.0.0.0/8`, `192.168.0.0/16`).

---

## System Requirements

### Minimum Hardware Requirements
- **CPU**: Dual-Core x86_64 or ARM64 Processor (2.0 GHz+)
- **Memory (RAM)**:
  - **Text Editor Only**: 4 GB RAM
  - **With 3B Local GGUF Model**: 8 GB RAM
  - **With 7B Local GGUF Model**: 16 GB RAM
- **Storage**: 500 MB free space for application dependencies (+ 2 GB to 5 GB per downloaded `.gguf` model file)
- **Display**: $1280 \times 720$ resolution minimum ($1920 \times 1080$ recommended)

### Optional GPU Acceleration
- **NVIDIA GPU**: CUDA 12.1+ compatible card with at least 4 GB VRAM for full GPU offloading (`n_gpu_layers`).
- **Apple Silicon**: M1/M2/M3/M4 with unified memory (Metal acceleration supported by `llama-cpp-python`).

### Supported Operating Systems
- **Windows**: Windows 10 / 11 (64-bit)
- **macOS**: macOS 12 Monterey or newer (Intel & Apple Silicon)
- **Linux**: Ubuntu 22.04+, Fedora 38+, Arch Linux, or Debian 12+

---

## Installation and Setup

### Prerequisites
- **Python**: Version `3.10`, `3.11`, `3.12`, or `3.13` (Python 3.11 recommended).
- **Git**: Installed and available in your system path.

### Step 1: Clone Repository
```bash
git clone https://github.com/neuraon/skynotes.git
cd skynotes
```

### Step 2: Virtual Environment
Always install Skynotes within an isolated virtual environment:

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows (Command Prompt)
venv\Scripts\activate.bat

# Activate on Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Activate on macOS / Linux
source venv/bin/activate
```

### Step 3: Install Core Dependencies
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Hardware-Accelerated GGUF Wheels (Optional)
To enable local AI inference with pre-compiled C++/CUDA libraries:

- **Option A: Pure CPU Inference (Universal)**
  ```bash
  pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
  ```

- **Option B: NVIDIA GPU Acceleration (CUDA 12.1)**
  ```bash
  pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121
  ```

- **Option C: NVIDIA GPU Acceleration (CUDA 12.4)**
  ```bash
  pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu124
  ```

### Step 5: Run Skynotes
```bash
python main.py
```

---

## Local GGUF AI Configuration

Skynotes supports any standard quantization `.gguf` model file compatible with `llama.cpp`.

### Recommended Models

| Model Name | Parameters | Quantization | File Size | Recommended System | Strengths |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Llama-3.2-3B-Instruct** | 3 Billion | `Q4_K_M` | ~2.0 GB | 8 GB RAM / CPU | General drafting, grammar polish, concise summarization |
| **Qwen2.5-3B-Instruct** | 3 Billion | `Q4_K_M` | ~2.1 GB | 8 GB RAM / CPU | Multilingual text, structured lists, analytical reasoning |
| **Phi-3.5-mini-instruct** | 3.8 Billion | `Q4_K_M` | ~2.2 GB | 8 GB RAM / CPU | Logical structuring, technical synthesis, document review |
| **Mistral-7B-Instruct-v0.3**| 7 Billion | `Q4_K_M` | ~4.3 GB | 16 GB RAM / GPU | Deep creative writing, extensive rewriting, nuance |

### Configuring the Model
1. Download your preferred `.gguf` model from [Hugging Face](https://huggingface.co/models?search=gguf) (e.g. `Llama-3.2-3B-Instruct-Q4_K_M.gguf`).
2. Place the file in `~/.skynotes/models/` (or any custom directory).
3. In Skynotes, click **Tools** → **AI Model Settings** (<kbd>Ctrl</kbd> + <kbd>M</kbd>).
4. Browse to select your `.gguf` file.
5. Configure your hardware parameters:
   - **Context Size (`n_ctx`)**: Default `2048` (expand to `4096` or `8192` if RAM permits).
   - **CPU Threads (`n_threads`)**: Auto-configured to physical CPU cores minus 1.
   - **GPU Layers (`n_gpu_layers`)**: Set to `0` for CPU; increase (e.g., `28` to `35`) to offload layers to VRAM if running CUDA.
6. Click **Load Model**. The status indicator in the AI panel will switch to green **Ready**.

### Document-Aware Prompt Actions

Skynotes includes 16 specialized document-aware prompt actions (`app/ai/dsp.py`):

| Action | Mode | Description |
| :--- | :---: | :--- |
| **Polish Text** | Selection | Improves flow, conciseness, and clarity while preserving tone and facts |
| **Humanize** | Selection | Removes generic AI phrasing, robotic structures, and repetitive filler |
| **Fix Grammar** | Selection | Corrects spelling, typographical errors, and punctuation with minimal diffs |
| **Rewrite** | Selection | Rephrases text while preserving key data points |
| **Shorten / Expand** | Selection | Adjusts text density and narrative length |
| **Continue Writing** | Cursor Context | Seamlessly continues drafting from current cursor position |
| **Draft / Brainstorm** | Document Context | Generates structured outlines, section drafts, or conceptual points |
| **Summarize** | Informational | Produces a structured executive summary of active selection or document |

---

## Keyboard Shortcuts

### Document & File Operations
| Shortcut | Action |
| :--- | :--- |
| <kbd>Ctrl</kbd> + <kbd>N</kbd> | Create new document / note |
| <kbd>Ctrl</kbd> + <kbd>S</kbd> | Force save active note to SQLite database |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | Save document as native `.nt` package |
| <kbd>Ctrl</kbd> + <kbd>O</kbd> | Open native `.nt` document from disk |
| <kbd>Ctrl</kbd> + <kbd>P</kbd> | Export note to vector PDF |

### Formatting & Editing
| Shortcut | Action |
| :--- | :--- |
| <kbd>Ctrl</kbd> + <kbd>B</kbd> | Toggle Bold font weight |
| <kbd>Ctrl</kbd> + <kbd>I</kbd> | Toggle Italic slant |
| <kbd>Ctrl</kbd> + <kbd>U</kbd> | Toggle Underline |
| <kbd>Ctrl</kbd> + <kbd>K</kbd> | Insert or edit Hyperlink |
| <kbd>Ctrl</kbd> + <kbd>Z</kbd> | Undo last change |
| <kbd>Ctrl</kbd> + <kbd>Y</kbd> | Redo undone change |
| <kbd>Tab</kbd> / <kbd>Enter</kbd> | Accept inline predictive autocomplete suggestion |

### Viewport & Interface
| Shortcut | Action |
| :--- | :--- |
| <kbd>Ctrl</kbd> + <kbd>+</kbd> / <kbd>=</kbd> | Zoom In (+10%) |
| <kbd>Ctrl</kbd> + <kbd>-</kbd> | Zoom Out (-10%) |
| <kbd>Ctrl</kbd> + <kbd>0</kbd> | Reset Canvas Zoom to 100% |
| <kbd>Ctrl</kbd> + <kbd>Scroll</kbd> | Dynamic cursor-anchored zoom |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>A</kbd> | Toggle AI Copilot Panel |
| <kbd>Ctrl</kbd> + <kbd>M</kbd> | Open GGUF Model Manager |

---

## Project Architecture

```
skynotes/
├── app/
│   ├── ai/                          # Local AI runtime & prompt pipelines
│   │   ├── conversation.py          # Session history & multi-turn memory
│   │   ├── dsp.py                   # 16 specialized document prompt actions
│   │   ├── gguf_engine.py           # llama-cpp-python wrapper & VRAM offloading
│   │   ├── web_search.py            # Opt-in bounded search with SSRF protection
│   │   └── worker.py                # QThread workers for non-blocking token streaming
│   ├── core/                        # Data processing & document engineering
│   │   ├── exporter.py              # High-DPI vector PDF, HTML, and text exporter
│   │   ├── nt_format.py             # Versioned .nt ZIP container packaging
│   │   ├── rich_text_security.py    # HTML sanitization & protocol verification
│   │   ├── storage.py               # SQLite folder and note repository
│   │   └── word_suggestions.py     # SymSpell frequency-based prefix completion
│   ├── ui/                          # PyQt6 user interface layer
│   │   ├── assets/                  # Brand vectors and application icons
│   │   ├── ai_panel.py              # Collapsible AI drawer & streaming chat
│   │   ├── canvas.py                # Document desk, zoom engine & viewport math
│   │   ├── color_palette.py         # Text & highlight color palettes
│   │   ├── desktop_menu.py          # Desktop standard menubar & popover menus
│   │   ├── editor.py                # A4 rich-text editor & selection bubble
│   │   ├── icons.py                 # Embedded Font Awesome vector SVG engine
│   │   ├── link_dialog.py           # Floating link editor & preview bubble
│   │   ├── main_window.py           # Main application window & event orchestrator
│   │   ├── model_dialog.py          # GGUF model manager & hardware settings
│   │   ├── ribbon.py                # Microsoft Word-style formatting ribbon
│   │   ├── sidebar.py               # Hierarchical folder tree & instant search
│   │   └── style.py                 # Design tokens, color palette & QSS styling
│   ├── config.py                    # JSON configuration manager (~/.skynotes/config.json)
│   └── __init__.py                  # Package initialization & version metadata
├── main.py                          # High-DPI bootstrapping & application entry point
├── requirements.txt                 # Manifest of Python dependencies
└── README.md                        # Project documentation
```

---

## Development Guide

### Environment Setup
Clone the repository and install development dependencies in an activated virtual environment:

```bash
git clone https://github.com/neuraon/skynotes.git
cd skynotes
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
pip install pytest flake8 black mypy
```

### Running Unit Tests
Verify database persistence, document security, `.nt` container serialization, and autocomplete indices:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

### Code Quality & Linting
Skynotes adheres to PEP 8 standards:

```bash
# Check formatting
flake8 app main.py --max-line-length=120 --exclude=venv

# Code style formatting
black --line-length=120 app main.py
```

---

## Roadmap

- [x] **A4 Page Document Canvas**: Scaled page simulation with real-time margins and pagination.
- [x] **Local GGUF Model Integration**: In-process LLM execution via `llama-cpp-python` with token streaming.
- [x] **Notion-Style Selection Bubble**: Floating contextual mini-toolbar on text selection.
- [x] **Portable `.nt` Container Format**: Versioned, self-contained ZIP document packaging.
- [x] **Predictive Word Autocomplete**: Fast offline SymSpell completion engine.
- [ ] **Cross-Platform System Tray Daemon**: Quick-capture shortcut notes from background tray.
- [ ] **Advanced Table Formatting**: Cell merging, split operations, and border-style palettes.
- [ ] **Encrypted Notebook Vaults**: Optional client-side AES-GCM-256 database encryption.
- [ ] **Split-Screen Multi-Document View**: Simultaneous side-by-side editing across notes.

---

## Contributing

Contributions from the open-source community are welcomed. Please follow these steps:

1. **Fork the Repository**: Create your feature branch (`git checkout -b feature/amazing-feature`).
2. **Adhere to Code Standards**: Ensure clean architecture, type annotations, and absence of external cloud tracking.
3. **Write Unit Tests**: Add tests covering new core business logic or storage layers.
4. **Commit Changes**: Use descriptive commit messages (`git commit -m "feat: implement advanced table borders"`).
5. **Open a Pull Request**: Submit your pull request to `main` with an explanation of your modifications.

---

## License and Acknowledgments

- **Developed By**: **[Neuraon](https://github.com/neuraon)**
- **Open-Source Foundations**:
  - [PyQt6](https://riverbankcomputing.com/software/pyqt/) — Modern Python GUI bindings for Qt6.
  - [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) — Python bindings for Georgi Gerganov's `llama.cpp`.
  - [SymSpell](https://github.com/mammothb/symspellpy) — High-performance spell checking and word suggestion algorithms.
  - [Font Awesome](https://fontawesome.com/) — Clean vector iconography embedded natively as raw SVG paths.

---

<p align="center">
  Crafted with precision by <strong>Neuraon</strong> • 100% Offline • Free & Open Source
</p>
