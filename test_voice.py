"""Test voice control independently."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.voice.voice_control import VoiceController
from src.core.logger import setup_logger
import time

def main():
    print("=" * 70)
    print("  VOICE CONTROL TEST")
    print("=" * 70)
    print()
    print("Vietnamese Commands:")
    print("  'bật phát hiện'  or  'bat phat hien'   → Enable detection")
    print("  'tắt phát hiện'  or  'tat phat hien'   → Disable detection")
    print("  'chụp ảnh'       or  'chup anh'         → Screenshot")
    print("  'lưu clip'       or  'luu clip'         → Save clip")
    print("  'tạm dừng'       or  'tam dung'         → Pause")
    print("  'tiếp tục'       or  'tiep tuc'         → Resume")
    print("  'thoát'          or  'thoat'            → Quit")
    print()
    print("Speak clearly in Vietnamese!")
    print("Press Ctrl+C to stop")
    print("=" * 70)
    print()
    
    logger = setup_logger()
    
    # Create controller
    print("[1/3] Loading Whisper model (this may take a minute)...")
    try:
        controller = VoiceController(
            model_size="small",
            device="cpu",
            compute_type="int8"
        )
        print("✅ Model loaded")
    except Exception as e:
        print(f"❌ Failed to load model: {e}")
        return
    
    # Register callbacks
    print("[2/3] Registering test callbacks...")
    
    detection_state = True
    
    def enable_detection():
        global detection_state
        detection_state = True
        print("\n🟢 [VOICE COMMAND] Detection ENABLED\n")
    
    def disable_detection():
        global detection_state
        detection_state = False
        print("\n🔴 [VOICE COMMAND] Detection DISABLED\n")
    
    def take_screenshot():
        print("\n📸 [VOICE COMMAND] Taking screenshot\n")
    
    def save_clip():
        print("\n🎥 [VOICE COMMAND] Saving clip\n")
    
    def pause():
        global detection_state
        detection_state = False
        print("\n⏸️ [VOICE COMMAND] PAUSED\n")
    
    def resume():
        global detection_state
        detection_state = True
        print("\n▶️ [VOICE COMMAND] RESUMED\n")
    
    def quit_app():
        print("\n👋 [VOICE COMMAND] Quitting...\n")
        controller.stop()
        sys.exit(0)
    
    controller.register_command("enable_detection", enable_detection)
    controller.register_command("disable_detection", disable_detection)
    controller.register_command("take_screenshot", take_screenshot)
    controller.register_command("save_clip", save_clip)
    controller.register_command("save_clip_10s", save_clip)
    controller.register_command("pause", pause)
    controller.register_command("resume", resume)
    controller.register_command("quit", quit_app)
    
    print("✅ Callbacks registered")
    
    # Start listening
    print("[3/3] Starting voice recognition...")
    try:
        controller.start()
        print("✅ Listening for commands...")
        print()
        print("🎤 Microphone is active - Start speaking!")
        print()
        
        # Keep running
        while True:
            time.sleep(1)
            # Show current state
            state_icon = "🟢 ON" if detection_state else "🔴 OFF"
            print(f"\rDetection: {state_icon} | Listening... ", end="", flush=True)
    
    except KeyboardInterrupt:
        print("\n\n⏹️ Stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        logger.error(f"Voice control error: {e}", exc_info=True)
    finally:
        controller.stop()
        print("👋 Goodbye!")


if __name__ == "__main__":
    main()
