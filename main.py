# fridge18 midnight leftovers judgement
import os
TEXT = (
    "At midnight I open the fridge not for food, "
    "but to confirm the leftovers are still judging me "
    "from their exact same positions."
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
