from pathlib import Path
from PIL import Image

root = Path('source')
root.mkdir(exist_ok=True)

img1 = Image.new('RGB', (1200, 900), (50, 120, 180))
img1.save(root / 'foto_buena.jpg')

img2 = Image.new('RGB', (1200, 900), (50, 120, 180))
img2.save(root / 'foto_duplicada.jpg')

img3 = Image.new('RGB', (800, 600), (20, 20, 20))
img3.save(root / 'foto_oscura.jpg')
