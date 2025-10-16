# Ambit 2.0

An intelligent AI assistant with facial recognition, wake word detection, and multimodal capabilities.

## Features

- 🎙️ Wake word detection ("Hey Ambit")
- 👤 Facial recognition with automatic profile loading
- 🗣️ Real-time speech-to-text and text-to-speech
- 🎨 Image generation on demand
- 🎵 Music generation
- 💬 Persistent conversation memory
- 🧠 Context-aware responses with fact extraction

## Setup

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and fill in your API keys:
   ```bash
   cp .env.example .env
   ```

5. Run the application:
   ```bash
   python main.py
   ```

## Requirements

- Python 3.10+
- Webcam for facial recognition
- Microphone for voice input
- OpenAI API key
- ElevenLabs API key

## Usage

- Say "Hey Ambit" to activate voice interaction
- Press `M` to toggle mute
- Press `F11` to toggle full-screen face mode
- The system automatically recognizes users and loads their profiles

## License

MIT

