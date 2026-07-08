# Harmony Agent

An AI-driven music arrangement engine that converts raw vocal audio into professionally orchestrated 3-part diatonic compositions.
This project utilizes a dual-architecture system to handle both local, natural-language interactions and heavy cloud-based GPU inference.

## System Architecture

1. **The Core Engine** (`harmony_engine.py`): A pure-Python algorithmic arrangement module using `music21`. It features intelligent pitch-floor filtering, monophonic quantization to eliminate neural network artifacts, and automated measure trimming.
2. **The MCP Agent** (`server.py`): A local, interactive interface utilizing the Model Context Protocol (MCP). It allows users to prompt Claude Desktop natively to extract melodies and generate orchestrations using the core engine.
3. **The Cloud Pipeline** (`cloud_pipeline.ipynb`): A Google Colab implementation that bypasses local CPU bottlenecks, utilizing GPU acceleration and Spotify's `basic-pitch` neural network to process full-length audio tracks.

## Technical Highlights

* **Neural Audio Extraction:** Converts raw `.mp3` vocals into MIDI data using ML inference.
* **Algorithmic Voice Leading:** Automatically analyzes key signatures and generates a 3-part orchestration (Vocal Line, Rhythmic Bass Pulse, and Octave-Shifted String Pad) mapped perfectly to the melodic rhythm.
* **Modular Design:** Strict separation of concerns between the mathematical arrangement engine and the conversational MCP interface.

---

## Input Requirements & System Constraints

To ensure clean transcription and stable execution, please keep the following operational bounds in mind:

* **Audio Input:** For the best arrangement accuracy, upload isolated vocal tracks (acapellas) or single-instrument solos. Dense, full-mix tracks with backing instruments will confuse the tracking neural network and introduce chordal artifacts.
* **Local Hardware Limitations:** The local MCP agent performs machine learning inference using your machine's CPU. To prevent system timeouts or memory spikes, it is highly recommended to restrict local audio inputs to clips under 30–60 seconds. For full-length tracks, utilize the cloud pipeline method.

---
Run the engine natively as a tool inside Claude Desktop to allow for conversational music processing.

### 1. Installation

Clone the repository and install the dependencies into a local Python environment:

```bash
git clone https://github.com/YOUR-USERNAME/harmony-agent.git
cd harmony-agent
pip install -r requirements.txt
```

### 2. Configuration

Add the server to your `claude_desktop_config.json` (located at `%APPDATA%\Claude\claude_desktop_config.json` on Windows or `~/Library/Application Support/Claude/claude_desktop_config.json` on Mac).

Ensure you replace the paths with your absolute system paths:

```json
{
  "mcpServers": {
    "harmony-agent": {
      "command": "C:\\Path\\To\\Your\\Python\\Environment\\python.exe",
      "args": [
        "C:\\Path\\To\\harmony-agent\\server.py"
      ]
    }
  }
}
```

### 3. Example Prompt

Restart Claude Desktop, and prompt:

> "I have an audio file at `C:\Path\To\Your\Audio\File\audio.mp3`. Please extract the melody, and then use the resulting MIDI file to generate a harmony xml."

## Usage Method 2: Cloud Pipeline (Google Colab)

For processing large `.mp3` files or bypassing local CPU limitations, use the GPU-accelerated cloud pipeline.

1. Open [Google Colab](https://colab.research.google.com/).
2. Click File > Upload Notebook and select `cloud_pipeline.ipynb` from this repository.
3. Open the Files sidebar (folder icon on the left) and upload:
   - `harmony_engine.py` (The core logic)
   - Your target audio file (e.g., `vocals.mp3`)
4. Run the first cell to configure the environment dependencies.
5. Run the second cell to execute the neural network extraction and harmony generation. The final `.xml` score will automatically download to your machine.
