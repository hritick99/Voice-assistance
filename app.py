#!/usr/bin/env python3
import asyncio
import websockets
import json
import sounddevice as sd
import numpy as np
import base64
import os
import threading
import queue
import re
from threading import Event

# Try to import aiohttp, provide fallback if not available
try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    print("⚠️ aiohttp not installed. Web search will be disabled.")
    print("Install with: pip install aiohttp")

class OpenAIRealtimeChatbot:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.websocket = None
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.loop = None
        self.stop_event = Event()
        self.conversation_active = False
        
        # Audio configuration
        self.SAMPLE_RATE = 24000  # OpenAI Realtime API uses 24kHz
        self.CHANNELS = 1
        self.CHUNK_SIZE = 1024
        
        # Timing configuration
        self.LISTEN_DURATION = 10  # seconds to listen
        self.BREAK_DURATION = 3    # seconds to break after response (increased)
        self.RESPONSE_TIMEOUT = 90  # Maximum time to wait for complete response
        self.audio_buffer_has_content = False
        
        # Audio playback
        self.audio_chunks = []
        self.is_playing = False
        self.playback_stream = None
        self.response_complete = False
        self.response_start_time = None
        
        # Web search capability
        self.search_enabled = AIOHTTP_AVAILABLE
        
        # List available audio devices
        print("Available audio devices:")
        print(sd.query_devices())
        
    async def connect(self):
        """Connect to OpenAI Realtime API"""
        uri = f"wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-10-01"
        
        headers = [
            ("Authorization", f"Bearer {self.api_key}"),
            ("OpenAI-Beta", "realtime=v1")
        ]
        
        try:
            self.websocket = await websockets.connect(
                uri,
                additional_headers=headers,
                ping_interval=30,  # Increased ping interval
                ping_timeout=20,   # Increased ping timeout
                close_timeout=15   # Increased close timeout
            )
            print("✅ Connected to OpenAI Realtime API")
            
            # Store the current event loop
            self.loop = asyncio.get_event_loop()
            
            await self.configure_session()
            return True
            
        except Exception as e:
            print(f"❌ Failed to connect: {e}")
            return False
    
    async def configure_session(self):
        """Configure the session for streaming audio"""
        search_instruction = ""
        if self.search_enabled:
            search_instruction = """

When someone asks about:
- Recent events (after 2023)
- Current information (like current leaders, recent news, latest developments)
- Real-time data (weather, stock prices, etc.)
- Information you're uncertain about due to your knowledge cutoff

Acknowledge that you're looking for current information and provide comprehensive answers."""
        
        config = {
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "instructions": f"""You are a helpful voice assistant{" with access to real-time information through web search" if self.search_enabled else ""}. {search_instruction}

For general knowledge questions that don't require current information, answer directly from your training data.

Always provide detailed, comprehensive responses and speak naturally.""",
                "voice": "alloy",
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
                "input_audio_transcription": {
                    "model": "whisper-1"
                },
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.9,
                    "prefix_padding_ms": 100,
                    "silence_duration_ms": 2000
                },
                "max_response_output_tokens": 4096,  # Reduced to maximum allowed
                "temperature": 0.7
            }
        }
        
        await self.websocket.send(json.dumps(config))
        if self.search_enabled:
            print("🔧 Session configured with intelligent search capability")
        else:
            print("🔧 Session configured (web search disabled)")
    
    def audio_callback(self, indata, frames, time, status):
        """Callback function for timed audio recording"""
        if status:
            print(f"Audio status: {status}")
        
        if self.is_recording and not self.stop_event.is_set():
            try:
                # Convert float32 to int16
                audio_data = (indata[:, 0] * 32767).astype(np.int16)
                audio_bytes = audio_data.tobytes()
                
                # Volume level detection for visual feedback
                volume = np.abs(indata[:, 0]).mean()
                
                # Only send audio if there's meaningful sound
                if volume > 0.005:  # Lower threshold to capture more speech
                    # Simple visual feedback
                    if volume > 0.01:
                        print("🎵", end="", flush=True)
                    else:
                        print(".", end="", flush=True)
                    
                    # Put audio data in queue for async processing
                    self.audio_queue.put(audio_bytes)
            except Exception as e:
                print(f"Error in audio callback: {e}")
    
    async def audio_sender(self):
        """Process audio queue and send to OpenAI"""
        while self.is_recording and not self.stop_event.is_set():
            try:
                # Get audio data from queue (non-blocking)
                if not self.audio_queue.empty():
                    audio_bytes = self.audio_queue.get_nowait()
                    await self.send_audio_chunk(audio_bytes)
                else:
                    # Small delay to prevent busy waiting
                    await asyncio.sleep(0.01)
            except queue.Empty:
                await asyncio.sleep(0.01)
            except Exception as e:
                print(f"Error in audio sender: {e}")
                break
    
    async def send_audio_chunk(self, audio_bytes):
        """Send audio chunk to OpenAI"""
        if not self.websocket:
            return
        
        try:
            audio_base64 = base64.b64encode(audio_bytes).decode()
            
            message = {
                "type": "input_audio_buffer.append",
                "audio": audio_base64
            }
            
            await self.websocket.send(json.dumps(message))
            self.audio_buffer_has_content = True  # Mark that we have audio content
        except Exception as e:
            print(f"Error sending audio chunk: {e}")
    
    async def commit_audio_and_respond(self):
        """Commit audio buffer and request response"""
        if not self.websocket:
            return
        
        try:
            # Only commit if we have audio content
            if self.audio_buffer_has_content:
                # Commit the audio buffer
                commit_message = {"type": "input_audio_buffer.commit"}
                await self.websocket.send(json.dumps(commit_message))
                
                print("\n📤 Processing your speech...")
                self.audio_buffer_has_content = False  # Reset flag
                
                # Don't request response immediately - wait for transcription
                # The response will be triggered after we potentially search
                
            else:
                print("\n🔇 No speech detected, skipping this cycle...")
                # Skip to break and next cycle
                if self.conversation_active:
                    print(f"⏳ Taking {self.BREAK_DURATION}s break...")
                    await asyncio.sleep(self.BREAK_DURATION)
                    if self.conversation_active and not self.stop_event.is_set():
                        await self.record_for_duration(self.LISTEN_DURATION)
        except Exception as e:
            print(f"Error committing audio: {e}")
    
    async def record_for_duration(self, duration: float):
        """Record audio for a specific duration"""
        self.is_recording = True
        self.audio_buffer_has_content = False  # Reset flag
        
        # Clear audio queue
        while not self.audio_queue.empty():
            self.audio_queue.get()
        
        print(f"🎤 Listening for {duration} seconds... Speak now!")
        
        # Start audio stream
        self.stream = sd.InputStream(
            samplerate=self.SAMPLE_RATE,
            channels=self.CHANNELS,
            dtype=np.float32,
            callback=self.audio_callback,
            blocksize=self.CHUNK_SIZE
        )
        self.stream.start()
        
        # Start audio sender task
        audio_task = asyncio.create_task(self.audio_sender())
        
        # Record for the specified duration
        await asyncio.sleep(duration)
        
        # Stop recording
        self.is_recording = False
        
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()
        
        # Cancel audio task
        audio_task.cancel()
        try:
            await audio_task
        except asyncio.CancelledError:
            pass
        
        print(f"\n⏸️ Finished listening ({duration}s)")
        
        # Commit audio and request response
        await self.commit_audio_and_respond()
    
    def play_audio(self, audio_data: bytes):
        """Add audio chunk to playback buffer"""
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            audio_float = audio_array.astype(np.float32) / 32767.0
            
            # Add to audio chunks
            self.audio_chunks.extend(audio_float)
            
            # Start playback stream if not already playing
            if not self.is_playing:
                self.start_audio_playback()
                
        except Exception as e:
            if not self.stop_event.is_set():
                print(f"❌ Error processing audio: {e}")
    
    def start_audio_playback(self):
        """Start continuous audio playback"""
        if self.is_playing:
            return
            
        try:
            self.is_playing = True
            
            def audio_callback(outdata, frames, time, status):
                if status:
                    print(f"Playback status: {status}")
                
                if len(self.audio_chunks) >= frames:
                    # Get the required number of frames
                    chunk = self.audio_chunks[:frames]
                    self.audio_chunks = self.audio_chunks[frames:]
                    
                    # Output the audio
                    outdata[:, 0] = chunk
                else:
                    # Not enough data, output silence
                    outdata.fill(0)
            
            # Create output stream
            self.playback_stream = sd.OutputStream(
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype=np.float32,
                callback=audio_callback,
                blocksize=1024
            )
            self.playback_stream.start()
            
        except Exception as e:
            self.is_playing = False
            if not self.stop_event.is_set():
                print(f"❌ Error starting playback: {e}")
    
    async def wait_for_audio_completion(self):
        """Wait for audio playback to complete"""
        max_wait_time = 30  # Maximum wait time in seconds
        wait_start = asyncio.get_event_loop().time()
        
        print("\n🎵 Waiting for audio to complete...")
        
        while self.is_playing and len(self.audio_chunks) > 0:
            await asyncio.sleep(0.1)
            
            # Check if we've waited too long
            if asyncio.get_event_loop().time() - wait_start > max_wait_time:
                print("⚠️ Audio completion timeout")
                break
                
            # Also check if conversation was stopped
            if self.stop_event.is_set() or not self.conversation_active:
                break
        
        # Give a small additional buffer for the last audio to play
        await asyncio.sleep(1.0)
        
        # Now stop the playback
        self.stop_audio_playback()
        print("🔇 Audio playback completed")
    
    async def search_and_enhance_response(self, transcript: str):
        """Check if we need to search and enhance the response"""
        if not self.search_enabled:
            return False
            
        # Keywords that suggest we need current information
        search_triggers = [
            'gpt-5', 'gpt 5', 'current', 'recent', 'latest', 'today', 'now', 
            'prime minister', 'president', 'news', '2024', '2025', 'what happened',
            'current events', 'stock price', 'weather', 'who is the', 'latest version'
        ]
        
        # Check if the transcript contains search triggers
        transcript_lower = transcript.lower()
        should_search = any(trigger in transcript_lower for trigger in search_triggers)
        
        if should_search:
            # Extract a search query from the transcript
            search_query = transcript
            
            # Clean up the query
            search_query = search_query.replace("who is the", "").replace("what is", "").strip()
            
            print(f"🔍 Detected need for current information: {search_query}")
            
            # Perform the search
            search_results = await self.search_web(search_query)
            
            # Add search context to the conversation
            search_context = {
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": f"Here is current information I found about '{search_query}':\n\n{search_results}\n\nPlease provide a comprehensive response based on this current information and your knowledge."
                        }
                    ]
                }
            }
            
            await self.websocket.send(json.dumps(search_context))
            return True
        
        return False
    
    async def search_web(self, query: str):
        """Search the web for current information using DuckDuckGo Instant Answers API"""
        if not self.search_enabled:
            return "Web search is not available (aiohttp not installed)."
            
        try:
            print(f"\n🔍 Quick search for: {query}")
            
            # Use DuckDuckGo Instant Answer API (faster, no HTML parsing)
            api_url = f"https://api.duckduckgo.com/?q={query.replace(' ', '+')}&format=json&no_html=1&skip_disambig=1"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(api_url, timeout=5) as response:  # Reduced timeout
                    if response.status == 200:
                        data = await response.json()
                        
                        results = []
                        
                        # Get instant answer
                        if data.get('Answer'):
                            results.append(f"Direct Answer: {data['Answer']}")
                        
                        # Get abstract
                        if data.get('Abstract'):
                            results.append(f"Summary: {data['Abstract']}")
                        
                        # Get definition
                        if data.get('Definition'):
                            results.append(f"Definition: {data['Definition']}")
                        
                        # Get related topics (first few)
                        related_topics = data.get('RelatedTopics', [])[:3]
                        for topic in related_topics:
                            if isinstance(topic, dict) and topic.get('Text'):
                                results.append(f"Related: {topic['Text'][:200]}...")
                        
                        if results:
                            search_summary = f"Quick search results for '{query}':\n\n"
                            search_summary += "\n\n".join(results[:3])  # Limit to 3 results
                            print("✅ Quick search completed")
                            return search_summary[:1500]  # Shorter limit for faster processing
                        else:
                            # Fallback to simple web search if no instant answers
                            return await self.fallback_search(query)
                    else:
                        return await self.fallback_search(query)
                        
        except Exception as e:
            print(f"❌ Quick search error: {e}")
            return await self.fallback_search(query)
    
    async def fallback_search(self, query: str):
        """Fallback search method"""
        try:
            # Simple DuckDuckGo search with faster parsing
            search_url = f"https://lite.duckduckgo.com/lite/?q={query.replace(' ', '+')}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, timeout=3) as response:  # Very short timeout
                    if response.status == 200:
                        html_content = await response.text()
                        
                        # Very simple text extraction
                        # Look for lines that might contain useful information
                        lines = html_content.split('\n')
                        useful_lines = []
                        
                        for line in lines:
                            line = line.strip()
                            if (len(line) > 50 and 
                                query.lower() in line.lower() and 
                                not line.startswith('<') and
                                len(useful_lines) < 3):
                                useful_lines.append(line[:200])
                        
                        if useful_lines:
                            search_summary = f"Search found for '{query}':\n\n"
                            search_summary += "\n".join(useful_lines)
                            print("✅ Fallback search completed")
                            return search_summary[:1000]
            
            # If all searches fail, return a helpful message
            return f"I searched for '{query}' but had trouble getting current results. Let me provide what I know from my training data."
            
        except Exception as e:
            print(f"❌ Fallback search error: {e}")
            return f"Search temporarily unavailable. Let me answer from my knowledge base."
    
    def stop_audio_playback(self):
        """Stop audio playback"""
        self.is_playing = False
        self.audio_chunks = []
        
        if self.playback_stream:
            try:
                self.playback_stream.stop()
                self.playback_stream.close()
                self.playback_stream = None
            except:
                pass
    
    async def handle_response(self, message: dict):
        """Handle different types of responses from OpenAI"""
        msg_type = message.get("type")
        
        if msg_type == "response.audio.delta":
            # Play audio chunk immediately
            audio_base64 = message.get("delta", "")
            if audio_base64:
                print("🔊", end="", flush=True)
                audio_data = base64.b64decode(audio_base64)
                self.play_audio(audio_data)
        
        elif msg_type == "response.text.delta":
            text = message.get("delta", "")
            print(f"{text}", end="", flush=True)
        
        elif msg_type == "response.done":
            self.response_complete = True
            print("\n✅ Response complete")
            
            # Wait for audio playback to finish before proceeding
            await self.wait_for_audio_completion()
            
            if self.conversation_active:
                print(f"⏳ Taking {self.BREAK_DURATION}s break...")
                await asyncio.sleep(self.BREAK_DURATION)
                # Start next recording cycle
                if self.conversation_active and not self.stop_event.is_set():
                    await self.record_for_duration(self.LISTEN_DURATION)
        
        elif msg_type == "conversation.item.input_audio_transcription.completed":
            transcript = message.get("transcript", "")
            print(f"\n👤 You said: \"{transcript}\"")
            print("🤖 Assistant: ", end="", flush=True)
            
            # Check if we need to search for current information
            try:
                search_performed = await asyncio.wait_for(
                    self.search_and_enhance_response(transcript), 
                    timeout=10  # 10 second timeout for search
                )
            except asyncio.TimeoutError:
                print("⚠️ Search timed out, proceeding with basic response")
                search_performed = False
            except Exception as e:
                print(f"⚠️ Search error: {e}")
                search_performed = False
            
            # Always request a response after processing
            response_message = {"type": "response.create"}
            await self.websocket.send(json.dumps(response_message))
        
        elif msg_type == "conversation.item.input_audio_transcription.failed":
            print("\n❌ Transcription failed")
            # Still request a response even if transcription failed
            response_message = {"type": "response.create"}
            await self.websocket.send(json.dumps(response_message))
        
        elif msg_type == "input_audio_buffer.speech_started":
            # Ignore during our timed recording
            pass
            
        elif msg_type == "input_audio_buffer.speech_stopped":
            # Ignore during our timed recording  
            pass
        
        elif msg_type == "response.created":
            print("🎬 Generating response...")
            # Clear any previous audio chunks and reset flags
            self.stop_audio_playback()
            self.response_complete = False
            self.response_start_time = asyncio.get_event_loop().time()
        
        elif msg_type == "error":
            error_details = message.get("error", {})
            print(f"\n❌ Error: {error_details}")
        
        elif msg_type in ["session.created", "session.updated"]:
            print(f"✅ {msg_type.replace('_', ' ').title()}")
    
    async def listen_for_responses(self):
        """Listen for messages from OpenAI"""
        try:
            async for message in self.websocket:
                if self.stop_event.is_set():
                    break
                try:
                    data = json.loads(message)
                    await self.handle_response(data)
                except json.JSONDecodeError:
                    if not self.stop_event.is_set():
                        print(f"❌ Failed to parse message: {message}")
        except websockets.exceptions.ConnectionClosed as e:
            if not self.stop_event.is_set():
                print(f"\n🔌 Connection closed: {e}")
        except Exception as e:
            if not self.stop_event.is_set():
                print(f"\n❌ Error receiving messages: {e}")
    
    async def start_conversation(self):
        """Start the timed conversation cycle"""
        self.conversation_active = True
        print("🚀 Starting conversation cycle!")
        print(f"📋 Cycle: Listen {self.LISTEN_DURATION}s → AI responds → Break {self.BREAK_DURATION}s → Repeat")
        print("💡 Type 'stop' or 'quit' anytime to control the conversation")
        print("🔇 Input prompts are minimized during conversation to avoid interference")
        
        # Start the first recording cycle
        await self.record_for_duration(self.LISTEN_DURATION)
    
    async def stop_conversation(self):
        """Stop the conversation cycle"""
        self.conversation_active = False
        self.is_recording = False
        self.stop_event.set()
        
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()
        
        # Stop audio playback
        self.stop_audio_playback()
        
        # Stop all sounddevice operations
        try:
            sd.stop()
        except:
            pass
        
        print("🛑 Conversation stopped")
    
    async def get_user_input(self):
        """Get user input without blocking the event loop"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, input)
    
    async def run_conversation(self):
        """Main conversation loop"""
        print("\n🎙️ Timed Voice Chatbot Ready!")
        print("=" * 60)
        print("Commands:")
        print("- 'start' - Begin timed conversation cycle")
        print("- 'stop' - End conversation cycle")
        print("- 'quit' - Exit application")
        print("=" * 60)
        if self.search_enabled:
            print("🌐 Web Search: Enabled - AI can search for current information")
        else:
            print("⚠️ Web Search: Disabled - Install aiohttp for search capability")
        print(f"⏱️  Timing: {self.LISTEN_DURATION}s listening → AI response (up to 60s) → {self.BREAK_DURATION}s break → repeat")
        print("=" * 60)
        
        # Start listening for responses in background
        listen_task = asyncio.create_task(self.listen_for_responses())
        
        try:
            while True:
                try:
                    if self.conversation_active:
                        # Don't show prompts during active conversation to avoid interference
                        try:
                            user_input = await asyncio.wait_for(self.get_user_input(), timeout=0.1)
                            user_input = user_input.strip().lower()
                        except asyncio.TimeoutError:
                            continue  # Keep the conversation loop active
                    else:
                        print(f"\n💬 Command (start/quit): ", end="", flush=True)
                        user_input = await self.get_user_input()
                        user_input = user_input.strip().lower()
                    
                except (EOFError, KeyboardInterrupt):
                    break
                
                if user_input == 'quit':
                    break
                elif user_input == 'start':
                    if not self.conversation_active:
                        await self.start_conversation()
                    else:
                        print("Conversation already active!")
                elif user_input == 'stop':
                    if self.conversation_active:
                        await self.stop_conversation()
                    else:
                        print("No active conversation to stop!")
                elif user_input == '':
                    continue
                else:
                    if user_input and self.conversation_active:
                        print(f"Unknown command: '{user_input}'. Use 'stop' or 'quit'")
                    elif user_input:
                        print(f"Unknown command: '{user_input}'. Use 'start', 'stop', or 'quit'")
        
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
        
        finally:
            # Proper cleanup
            await self.stop_conversation()
            
            # Cancel listening task
            if not listen_task.done():
                listen_task.cancel()
                try:
                    await asyncio.wait_for(listen_task, timeout=1.0)
                except (asyncio.CancelledError, asyncio.TimeoutError):
                    pass
            
            # Close websocket
            if self.websocket:
                try:
                    await self.websocket.close()
                except:
                    pass

async def main():
    print("🚀 OpenAI Realtime Voice Chatbot with Web Search")
    print("=" * 50)
    
    # Get API key
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        api_key = input("🔑 Enter your OpenAI API key: ").strip()
        if not api_key:
            print("❌ API key is required!")
            return
    
    if AIOHTTP_AVAILABLE:
        print("🌐 Web search capability enabled - AI can look up current information!")
    else:
        print("⚠️ Web search disabled - install aiohttp to enable: pip install aiohttp")
    
    # Create and run chatbot
    chatbot = OpenAIRealtimeChatbot(api_key)
    
    if await chatbot.connect():
        await chatbot.run_conversation()
    else:
        print("❌ Failed to connect to OpenAI Realtime API")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()