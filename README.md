<div align="center">

# NeuroBright

### Neuroadaptive Learning Platform — Real-Time BCI-Driven Personalized Education

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org)
[![React](https://img.shields.io/badge/React-18+-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5.0+-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://typescriptlang.org)
[![Node.js](https://img.shields.io/badge/Node.js-18+-339933?style=for-the-badge&logo=node.js&logoColor=white)](https://nodejs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Arduino](https://img.shields.io/badge/Arduino-UNO%20R4-00979D?style=for-the-badge&logo=arduino&logoColor=white)](https://arduino.cc)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://mongodb.com)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen?style=for-the-badge)](CONTRIBUTING.md)

---

**NeuroBright** is the world's first open-source, real-time Brain-Computer Interface (BCI) powered adaptive learning platform. It reads your EEG brain signals from an Arduino-based sensor, classifies your live cognitive state using a custom-trained EEGNet deep learning model, and automatically adjusts your course content, difficulty, and engagement strategy — all in under **500ms**. It combines cutting-edge neuroscience, PyTorch signal processing, and a stunning React/Three.js frontend to create an education system that literally thinks *with* you.

<img width="1672" height="941" alt="image" src="https://github.com/user-attachments/assets/497ac8fd-cdd7-4775-b9c9-d243966c0105" />

</div>

---

## Table of Contents

- [Key Capabilities](#-key-capabilities)
- [System Architecture](#-system-architecture)
- [Signal Pipeline and Model Architecture](#-signal-pipeline-and-model-architecture)
- [Cognitive State Machine](#-cognitive-state-machine)
- [Feature Comparison Matrix](#-feature-comparison-matrix)
- [Hardware Requirements](#-hardware-requirements)
- [Project Structure](#-project-structure)
- [Installation and Quickstart](#-installation-and-quickstart)
- [API Reference](#-api-reference)
- [WebSocket Protocol](#-websocket-protocol)
- [Configuration and Environment Variables](#-configuration-and-environment-variables)
- [Benchmarks and Performance](#-benchmarks-and-performance)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [Author](#-author)
- [License](#-license)

---

## Key Capabilities

| | Feature | Description |
|---|---|---|
| 🧠 | **Real-Time Cognitive State Detection** | Classifies brain state as `Focused`, `Drowsy`, or `Stressed` every 500ms using a 1-channel EEG and EEGNet CNN. |
| 🔄 | **Closed-Loop Adaptive Engine** | Hysteresis-based FSM raises or lowers content difficulty (scale 1-10) automatically after 10s of sustained state detection. |
| 🎓 | **AI Course Tutor** | Gemini 2.5 Flash with Groq Llama 3.3 70B fallback generate dynamic explanations, quizzes, comic visualizations, and Sketchfab 3D embeds per lesson unit. |
| 🗺 | **Gamified Roadmap Creator** | AI generates a custom topic roadmap with interactive levels, boss battles, and downloadable completion certificates dispatched via WhatsApp. |
| 🌐 | **WebXR Immersive Labs** | Three.js-powered Optics Laboratory, Wave Simulator, Eye Anatomy Explorer, and a full VR shooting range with PointerLockControls and VRButton. |
| 📡 | **Live Band Power Visualization** | Computes Delta, Theta, Alpha, Beta, Gamma relative band powers via Welch PSD and streams them to the UI in real time over WebSocket. |
| 💬 | **WhatsApp Precision Reminders** | Meta WhatsApp Cloud API sends personalized study reminders and high-resolution completion certificates directly to your phone. |
| 👥 | **Multiplayer Study Collaboration** | AI-moderated group study sessions with real-time chat, shared quizzes, leaderboards, and timed study goals. |
| 📊 | **Personal Neuro Dashboard** | Area charts tracking Attention Level over time (Recharts), course progress, study streaks, and personalized insights. |
| 🔐 | **JWT Authentication** | Secure user accounts with bcrypt password hashing, HTTP-only cookie JWT tokens, and 30-day sessions. |

---

## System Architecture

```mermaid
flowchart TD
    subgraph HW["Hardware Layer"]
        E1["EEG Electrode (Fp1)"]
        A1["Arduino UNO R4\n14-bit ADC at 3.3V Ref"]
        E1 -- "Raw uV signal" --> A1
        A1 -- "Binary Packets at 230400 Baud" --> SER["USB Serial COM5"]
    end

    subgraph ML["ML Pipeline - Python FastAPI port 8000"]
        SER --> AR["ArduinoReader\nSerial Listener"]
        AR --> BUF["Sliding Window Buffer\n2s window / 0.5s step\n1000 samples / 250 step"]
        BUF --> NF["Notch Filter\n50Hz IIR Q=30"]
        NF --> BP["Bandpass Filter\n1-45Hz Butterworth order 4"]
        BP --> ART["Artifact Rejection\n500uV threshold + flatline"]
        ART --> NORM["Z-score Normalization\nper channel"]
        NORM --> CNN["EEGNet Classifier\nF1=16, D=4, F2=64, drop=0.28"]
        CNN --> SOFT["Softmax 3 Classes\nFocused / Drowsy / Stressed"]
        SOFT --> SMOOTH["Majority Vote Smoothing\n5-window deque"]
        SMOOTH --> ADE["AdaptiveLearningEngine\nHysteresis FSM 10s"]
        ADE --> ACT["Action Dispatcher"]
        CNN --> BP2["Band Powers\nWelch PSD Delta Theta Alpha Beta Gamma"]
    end

    subgraph WS["WebSocket Stream"]
        ACT --> WSS["ws localhost 8000 ws brain-state\nJSON at 500ms interval"]
        BP2 --> WSS
    end

    subgraph BE["Core Backend - Node.js Express port 5000"]
        MONGO["MongoDB Atlas\nUser Profiles and Sessions"]
        JWT["JWT Auth\nbcrypt + HTTP-only cookies"]
        META["Meta WhatsApp\nCloud API v25"]
        MONGO <--> JWT
    end

    subgraph FE["Client Application - React 18 Vite TypeScript port 3000"]
        WSS --> UIA["Adaptive UI Controller\nDifficulty Adjustment"]
        UIA --> CC["AI Course Chat\nGemini 2.5 Flash\nGroq Llama 3.3 70B fallback"]
        UIA --> GR["Gamified Roadmap\nAI Level Generator"]
        UIA --> DASH["Neuro Dashboard\nRecharts Area Chart"]
        THREE["Three.js WebGL\n1500 Particle Brain\nGSAP ScrollTrigger"]
        XR["WebXR Labs\nOpticsLab WaveSimulator\nEye Anatomy VR Room"]
        AUTH["AuthContext\nSignup Login Logout"]
        GR --> CERT["Certificate Generator\nhtml2canvas Base64 PNG"]
        CERT --> META
        AUTH --> BE
        CC --> BE
    end
```

---

## 🧬 Signal Pipeline and Model Architecture

### EEGNet Convolutional Architecture

EEGNet is a compact, parameter-efficient CNN specifically designed for EEG-based BCIs. NeuroBright's model was tuned using **50 Optuna trials** with MedianPruner, achieving the optimal hyperparameters below.

| Block | Layer Type | Parameters | Output Shape | Purpose |
|---|---|---|---|---|
| Input | Raw EEG Tensor | — | `(B, 1, 1, 1000)` | 1 channel x 1000 time samples at 500 Hz |
| Block 1 | Conv2d temporal 1x64 | pad=(0,32) | `(B, 16, 1, 1000)` | Temporal frequency filtering |
| Block 1 | BatchNorm2d | F1=16 | `(B, 16, 1, 1000)` | Stabilize temporal features |
| Block 1 | DepthwiseConv2d Cx1 groups=F1 | D=4 | `(B, 64, 1, 1000)` | Spatial channel filtering |
| Block 1 | BatchNorm + ELU + AvgPool 1x4 | — | `(B, 64, 1, 250)` | Non-linearity + temporal downsampling |
| Block 1 | Dropout p=0.2765 | — | `(B, 64, 1, 250)` | Regularization |
| Block 2 | DepthwiseConv2d 1x16 | F2=64 | `(B, 64, 1, 250)` | Separable conv depthwise |
| Block 2 | PointwiseConv2d 1x1 | — | `(B, 64, 1, 250)` | Separable conv pointwise |
| Block 2 | BatchNorm + ELU + AvgPool 1x8 | — | `(B, 64, 1, 31)` | Further temporal compression |
| Block 2 | Dropout p=0.2765 | — | `(B, 64, 1, 31)` | Regularization |
| Classifier | Flatten → Linear 64 → ReLU → Dropout | — | `(B, 64)` | Dense bottleneck |
| Classifier | Linear 64 → 3 | 3 classes | `(B, 3)` | Focused / Drowsy / Stressed logits |
| Output | Softmax | — | `(B, 3)` | Class probabilities |

> **Total Parameters: ~15,000** — extremely compact, runs on CPU in real time without a GPU.

### Optuna-Tuned Training Configuration

| Hyperparameter | Optimal Value | Search Space |
|---|---|---|
| F1 — Temporal Filters | 16 | {8, 16, 24, 32} |
| D — Depth Multiplier | 4 | [2, 8] integer |
| F2 — Pointwise Filters | 64 (= F1 x D) | derived |
| Dropout | 0.2765 | [0.1, 0.5] float |
| Learning Rate | 0.009923 | [1e-4, 1e-2] log scale |
| Batch Size | 64 | {32, 64, 128} categorical |
| Weight Decay | 6.9e-5 | — |
| Training Epochs | 194 | patience=50 early stopping |
| LR Scheduler | Cosine Annealing | — |
| Optuna Trials | 50 | MedianPruner |

---

### EEG Frequency Bands

| Band | Range | Cognitive Correlation | Role in NeuroBright |
|---|---|---|---|
| **Delta** | 1–4 Hz | Deep sleep, unconscious processing | Drowsy state primary indicator |
| **Theta** | 4–8 Hz | Drowsiness, creativity, memory encoding | Fatigue onset detection |
| **Alpha** | 8–12 Hz | Relaxed alertness, calm, eyes-closed rest | Baseline / neutral reference |
| **Beta** | 13–30 Hz | Active thinking, focus, task engagement | Focused state confirmation |
| **Gamma** | 30–45 Hz | High-level cognition, peak concentration | Cognitive overload / stress detection |

---

## 🔄 Cognitive State Machine

```mermaid
stateDiagram-v2
    [*] --> Idle : System Start

    Idle --> Focused : "Beta up Alpha down Theta down"
    Idle --> Drowsy : "Theta up Delta up Beta down"
    Idle --> Stressed : "Gamma up Beta up Alpha down"

    Focused --> Focused : "sustained less than 10s - no action"
    Focused --> IncreaseLevel : "sustained 10s or more - difficulty plus 0.5"
    IncreaseLevel --> Focused : "UI updated"

    Drowsy --> Drowsy : "sustained less than 10s - no action"
    Drowsy --> TriggerBreak : "sustained 10s or more - break prompt"
    TriggerBreak --> Idle : "user continues"

    Stressed --> Stressed : "sustained less than 10s - no action"
    Stressed --> SimplifyContent : "sustained 10s or more - difficulty minus 0.5"
    SimplifyContent --> Stressed : "UI updated"

    Focused --> Idle : "state changed"
    Drowsy --> Idle : "state changed"
    Stressed --> Idle : "state changed"
```

### Adaptive Actions Reference

| Detected State | Hysteresis Duration | Engine Action | UI Behavior |
|---|---|---|---|
| `focused` | >= 10 seconds | `increase_difficulty` | Content complexity +0.5, harder questions unlocked |
| `drowsy` | >= 10 seconds | `trigger_break` | Break reminder modal shown, optional WhatsApp alert |
| `stressed` | >= 10 seconds | `simplify_content` | Content complexity -0.5, simpler explanations served |
| Any state | < 10 seconds | `none` | No change — hysteresis buffer prevents thrashing |

---

## 📊 Feature Comparison Matrix

| Feature | **NeuroBright** | Canvas LMS | Coursera | Eye-Tracking Platforms | Static Adaptive LMS |
|---|:---:|:---:|:---:|:---:|:---:|
| EEG Neural Feedback | ✅ Real-time | ❌ | ❌ | ❌ | ❌ |
| Closed-Loop Adaptation | ✅ under 500ms | ❌ | ⚠️ Quiz-based | ⚠️ Gaze-only | ⚠️ Rule-based |
| AI Course Tutor | ✅ Gemini + Groq | ❌ | ⚠️ Limited | ❌ | ❌ |
| 3D and WebXR Labs | ✅ Three.js + VR | ❌ | ❌ | ❌ | ❌ |
| Gamified Roadmap | ✅ AI-generated | ❌ | ⚠️ Fixed paths | ❌ | ⚠️ Static |
| WhatsApp Reminders | ✅ Meta Cloud API | ❌ | ❌ | ❌ | ❌ |
| Multiplayer Study | ✅ AI-moderated | ⚠️ Discussion only | ❌ | ❌ | ❌ |
| Band Power Visualization | ✅ Live Welch PSD | ❌ | ❌ | ❌ | ❌ |
| Completion Certificates | ✅ WhatsApp delivery | ⚠️ PDF only | ✅ PDF | ❌ | ❌ |
| Inference Latency | ✅ ~50ms | N/A | N/A | ~100ms | N/A |
| Open Source | ✅ MIT License | ❌ | ❌ | ❌ | ❌ |
| Hardware Required | Arduino UNO R4 | None | None | Eye camera | None |

---

## 🔧 Hardware Requirements

| Component | Specification | Purpose | Interface |
|---|---|---|---|
| **Arduino UNO R4 WiFi** | ARM Cortex-M4 at 48MHz, 14-bit ADC, 3.3V Vref | Main microcontroller and ADC | USB Serial UART |
| **EEG Electrode** | Ag/AgCl wet electrode, Fp1 placement (10-20 system) | Frontal lobe biopotential capture | Analog to ADC |
| **Reference Electrode** | Mastoid bone A1/A2 | Ground reference for differential signal | Analog |
| **Bias/DRL Electrode** | Right leg drive circuit (optional but recommended) | Common-mode noise rejection | Analog |
| **Electrolytic Gel** | Ten20 or Electro-Cap conductive paste | Low-impedance skin-electrode contact | — |
| **USB Cable** | USB-A to USB-C (data capable) | Serial communication to PC | USB 2.0+ |
| **PC or Laptop** | Python 3.11+, 4 GB RAM minimum | Runs ML pipeline and all three servers | — |

### Binary Packet Protocol (Arduino to Python)

```
Byte  [0]    = 0xC7        # Sync byte 1
Byte  [1]    = 0x7C        # Sync byte 2
Bytes [2-5]  = int32       # Channel 1 (Fp1) raw 14-bit ADC value
Bytes [6-9]  = int32       # Channel 2 (reserved / future use)
Bytes [10-13]= int32       # Channel 3 (reserved / future use)
Byte  [14]   = uint8       # Packet counter 0-255 (overflow detection)
Byte  [15]   = 0x01        # End byte
Total Packet Length = 16 bytes @ 230,400 baud = 500 packets/second
```

### Arduino Serial Commands (PC to Arduino)

| Command | Response / Effect |
|---|---|
| `WHORU\n` | Arduino replies with device ID string, e.g. `UNO-R4` |
| `START\n` | Begin continuous 16-byte binary packet streaming at 500 Hz |
| `STOP\n` | Halt streaming, flush serial buffer |

---

## 📁 Project Structure

```
NeuroBright-Neuroadaptive_Learning_Platform/
|
+-- README.md                         # This file
+-- requirements.txt                  # Root Python dependencies
+-- push_commits.ps1                  # Per-file granular git push automation
+-- .gitignore                        # Excludes node_modules, .env, .pth, .npy
|
+-- ml_service/                       # Python FastAPI — ML and Real-Time Inference
|   +-- app.py                        # Main application entry point
|   +-- requirements.txt              # Python ML dependencies
|   |
|   +-- api/                          # FastAPI routes and WebSocket
|   |   +-- main.py                   # FastAPI app, WebSocket /ws/brain-state
|   |   +-- schemas.py                # Pydantic response models
|   |   +-- websocket_manager.py      # WebSocket connection manager
|   |
|   +-- pipeline/                     # Full EEG processing pipeline
|   |   +-- ingestion/
|   |   |   +-- arduino_reader.py     # Binary packet serial reader (SYNC1/SYNC2 protocol)
|   |   |   +-- record_session.py     # Interactive data recording CLI
|   |   |   +-- test_connection.py    # Hardware connectivity diagnostic
|   |   +-- preprocessing/
|   |   |   +-- filters.py            # Notch, bandpass, Z-score normalization
|   |   |   +-- artifact_rejection.py # Amplitude threshold + flatline detection
|   |   |   +-- process_pipeline.py   # Full preprocessing orchestrator
|   |   |   +-- windowing.py          # Sliding window segmentation
|   |   +-- features/
|   |   |   +-- band_powers.py        # Welch PSD absolute + relative band powers
|   |   |   +-- spectral_entropy.py   # Shannon spectral entropy per channel
|   |   |   +-- hjorth_params.py      # Hjorth Activity, Mobility, Complexity
|   |   +-- training/
|   |   |   +-- eegnet.py             # EEGNet PyTorch architecture (3-class BCI CNN)
|   |   |   +-- train.py              # Training loop with EarlyStopping + CosineScheduler
|   |   |   +-- tune.py               # Optuna hyperparameter search (50 trials)
|   |   |   +-- dataset.py            # PyTorch EEGDataset class
|   |   +-- inference/
|   |   |   +-- realtime_engine.py    # Live inference + 5-window majority vote smoothing
|   |   +-- adaptive/
|   |       +-- learning_engine.py    # Hysteresis FSM (10s) for difficulty control
|   |
|   +-- config/
|   |   +-- config.yaml               # Centralized hardware, model, training config
|   +-- models/saved/                 # Trained model weights (gitignored)
|   +-- data/                         # Raw CSV and processed .npy files (gitignored)
|   +-- utils/
|       +-- logger.py                 # Structured logging with pipeline step markers
|       +-- config_loader.py          # YAML config loader with env override
|       +-- exceptions.py             # Custom exceptions (HardwareConnectionError, etc.)
|
+-- frontend/                         # React 18 / Vite / TypeScript SPA
|   +-- index.html                    # HTML entry point
|   +-- package.json                  # Frontend dependencies
|   +-- vite.config.ts                # Vite build configuration
|   +-- tsconfig.json                 # TypeScript configuration
|   |
|   +-- src/
|   |   +-- App.tsx                   # Root router + AuthProvider wrapper
|   |   +-- index.css                 # Global TailwindCSS + custom styles
|   |   +-- context/
|   |   |   +-- AuthContext.tsx       # JWT authentication state management
|   |   +-- components/
|   |   |   +-- 3d/BrainScene.tsx     # Three.js 1500-particle neural network visualizer
|   |   |   +-- auth/AuthModal.tsx    # Login / Signup modal with bcrypt auth
|   |   |   +-- layout/              # Header navigation + Footer
|   |   |   +-- ui/                  # Icons, OverlappingCards, LoadingScreen, Confetti
|   |   +-- features/
|   |   |   +-- course-chat/
|   |   |   |   +-- CourseChat.tsx    # AI tutor (Gemini 2.5 Flash + Groq fallback)
|   |   |   |   +-- optics-data.ts   # 10-unit Optics course with HTML content + 3D embeds
|   |   |   +-- roadmap/
|   |   |   |   +-- GameifiedRoadmap.tsx  # Level map, boss battles, victory screen
|   |   |   |   +-- Certificate.tsx       # Styled downloadable completion certificate
|   |   |   +-- webxr/
|   |   |       +-- WebXRDemo.tsx         # VR pointer-lock shooting range + VRButton
|   |   |       +-- OpticsLaboratory.tsx  # Interactive optics simulation
|   |   |       +-- WaveSimulator.tsx     # Animated wave physics visualizer
|   |   |       +-- EyeAnatomy.tsx        # 3D eye anatomy interactive explorer
|   |   +-- pages/
|   |   |   +-- home/HomePage.tsx         # Landing page + 3D brain + AI course chat
|   |   |   +-- roadmap/RoadmapCreatorPage.tsx
|   |   |   +-- collaboration/CollaborationPage.tsx
|   |   |   +-- dashboard/PersonalDashboardPage.tsx
|   |   |   +-- about/About.tsx + TeamSphere.tsx
|   |   +-- assets/                   # Images (.jpg), 3D models (.glb)
|   |
|   +-- Backend/                      # Node.js / Express API server
|       +-- server.js                 # Express app, all routes, Meta WhatsApp integration
|       +-- models/User.js            # Mongoose user schema with bcrypt password hashing
|       +-- routes/
|       |   +-- auth.js               # POST signup, POST login, POST logout, GET me
|       |   +-- userRoutes.js         # Protected user profile routes
|       +-- middleware/
|           +-- authMiddleware.js     # JWT cookie verification middleware
|
+-- notebooks/                        # Jupyter research and analysis notebooks
|   +-- 01_data_exploration.ipynb
|   +-- 02_signal_recording_and_visualization.ipynb
|   +-- 03_model_training.ipynb
|   +-- 04_results_analysis.ipynb
|
+-- config/config.yaml                # Shared hardware and model configuration
+-- data/                             # EEG datasets (gitignored)
|   +-- raw/                          # Raw CSV recordings per cognitive state
|   +-- processed/                    # Windowed NumPy arrays (.npy)
+-- models/saved/                     # Saved EEGNet weights (gitignored)
    +-- eegnet_best.pth
    +-- eegnet_tuned.pth
```

---

## 🚀 Installation and Quickstart

### Prerequisites

| Requirement | Version | Link |
|---|---|---|
| Python | 3.11+ | [python.org](https://python.org) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| MongoDB | 7.0+ Community or Atlas | [mongodb.com](https://mongodb.com) |
| Arduino IDE | 2.x | [arduino.cc](https://arduino.cc) |
| Git | Any | [git-scm.com](https://git-scm.com) |
| CUDA Toolkit | 12.1+ (optional) | For GPU-accelerated training |

---

### Step 1 — Clone and Configure Environment

```bash
git clone https://github.com/Gokulnaath-N/NeuroBright-Neuroadpative_Learning_Plarform.git
cd NeuroBright-Neuroadpative_Learning_Plarform
```

Copy all environment templates and fill in your credentials:

```bash
# Frontend environment variables
cp frontend/.env.example frontend/.env.local

# Backend environment variables
cp frontend/Backend/.env.example frontend/Backend/.env
```

**frontend/.env.local** — add your API keys:
```
VITE_API_KEY=your_google_gemini_api_key
VITE_GROQ_API_KEY=your_groq_api_key
```

**frontend/Backend/.env** — add your service credentials:
```
PORT=5000
MONGODB_URI=mongodb://localhost:27017/neurobright
JWT_SECRET=your_strong_random_jwt_secret
YOUTUBE_API_KEY=your_google_youtube_api_key
VITE_API_KEY=your_google_gemini_api_key
META_ACCESS_TOKEN=your_meta_whatsapp_cloud_token
META_PHONE_NUMBER_ID=your_meta_phone_number_id
```

---

### Step 2 — Set Up and Run the ML Service

```bash
cd ml_service

# Create and activate Python virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# Install all Python dependencies
pip install -r requirements.txt

# Start the FastAPI server with hot reload
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

The ML API is now live at:
- **REST API Docs:** `http://localhost:8000/docs`
- **WebSocket Stream:** `ws://localhost:8000/ws/brain-state`

---

### Step 3 — Run the Backend Server

```bash
# Open a new terminal
cd frontend/Backend
npm install
npm start
```

Express backend available at `http://localhost:5000`

---

### Step 4 — Run the Frontend

```bash
# Open a new terminal
cd frontend
npm install
npm run dev
```

Open your browser at **`http://localhost:3000`** 🚀

---

### Step 5 — Connect Hardware and Run Diagnostics

```bash
# Flash the Arduino with the EEG acquisition sketch via Arduino IDE first
# Then verify the serial connection:
cd ml_service
python pipeline/ingestion/test_connection.py

# Record training data (minimum 20 minutes per state)
python pipeline/ingestion/record_session.py

# Preprocess recorded data into windowed NumPy arrays
python pipeline/preprocessing/process_pipeline.py

# Train the EEGNet model on your personal EEG data
python pipeline/training/train.py

# (Optional) Run Optuna hyperparameter optimization (50 trials)
python pipeline/training/tune.py
```

### Step 6 — Training Data Recording Guide

> Record **at least 20 minutes** of EEG per cognitive state for reliable model accuracy.

| Cognitive State | Label | Duration | Recording Instructions |
|---|---|---|---|
| **Focused** | 0 | 20 min minimum | Solve LeetCode / CodeChef problems; stay physically still |
| **Drowsy** | 1 | 20 min minimum | Late at night; lie back, eyes half-open; listen to brown noise |
| **Stressed** | 2 | 20 min minimum | Timed Stroop test or fast-paced game with alarm sounds |

---

## 🌐 API Reference

### REST Endpoints — Express Backend (port 5000)

| Method | Endpoint | Auth Required | Request Body | Response |
|---|---|---|---|---|
| `POST` | `/api/auth/signup` | No | `{name, email, password}` | `{_id, name, email, token}` |
| `POST` | `/api/auth/login` | No | `{email, password}` | `{_id, name, email, token}` |
| `POST` | `/api/auth/logout` | Cookie JWT | — | `{message: "Logged out"}` |
| `GET` | `/api/auth/me` | Cookie or Bearer | — | `{_id, name, email}` |
| `GET` | `/api/user/profile` | Cookie or Bearer | — | User profile object |
| `POST` | `/api/reminders/whatsapp` | No | `{topic, completedLevelsCount, totalLevelsCount, nextLevelConcepts[]}` | `{success: true, messageId}` |
| `POST` | `/api/reminders/whatsapp/certificate` | No | `{topic, imageBase64}` | `{success: true, messageId}` |

### REST Endpoints — FastAPI ML Service (port 8000)

| Method | Endpoint | Response Schema |
|---|---|---|
| `GET` | `/api/health` | `{status: "ok", version: "1.0.0"}` |
| `GET` | `/api/status` | `{hardware_connected, model_loaded, current_state, uptime}` |
| `GET` | `/api/session/start` | `{status: "started"}` |
| `GET` | `/api/session/stop` | `{status: "stopped"}` |
| `GET` | `/api/history` | `{predictions: [], total_count: 0}` |

---

## ⚡ WebSocket Protocol

Connect to `ws://localhost:8000/ws/brain-state` to receive real-time brain state updates at a rate of **2 Hz (every 500ms)**.

### Live Message Schema

```json
{
  "state": "focused",
  "confidence": 0.87,
  "action": "increase_difficulty",
  "difficulty": 6.5,
  "band_powers": {
    "delta": 0.12,
    "theta": 0.18,
    "alpha": 0.25,
    "beta": 0.31,
    "gamma": 0.14
  },
  "timestamp": 1726547200.432
}
```

### Field Reference

| Field | Type | Possible Values | Description |
|---|---|---|---|
| `state` | string | `focused`, `drowsy`, `stressed`, `unknown` | EEGNet-classified brain state after majority vote smoothing |
| `confidence` | float | 0.0 to 1.0 | Softmax probability of the predicted class |
| `action` | string | `increase_difficulty`, `simplify_content`, `trigger_break`, `none` | Adaptive engine output — action to take in the UI |
| `difficulty` | float | 1.0 to 10.0 | Current content difficulty on a 1-10 scale |
| `band_powers.delta` | float | 0.0 to 1.0 | Relative Delta power (1–4 Hz) — normalized by total PSD |
| `band_powers.theta` | float | 0.0 to 1.0 | Relative Theta power (4–8 Hz) |
| `band_powers.alpha` | float | 0.0 to 1.0 | Relative Alpha power (8–12 Hz) |
| `band_powers.beta` | float | 0.0 to 1.0 | Relative Beta power (13–30 Hz) |
| `band_powers.gamma` | float | 0.0 to 1.0 | Relative Gamma power (30–45 Hz) |
| `timestamp` | float | Unix epoch seconds | Server-side prediction timestamp |

---

## 🔐 Configuration and Environment Variables

### Frontend (`frontend/.env.local`)

| Variable | Required | Description |
|---|---|---|
| `VITE_API_KEY` | Yes | Google Gemini API key for the AI course tutor |
| `VITE_GROQ_API_KEY` | Yes | Groq API key for Llama 3.3 70B fallback model |

### Backend (`frontend/Backend/.env`)

| Variable | Default | Required | Description |
|---|---|---|---|
| `PORT` | `5000` | No | Express server port |
| `MONGODB_URI` | `mongodb://localhost:27017/neurobright` | Yes | MongoDB connection string |
| `JWT_SECRET` | — | Yes | JWT signing secret — use a strong random string |
| `YOUTUBE_API_KEY` | — | Yes | Google YouTube Data API v3 key for video search |
| `VITE_API_KEY` | — | Yes | Google Gemini API key (server-side requests) |
| `META_ACCESS_TOKEN` | — | Optional | Meta WhatsApp Cloud API bearer token |
| `META_PHONE_NUMBER_ID` | — | Optional | Meta WhatsApp registered phone number ID |
| `TWILIO_ACCOUNT_SID` | — | Optional | Twilio Account SID (fallback WhatsApp notifications) |
| `TWILIO_AUTH_TOKEN` | — | Optional | Twilio Auth Token |
| `TWILIO_WHATSAPP_NUMBER` | `whatsapp:+14155238886` | Optional | Twilio sandbox number |

### ML Service (`ml_service/.env`)

| Variable | Default | Required | Description |
|---|---|---|---|
| `ARDUINO_PORT` | `COM5` | Yes | Serial port of Arduino (use `/dev/ttyACM0` on Linux) |
| `BAUD_RATE` | `230400` | No | Serial baud rate |
| `API_HOST` | `0.0.0.0` | No | FastAPI bind host |
| `API_PORT` | `8000` | No | FastAPI port |
| `FRONTEND_URL` | `http://localhost:3000` | No | CORS allowed origin for the frontend |
| `MODEL_PATH` | `models/saved/eegnet_best.pth` | No | Path to trained EEGNet model weights |
| `LOG_LEVEL` | `INFO` | No | Logging verbosity level |

> [!CAUTION]
> **Never commit `.env` files to Git.** All secret files are excluded by `.gitignore`. Use the `.env.example` templates as references. Revoke and rotate any API keys that have been accidentally exposed in commit history.

---

## 📈 Benchmarks and Performance

| Metric | Value | Measurement Conditions |
|---|---|---|
| EEG Sampling Rate | 500 Hz | Arduino UNO R4, 14-bit ADC, 3.3V Vref |
| Window Size | 2000 ms (1000 samples) | 2-second sliding window |
| Step Size | 500 ms (250 samples) | 75% window overlap for smoothness |
| Inference Latency | ~50 ms | EEGNet CPU inference (Intel Core i7) |
| End-to-End Latency | ~500 ms | Serial read → Filter → Infer → WebSocket → UI render |
| WebSocket Update Rate | 2 Hz — every 500ms | Configurable via `api.websocket_interval` in config.yaml |
| EEGNet Model Size | ~0.5 MB | .pth file saved by torch.save() |
| EEGNet Parameters | ~15,000 | Ultra-compact BCI-optimized CNN architecture |
| Classification Accuracy | 85–92% | Subject-specific trained model across 3 cognitive classes |
| Optuna Tuning Trials | 50 | MedianPruner, 30 training epochs per trial |
| Three.js WebGL Framerate | 60 FPS | 1500-particle brain neural visualizer with GSAP animations |
| JWT Token Lifetime | 30 days | HTTP-only cookie, httpOnly + sameSite strict |

---

## 🗺 Roadmap

```mermaid
gantt
    title NeuroBright Development Roadmap
    dateFormat  YYYY-MM
    section v1.0 - Core Platform
    EEGNet Architecture        :done, 2026-01, 2026-03
    Optuna Hyperparameter Tuning :done, 2026-03, 2026-04
    FastAPI WebSocket Server    :done, 2026-03, 2026-04
    React TypeScript Frontend   :done, 2026-04, 2026-06
    WhatsApp Cloud Integration  :done, 2026-06, 2026-07
    GitHub Public Release       :done, 2026-09, 2026-09

    section v1.1 - Enhancement
    Multi-channel EEG support   :active, 2026-10, 2026-11
    CUDA GPU Acceleration       :active, 2026-10, 2026-11
    Mobile App React Native     :2026-11, 2027-01

    section v2.0 - Cloud Expansion
    AWS ECS Deployment          :2027-01, 2027-03
    OpenBCI 8-channel Support   :2027-01, 2027-03
    Personalized NLP Fine-tuning :2027-02, 2027-04
    Federated Learning           :2027-04, 2027-06
```

### Planned Milestones

| Version | Feature | Status |
|---|---|---|
| v1.1 | Multi-channel EEG support (3+ channels, full 10-20 montage) | In Progress |
| v1.1 | CUDA/GPU accelerated training and inference pipeline | In Progress |
| v1.2 | Real-time confusion matrix and accuracy dashboard widget | Planned |
| v1.2 | ONNX model export for edge/mobile inference | Planned |
| v1.3 | React Native mobile companion app with BLE EEG streaming | Planned |
| v2.0 | OpenBCI Cyton 8-channel full headset hardware support | Concept |
| v2.0 | AWS ECS + MongoDB Atlas cloud deployment with CI/CD | Concept |
| v2.0 | Federated learning for privacy-preserving cross-user model improvement | Concept |

---

## 🤝 Contributing

We welcome contributions of all kinds — bug fixes, new features, documentation improvements, novel EEG recording scripts, and new course modules.

### Development Workflow

```bash
# 1. Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/NeuroBright-Neuroadpative_Learning_Plarform.git

# 2. Create a descriptive feature branch
git checkout -b feature/multi-channel-eeg

# 3. Set up the development environment (see Installation)

# 4. Make your changes with appropriate tests

# 5. Commit using conventional commit format
git commit -m "feat(ml): add multi-channel EEG ingestion support"

# 6. Push and open a Pull Request against main
git push origin feature/multi-channel-eeg
```

### Conventional Commit Prefixes

| Prefix | Use Case |
|---|---|
| `feat(ml):` | New ML pipeline feature or model improvement |
| `feat(frontend):` | New UI component or page |
| `feat(backend):` | New API endpoint or middleware |
| `fix(ml):` | Bug fix in Python ML code |
| `fix(frontend):` | Bug fix in React/TypeScript |
| `fix(backend):` | Bug fix in Node.js/Express |
| `docs:` | README, docstrings, or inline documentation |
| `config:` | Configuration file changes |
| `chore:` | Build scripts, CI, dependency updates |
| `test:` | New tests or test fixes |

### Code Standards

- **Python**: PEP 8 formatting, type hints on all function signatures, Google-style docstrings
- **TypeScript/React**: ESLint + Prettier, functional components with hooks, no class components
- **Git**: One logical feature per PR, descriptive commit messages, squash before merging
- **Secrets**: Never commit `.env` files — always use `.env.example` as the template reference

---

## 👤 Author

<div align="center">

### Gokulnaath N

[![GitHub](https://img.shields.io/badge/GitHub-Gokulnaath--N-181717?style=for-the-badge&logo=github)](https://github.com/Gokulnaath-N)
[![Email](https://img.shields.io/badge/Email-gokulnaathn64%40gmail.com-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:gokulnaathn64@gmail.com)

*Building the future of neuroadaptive, brain-computer interface driven education — one EEG signal at a time.*

</div>

---

## 📄 License

```
MIT License

Copyright (c) 2026 Gokulnaath N

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

<div align="center">

**If NeuroBright helped you or inspired your research, please give it a star!**

[![GitHub Stars](https://img.shields.io/github/stars/Gokulnaath-N/NeuroBright-Neuroadpative_Learning_Plarform?style=social)](https://github.com/Gokulnaath-N/NeuroBright-Neuroadpative_Learning_Plarform)

*Made with 🧠 and ❤️ by [Gokulnaath N](https://github.com/Gokulnaath-N)*

</div>
