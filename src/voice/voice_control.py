"""Voice control module using Faster-Whisper."""
import sys
import threading
import queue
import sounddevice as sd
import numpy as np
from pathlib import Path
from faster_whisper import WhisperModel

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.logger import setup_logger


class VoiceController:
    """Voice command recognition and processing."""
    
    # Vietnamese commands mapping
    COMMANDS = {
        # Detection control
        "bật phát hiện": "enable_detection",
        "bat phat hien": "enable_detection",
        "tắt phát hiện": "disable_detection",
        "tat phat hien": "disable_detection",
        
        # Screenshot/Recording
        "chụp ảnh": "take_screenshot",
        "chup anh": "take_screenshot",
        "lưu clip": "save_clip",
        "luu clip": "save_clip",
        "lưu clip mười giây": "save_clip_10s",
        "luu clip muoi giay": "save_clip_10s",
        
        # System
        "tạm dừng": "pause",
        "tam dung": "pause",
        "tiếp tục": "resume",
        "tiep tuc": "resume",
        "thoát": "quit",
        "thoat": "quit",
        
        # UI
        "toàn màn hình": "fullscreen",
        "toan man hinh": "fullscreen",
        "hiện trợ giúp": "show_help",
        "hien tro giup": "show_help",
    }
    
    def __init__(self, model_size="small", device="cpu", compute_type="int8"):
        """Initialize voice controller.
        
        Args:
            model_size: Whisper model size (tiny, base, small, medium, large)
            device: cpu or cuda
            compute_type: int8, int16, float16, float32
        """
        self.logger = setup_logger()
        self.running = False
        self.audio_queue = queue.Queue()
        self.command_callbacks = {}
        
        # Load Whisper model
        self.logger.info(f"Loading Whisper model: {model_size}")
        try:
            self.model = WhisperModel(
                model_size,
                device=device,
                compute_type=compute_type,
                download_root=str(Path.home() / ".cache" / "whisper")
            )
            self.logger.info("Whisper model loaded successfully")
        except Exception as e:
            self.logger.error(f"Failed to load Whisper model: {e}")
            raise
        
        # Audio settings
        self.sample_rate = 16000
        self.channels = 1
        self.chunk_duration = 2  # Shorter: 2 seconds (was 3)
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.silence_threshold = 0.01  # Energy threshold for silence detection
        
    def register_command(self, command_id, callback):
        """Register callback for command.
        
        Args:
            command_id: Command identifier (e.g., "enable_detection")
            callback: Function to call when command is recognized
        """
        self.command_callbacks[command_id] = callback
        self.logger.info(f"Registered command: {command_id}")
    
    def audio_callback(self, indata, frames, time, status):
        """Audio stream callback."""
        if status:
            self.logger.warning(f"Audio status: {status}")
        
        # Add to queue
        self.audio_queue.put(indata.copy())
    
    def process_audio(self):
        """Process audio chunks and recognize commands."""
        while self.running:
            try:
                # Get audio chunk
                audio_data = self.audio_queue.get(timeout=1)
                
                # Convert to float32
                audio = audio_data.flatten().astype(np.float32)
                
                # Skip if too quiet
                if np.max(np.abs(audio)) < 0.01:
                    continue
                
                # Transcribe
                segments, info = self.model.transcribe(
                    audio,
                    language="vi",
                    beam_size=5,
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=500)
                )
                
                # Get text
                text = " ".join([segment.text.strip() for segment in segments])
                text_lower = text.lower()
                
                if text:
                    self.logger.info(f"Recognized: '{text}'")
                    
                    # Match command
                    for cmd_phrase, cmd_id in self.COMMANDS.items():
                        if cmd_phrase in text_lower:
                            self.logger.info(f"Matched command: {cmd_id}")
                            
                            # Execute callback
                            if cmd_id in self.command_callbacks:
                                try:
                                    self.command_callbacks[cmd_id]()
                                except Exception as e:
                                    self.logger.error(f"Command callback error: {e}")
                            break
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Audio processing error: {e}", exc_info=True)
    
    def start(self):
        """Start voice control."""
        if self.running:
            return
        
        self.logger.info("Starting voice control...")
        self.running = True
        
        # Start audio stream
        self.stream = sd.InputStream(
            callback=self.audio_callback,
            channels=self.channels,
            samplerate=self.sample_rate,
            blocksize=self.chunk_size,
            dtype=np.float32
        )
        self.stream.start()
        
        # Start processing thread
        self.process_thread = threading.Thread(target=self.process_audio, daemon=True)
        self.process_thread.start()
        
        self.logger.info("Voice control started")
        self.logger.info(f"Listening for Vietnamese commands...")
        self.logger.info(f"Available commands: {list(set(self.COMMANDS.values()))}")
    
    def stop(self):
        """Stop voice control."""
        if not self.running:
            return
        
        self.logger.info("Stopping voice control...")
        self.running = False
        
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()
        
        if hasattr(self, 'process_thread'):
            self.process_thread.join(timeout=2)
        
        self.logger.info("Voice control stopped")


def test_voice_controller():
    """Test voice controller."""
    print("=" * 60)
    print("Voice Controller Test")
    print("=" * 60)
    print("\nVietnamese Commands:")
    print("  'bật phát hiện'  - Enable detection")
    print("  'tắt phát hiện'  - Disable detection")
    print("  'chụp ảnh'       - Take screenshot")
    print("  'lưu clip'       - Save clip")
    print("  'tạm dừng'       - Pause")
    print("  'tiếp tục'       - Resume")
    print("  'thoát'          - Quit")
    print("\nPress Ctrl+C to stop")
    print("=" * 60)
    print()
    
    # Create controller
    controller = VoiceController(model_size="small", device="cpu", compute_type="int8")
    
    # Register test callbacks
    def on_enable():
        print("[COMMAND] Detection ENABLED")
    
    def on_disable():
        print("[COMMAND] Detection DISABLED")
    
    def on_screenshot():
        print("[COMMAND] Taking screenshot...")
    
    def on_save_clip():
        print("[COMMAND] Saving clip...")
    
    def on_pause():
        print("[COMMAND] PAUSED")
    
    def on_resume():
        print("[COMMAND] RESUMED")
    
    def on_quit():
        print("[COMMAND] QUIT requested")
        controller.stop()
    
    controller.register_command("enable_detection", on_enable)
    controller.register_command("disable_detection", on_disable)
    controller.register_command("take_screenshot", on_screenshot)
    controller.register_command("save_clip", on_save_clip)
    controller.register_command("save_clip_10s", on_save_clip)
    controller.register_command("pause", on_pause)
    controller.register_command("resume", on_resume)
    controller.register_command("quit", on_quit)
    
    # Start
    controller.start()
    
    try:
        # Keep alive
        while controller.running:
            import time
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        controller.stop()
    
    print("\nTest complete!")


if __name__ == "__main__":
    test_voice_controller()
