"""Quick visual test - Flash detection ON/OFF every 2 seconds."""
import time
import pyautogui

print("=" * 60)
print("  AUTO DEMO - Detection Flash Test")
print("=" * 60)
print()
print("This will:")
print("  1. Toggle detection ON/OFF every 2 seconds")
print("  2. You will see boxes appear/disappear")
print("  3. Press Ctrl+C to stop")
print()
print("Make sure HUD window is focused!")
print()
input("Press ENTER to start...")

try:
    for i in range(10):
        print(f"\n[{i+1}/10] Pressing SPACE (toggle detection)...")
        pyautogui.press('space')
        time.sleep(2)
    
    print("\n✅ Demo complete!")
    print("You should have seen detection toggle 10 times.")
    
except KeyboardInterrupt:
    print("\n⏹️ Stopped by user")

print("\nTry voice now: 'bat phat hien', 'tat phat hien'")
