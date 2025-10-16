# Ambit 2.0 Quick Start

Get Ambit 2.0 running in 5 minutes!

## Prerequisites

- Python 3.10+
- Webcam & Microphone
- OpenAI API key: https://platform.openai.com/api-keys
- ElevenLabs API key: https://elevenlabs.io/

## Installation (3 steps)

### 1. Setup Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate.bat  # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Keys

```bash
# Copy example config
cp .env.example .env

# Edit .env and add your keys:
# OPENAI_API_KEY=sk-...
# ELEVENLABS_API_KEY=...
```

### 3. Run Ambit

```bash
# Using run script (recommended)
./run.sh  # macOS/Linux
# OR
run.bat   # Windows

# Or manually
python main.py
```

## First Use

1. **Grant Permissions**: Allow camera and microphone access
2. **Create Profile**: When your face is detected, click "Create Profile"
3. **Start Chatting**: Type a message or say "Hey Ambit"

## Key Controls

- **Say "Hey Ambit"**: Activate voice mode
- **Type & Enter**: Send text message
- **M Key**: Toggle mute
- **F11**: Full-screen face mode
- **Esc**: Exit face mode

## Try These Commands

```
"Create an image of a sunset over mountains"
"Tell me about yourself"
"Make me a relaxing song"
"What can you do?"
```

## Need Help?

- Check `SETUP.md` for detailed installation
- View `IMPLEMENTATION_SUMMARY.md` for technical details
- Check `ambit.log` for error messages

## Common Issues

**Camera not working?**
- Check system permissions
- Close other apps using camera

**No voice detection?**
- Check microphone permissions
- Verify microphone is working

**API errors?**
- Verify API keys in `.env`
- Check API credits/quota

## What's Next?

- Customize settings in `.env`
- Train custom wake word model
- Explore function calling features
- View conversation history in database

Enjoy using Ambit 2.0! 🤖

