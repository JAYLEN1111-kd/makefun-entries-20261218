# bugline18 password screenshot leak
import os
TEXT = (
    "Bug: app crashes when I paste my password into the search bar, "
    "screenshot it, and send it to everyone "
    "asking how it possibly leaked."
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
