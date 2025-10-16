# 🤖 Ambit — Updated System Info Sheet (v1.2)

## 🧠 Core Intelligence

| Component                          | Model / Service               | Description                                                                   |
| ---------------------------------- | ----------------------------- | ----------------------------------------------------------------------------- |
| **LLM Brain**                      | `gpt-5-mini`                  | Handles reasoning, dialogue, and decision-making.                             |
| **Speech-to-Text (STT)**           | `gpt-4o-transcribe`           | Real-time speech transcription.                                               |
| **Text-to-Speech (TTS)**           | `eleven_flash_v2_5`           | Expressive speech output for Ambit’s dialogue.                                |
| **Music Generation**               | ElevenLabs “Eleven Music”     | Creates complete instrumental or vocal tracks using natural language prompts. |
| **Image Generation**               | `gpt-image-1-mini`            | Creates AI-generated images via prompts.                                      |
| **Wake Word Detection**            | `OpenWakeWord` (custom model) | Detects the wake phrase **“Hey Ambit”** using Kyle’s trained model.           |
| **Facial Recognition**             | `DeepFace`                    | Detects and identifies users to load personalized profiles.                   |
| **Voice Activity Detection (VAD)** | `SileroVAD`                   | Detects when speech begins or ends to optimize recording and responsiveness.  |

---

## 🖥️ User Interface

**Framework:** Python-based (preferably PySide6 for performance and flexibility).

### Layout

* **Left Side:**

  * Live camera feed.
  * **Green bounding box** dynamically tracks recognized faces.
* **Right Side:**

  * Chat interface displaying both user and Ambit responses.
* **Full Screen Mode (“Face Mode”):**

  * Robotic face display with an **animated waveform mouth** that syncs to Ambit’s speech.

### Interaction

* **Wake Phrase:** “Hey Ambit” activates listening mode.
* **Always Listening:** Ambit continuously runs VAD, wakeword, and facial recognition systems simultaneously.
* **Mute Shortcut:** Press **M** to toggle mute (only works when the chat box isn’t selected).
* **Conversation End:** Sessions only end if the user explicitly says “the conversation is over” or closes the app.

---

## 👤 Profile System

### Detection Flow

1. **Facial Recognition (DeepFace):** Detects and identifies user.
2. **Existing Profile:** Loads the user’s profile and injects context (up to **100k tokens**) into the conversation.
3. **Unknown User:** Prompts for:

   * Name (can be alias)
   * Age (for contextual purposes)
   * Interests
   * Consent checkbox (required)

### Timeout

* If the user leaves the frame, Ambit keeps their profile active for **60 seconds** before unloading.

### Data Storage

* Profiles are stored in a **local SQLite database**.
* All generated assets (images, songs, etc.) are saved inside **user-specific folders** under Ambit’s directory structure.

---

## 💾 Data Handling & Memory

| Type                 | Description                                                                                                        |
| -------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **Raw Messages**     | Every spoken and generated message is stored locally with timestamps.                                              |
| **Facts Extraction** | After every 10 messages or session end, Ambit extracts new personal data points (e.g., likes, birthday, projects). |
| **Deduplication**    | Runs automatically on shutdown — ensures no duplicate entries without altering or paraphrasing information.        |
| **No RAG Memory:**   | Contexts are stored locally and loaded directly per user session.                                                  |

---

## 🧩 Function Calling Capabilities

| Function             | Purpose                                                      | Model / API               |
| -------------------- | ------------------------------------------------------------ | ------------------------- |
| **make_image**       | Generate an image from text.                                 | `gpt-image-1-mini`        |
| **make_song**        | Create a complete music track (instrumental or with vocals). | ElevenLabs “Eleven Music” |
| **speak_expressive** | Speak in expressive tones or styles.                         | `eleven_v3`               |

---

## 📊 Telemetry & Stats

Ambit tracks local system statistics for developer tuning and performance review:

* Number of wakeword activations
* Average response time
* Average transcription latency
* STT accuracy (WER estimation)
* Session duration
* Active user count
* Total conversations and message logs

---

## ⚙️ System Behavior Summary

| Feature                  | Behavior                                                                     |
| ------------------------ | ---------------------------------------------------------------------------- |
| **Always Listening**     | Active unless muted.                                                         |
| **Face Recognition**     | Always running; switches user profiles dynamically.                          |
| **Profile Timeout**      | 60 seconds after last detection.                                             |
| **Conversation End**     | Only when user says so or closes the app.                                    |
| **Mute Control**         | Keybind: `M`.                                                                |
| **Token Limit**          | 100,000 tokens of user context.                                              |
| **Filters**              | None — full personality mode always active.                                  |
| **Multilingual Support** | Disabled (English only).                                                     |
| **Privacy**              | No manual profile selection; face recognition handles it automatically.      |
| **Local Data**           | All data (profiles, messages, assets) stored locally and organized per user. |

---

## 🧠 Future Extensions

* Add facial expression-based emotion analysis for richer reactions.
* Upgrade robotic face with animated eyes and blinking.
* Add cloud backup & migration tool for profiles.
* Optional “low power” mode for passive listening only.

---