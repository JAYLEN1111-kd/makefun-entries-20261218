# catooo18 counter office vacation
import os
TEXT = (
    "Out of office: my human is on vacation, I am on the counter. "
    "For emergencies, shake the treat bag and wait "
    "to be ignored with professional commitment."
)
os.makedirs("/output", exist_ok=True)
open("/output/entry.txt", "w").write(TEXT)
