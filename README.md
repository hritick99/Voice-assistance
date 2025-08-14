# 🎙️ OpenAI Realtime Voice Chatbot

<div align="center">

![Python](https://img.shields.io/badge/python-v3.8+-blue.svg)
![OpenAI](https://img.shields.io/badge/OpenAI-Realtime%20API-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

**🚀 A sophisticated real-time voice chatbot powered by OpenAI's Realtime API with persistent memory and intelligent web search capabilities**

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Configuration](#-configuration) • [Contributing](#-contributing)

</div>

---

## ✨ Features

### 🎯 **Core Capabilities**
- 🗣️ **Real-time Voice Conversations** - Natural speech-to-speech interaction using OpenAI's latest Realtime API
- 🧠 **Persistent Memory** - Remembers your conversations across sessions using SQLite database
- 🌐 **Intelligent Web Search** - Automatically searches for current information when needed
- 🎵 **High-Quality Audio** - 24kHz audio processing for crystal-clear conversations
- ⚡ **Responsive Design** - Optimized timing for natural conversation flow

### 🛠️ **Advanced Features**
- 📚 **Session Management** - Organize and review your chat history
- 🔍 **Smart Context Awareness** - References previous conversations naturally
- 🎛️ **Configurable Audio Settings** - Adjustable listening duration and sensitivity
- 📊 **Export Capabilities** - Export your chat history to JSON format
- 🔧 **Robust Error Handling** - Graceful recovery from connection and audio issues

---

## 🎬 Demo

```
🎤 Listening for 8 seconds... Speak clearly!
🎵🎵🎵🎵♪♪...

👤 You said: "What's the weather like in New York today?"
🔍 Detected need for current information: weather New York today
✅ Quick search completed
🤖 Assistant: Based on current information, the weather in New York today is...
🔊🔊🔊🔊🔊

✅ Response complete
⏳ Taking 2s break...
🎤 Listening for 8 seconds... Speak now!
```

---

## 🚀 Installation

### Prerequisites
- **Python 3.8+** 
- **OpenAI API Key** with Realtime API access
- **Audio input/output devices** (microphone and speakers)

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/openai-realtime-voice-chatbot.git
cd openai-realtime-voice-chatbot
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

**Required packages:**
```
asyncio
websockets
numpy
sounddevice
aiohttp  # Optional: for web search functionality
```

### 3. Set Up Your API Key

**Option A: Environment Variable**
```bash
export OPENAI_API_KEY="your-api-key-here"
```

**Option B: Runtime Entry**
The application will prompt you for your API key if not set as an environment variable.

---

## 🎯 Usage

### Quick Start
```bash
python app.py
```

### Available Commands

| Command | Description |
|---------|-------------|
| `start` | Begin voice conversation cycle |
| `stop` | End current conversation |
| `history` | Show recent chat sessions |
| `history [n]` | Show last n sessions |
| `clear_history` | Clear all stored history |
| `export_history` | Export history to JSON |
| `help` | Show all commands |
| `quit` | Exit application |

### Conversation Flow

1. **🎤 Listen Phase** (8 seconds) - Speak your message
2. **🤖 AI Response** - AI processes and responds with voice
3. **⏳ Break Phase** (2 seconds) - Brief pause before next cycle
4. **🔄 Repeat** - Cycle continues until stopped

---

## ⚙️ Configuration

### Audio Settings
```python
# In OpenAIRealtimeChatbot class
SAMPLE_RATE = 24000      # Audio sample rate (24kHz)
LISTEN_DURATION = 8      # Seconds to listen for input
BREAK_DURATION = 2       # Seconds between conversations
CHUNK_SIZE = 2048        # Audio processing chunk size
```

### Voice Settings
```python
# Available voices: alloy, echo, fable, onyx, nova, shimmer
"voice": "alloy"
```

### Search Configuration
```python
# Enable/disable web search
search_enabled = AIOHTTP_AVAILABLE
```

---

## 📁 Project Structure

```
openai-realtime-voice-chatbot/
├── app.py                    # Main application file
├── requirements.txt          # Python dependencies
├── README.md                # This file
├── chat_history.db          # SQLite database (created automatically)
└── chat_history_export_*.json  # Exported history files
```

---

## 🧠 How It Works

### 1. **Real-time Audio Processing**
- Captures audio in real-time using `sounddevice`
- Converts to 16-bit PCM format for OpenAI API
- Implements smart voice activity detection

### 2. **WebSocket Communication**
- Maintains persistent connection to OpenAI Realtime API
- Handles real-time audio streaming and text responses
- Implements automatic reconnection and error recovery

### 3. **Intelligent Context Management**
- Stores conversations in SQLite database
- Provides recent context to AI for personalized responses
- Organizes sessions with automatic titling

### 4. **Smart Web Search Integration**
- Detects when current information is needed
- Uses DuckDuckGo API for real-time data
- Seamlessly integrates search results into conversations

---

## 🔧 Troubleshooting

### Common Issues

#### 🎤 **Transcription Failed**
- **Solution**: Speak more clearly and closer to microphone
- **Check**: Microphone permissions and audio input levels
- **Tip**: Reduce background noise for better recognition

#### 🔌 **Connection Issues**
- **Check**: Internet connection stability
- **Verify**: OpenAI API key and Realtime API access
- **Solution**: Restart application if connection drops

#### 🔊 **Audio Problems**
- **List devices**: Application shows available audio devices on startup
- **Check**: Default input/output device settings
- **Update**: Audio drivers if needed

#### 💳 **API Errors**
- **Rate Limits**: Application automatically handles rate limiting
- **Quota**: Ensure sufficient OpenAI credits
- **Access**: Verify Realtime API access in your OpenAI account

---

## 📊 Features in Detail

### 🗄️ **Persistent Memory System**
```sql
-- Sessions table structure
CREATE TABLE sessions (
    session_id TEXT UNIQUE,
    start_time TEXT,
    end_time TEXT,
    title TEXT
);

-- Messages table structure
CREATE TABLE messages (
    session_id TEXT,
    role TEXT,
    content TEXT,
    transcript TEXT,
    timestamp TEXT
);
```

### 🌐 **Web Search Integration**
- **Trigger Detection**: Automatically detects queries needing current information
- **Search Sources**: DuckDuckGo Instant Answers API
- **Fallback Mechanism**: Multiple search strategies for reliability
- **Context Integration**: Seamlessly adds search results to conversation

### 🎛️ **Audio Processing Pipeline**
1. **Capture** → Real-time audio recording
2. **Process** → Convert to OpenAI format
3. **Stream** → Send to Realtime API
4. **Receive** → Get AI audio response
5. **Playback** → Stream audio output

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### 🐛 **Bug Reports**
- Use GitHub Issues to report bugs
- Include detailed reproduction steps
- Provide system information and error logs

### 💡 **Feature Requests**
- Suggest new features via GitHub Issues
- Explain the use case and expected behavior
- Consider implementation complexity

### 🔧 **Pull Requests**
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### 📝 **Development Setup**
```bash
# Clone your fork
git clone https://github.com/yourusername/openai-realtime-voice-chatbot.git

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run in development mode
python app.py
```

---

## 📋 Requirements

### System Requirements
- **OS**: Windows 10+, macOS 10.14+, or Linux
- **Python**: 3.8 or higher
- **Memory**: 2GB RAM minimum
- **Audio**: Microphone and speakers/headphones

### API Requirements
- **OpenAI Account** with Realtime API access
- **Valid API Key** with sufficient credits
- **Internet Connection** for API calls and web search

---

## 🔒 Privacy & Security

### Data Handling
- **Local Storage**: All conversation history stored locally in SQLite
- **No Data Sharing**: Your conversations are not shared with third parties
- **API Security**: Uses secure WebSocket connections (WSS)
- **Key Management**: API keys are handled securely

### Recommendations
- Store API keys as environment variables
- Regularly export and backup your chat history
- Review OpenAI's data usage policies
- Use in private environments for sensitive conversations

---

## 📈 Performance

### Optimizations
- **Efficient Audio Processing**: Optimized chunk sizes and formats
- **Smart Context Management**: Limits context size for performance
- **Connection Pooling**: Reuses WebSocket connections
- **Memory Management**: Automatic cleanup of audio buffers

### Benchmarks
- **Response Time**: Typically 1-3 seconds for simple queries
- **Audio Latency**: <500ms for real-time processing
- **Memory Usage**: ~50-100MB during operation
- **CPU Usage**: Low impact during idle periods

---

## 🎯 Roadmap

### 🔜 **Coming Soon**
- [ ] **Multi-language Support** - Support for non-English conversations
- [ ] **Custom Voice Training** - Train on your own voice patterns
- [ ] **Plugin System** - Extensible architecture for custom features
- [ ] **Mobile App** - iOS and Android applications

### 🎨 **Future Enhancements**
- [ ] **GUI Interface** - Desktop application with visual interface
- [ ] **Voice Commands** - System control via voice commands
- [ ] **Integration APIs** - Connect with external services
- [ ] **Advanced Analytics** - Conversation insights and statistics

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2024 OpenAI Realtime Voice Chatbot

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

## 🙏 Acknowledgments

- **OpenAI** for the incredible Realtime API
- **Python Community** for excellent audio processing libraries
- **Contributors** who help improve this project
- **Users** who provide valuable feedback

---

## 📞 Support

### Getting Help
- 📖 **Documentation**: Check this README for common issues
- 🐛 **Bug Reports**: Create an issue on GitHub
- 💬 **Discussions**: Use GitHub Discussions for questions
- 📧 **Contact**: Reach out via GitHub profile

### Resources
- [OpenAI Realtime API Documentation](https://platform.openai.com/docs/guides/realtime)
- [Python Audio Processing Guide](https://python-sounddevice.readthedocs.io/)
- [WebSocket Protocol](https://websockets.readthedocs.io/)

---

<div align="center">

**⭐ Star this repo if you find it useful! ⭐**

**🔗 [View on GitHub](https://github.com/yourusername/openai-realtime-voice-chatbot) • 📝 [Report Bug](https://github.com/yourusername/openai-realtime-voice-chatbot/issues) • 💡 [Request Feature](https://github.com/yourusername/openai-realtime-voice-chatbot/issues)**

---

*Made with ❤️ by developers who believe in the power of voice AI*

</div>
