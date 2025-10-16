# Ambit 2.0 Setup Guide

## Prerequisites

- Python 3.10 or higher
- Webcam
- Microphone
- OpenAI API key
- ElevenLabs API key

## Installation Steps

### 1. Clone or Download the Project

```bash
cd "Ambit 2.0"
```

### 2. Create Virtual Environment

```bash
python -m venv venv
```

### 3. Activate Virtual Environment

**On macOS/Linux:**
```bash
source venv/bin/activate
```

**On Windows:**
```cmd
venv\Scripts\activate.bat
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` and add your API keys:
```
OPENAI_API_KEY=your_openai_api_key_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
```

### 6. Create Data Directories

```bash
mkdir -p data/users
mkdir -p data/models
```

## Running Ambit 2.0

### Using the Run Scripts

**On macOS/Linux:**
```bash
./run.sh
```

**On Windows:**
```cmd
run.bat
```

### Manual Start

```bash
python main.py
```

## First Time Setup

When you first run Ambit 2.0:

1. **Camera Access**: Grant camera permissions when prompted
2. **Microphone Access**: Grant microphone permissions when prompted
3. **Face Recognition**: When a face is detected, you'll be prompted to create a profile
4. **Profile Creation**: Enter your name, age, and interests

## Usage

### Voice Interaction

1. Say **"Hey Ambit"** to activate voice listening
2. Speak your request or question
3. Ambit will respond with voice and display text in the chat

### Text Interaction

1. Type your message in the text input at the bottom
2. Press Enter or click "Send"
3. Ambit will respond in the chat

### Keyboard Shortcuts

- **M**: Toggle mute/unmute
- **F11**: Toggle full-screen face mode
- **Esc**: Exit face mode
- **Ctrl+Q**: Quit application

### Face Mode

Press **F11** to enter full-screen "Face Mode" with an animated robotic face. The mouth animates in sync with speech output.

## Function Capabilities

Ambit can:

- **Generate Images**: "Create an image of a sunset over the ocean"
- **Generate Music**: "Make me a relaxing piano piece"
- **Speak Expressively**: Ambit uses emotional audio tags for expressive speech

## Memory System

Ambit automatically:

- Remembers facts about you from conversations
- Extracts information every 10 messages
- Loads your context when you're recognized
- Deduplicates facts on shutdown

## Troubleshooting

### Camera Not Working

- Check camera permissions in system settings
- Ensure no other application is using the camera
- Try restarting the application

### Microphone Not Working

- Check microphone permissions
- Verify microphone is selected as default input device
- Test microphone in system settings

### API Errors

- Verify API keys are correctly set in `.env`
- Check API key validity and credits
- Review logs in `ambit.log`

### Face Recognition Issues

- Ensure good lighting conditions
- Position face directly toward camera
- Remove any obstructions (glasses, hats, etc.)

## File Structure

```
Ambit 2.0/
├── backend/           # Flask backend services
│   ├── services/      # Audio, Vision, AI services
│   ├── blueprints/    # REST API routes
│   ├── utils/         # Utility functions
│   ├── models.py      # Database models
│   └── app.py         # Flask app
├── frontend/          # PySide6 UI
│   ├── widgets/       # UI components
│   └── main_window.py # Main window
├── data/              # User data and database
│   ├── users/         # User-specific folders
│   ├── models/        # Wake word models
│   └── ambit.db       # SQLite database
├── main.py            # Application entry point
└── requirements.txt   # Python dependencies
```

## Support

For issues, questions, or contributions, please refer to the project documentation or open an issue on the repository.

## Privacy

All data is stored locally on your machine. No data is sent to external servers except:
- Voice transcriptions to OpenAI
- AI chat messages to OpenAI
- TTS requests to ElevenLabs
- Image generation requests to OpenAI
- Music generation requests to ElevenLabs

Face recognition and all user data remain on your local machine.

