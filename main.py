# advice18 wing presentation blank screen
import os
TEXT = (
    "I followed 'just wing the presentation' and paid for it with "
    "three minutes of confident nodding "
    "at my own blank screen."
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
