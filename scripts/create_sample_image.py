from pathlib import Path
from PIL import Image

output = Path("data/sample/placeholder.jpg")
output.parent.mkdir(parents=True, exist_ok=True)
Image.new("RGB", (800, 600), "white").save(output, format="JPEG")
print(output)
