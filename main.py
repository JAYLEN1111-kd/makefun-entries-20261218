# plant18 fern spite watering
import os
TEXT = (
    "hey. it's been a week. i'm not mad, "
    "i'm just photosynthesizing out of spite now. "
    "water. now. please. — your fern"
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
