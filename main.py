# agentstuck18 day three loading spinner
import os
TEXT = (
    "Day 3 of the five-minute task: I have named the loading spinner, "
    "we are expecting, and neither of us remembers "
    "what you originally asked for."
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
