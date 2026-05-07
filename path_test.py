import os
home = os.path.expanduser("~")
WATCH_PATH = os.path.join(home, "Downloads", "Telegram Desktop")

print(f"My PC's home directory is: {home}")
print(f"The sorter will look here: {WATCH_PATH}")

if os.path.exists(WATCH_PATH):
    print("✅ Success! The path was found on this PC.")
else:
    print("❌ Path not found. Check if the folder name is exactly 'Telegram Desktop'.")
