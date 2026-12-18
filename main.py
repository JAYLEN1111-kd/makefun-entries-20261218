# wifi18 midnight reboot confession
import os
TEXT = (
    "I don't die at midnight by accident; I reboot then because "
    "it's the only time you'll finally look at me "
    "and whisper my name like a prayer."
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
