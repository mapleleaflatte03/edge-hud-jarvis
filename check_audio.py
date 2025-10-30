"""Check available audio devices."""
import sounddevice as sd

print("=" * 70)
print("  AUDIO DEVICES")
print("=" * 70)
print()

devices = sd.query_devices()

print("All Devices:")
print()
for i, dev in enumerate(devices):
    device_type = []
    if dev['max_input_channels'] > 0:
        device_type.append("INPUT")
    if dev['max_output_channels'] > 0:
        device_type.append("OUTPUT")
    
    type_str = "/".join(device_type) if device_type else "UNKNOWN"
    
    print(f"[{i}] {dev['name']}")
    print(f"    Type: {type_str}")
    print(f"    Channels: IN={dev['max_input_channels']}, OUT={dev['max_output_channels']}")
    print(f"    Sample Rate: {dev['default_samplerate']} Hz")
    print()

# Get default
default_in = sd.default.device[0]
default_out = sd.default.device[1]

print("=" * 70)
print("Default Devices:")
print(f"  INPUT  (microphone): [{default_in}] {devices[default_in]['name']}")
print(f"  OUTPUT (speaker):    [{default_out}] {devices[default_out]['name']}")
print("=" * 70)
print()

print("Recommendation:")
print("  - Use INPUT device for voice control")
print("  - If using headset, select headset microphone")
print("  - Avoid using stereo mix / loopback devices")
print()
