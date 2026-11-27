from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).parent / 'quotation-module'
for folder in ['completed', 'shell-dialogs', 'legacy-final', 'supplement']:
    source = root / folder
    for width in [360, 390, 490, 768, 1024, 1440]:
        paths = sorted(source.glob(f'{width}-*.png'))
        if not paths:
            continue
        sheet = Image.new('RGB', (1200, ((len(paths) + 4) // 5) * 500), '#edf1f5')
        draw = ImageDraw.Draw(sheet)
        for index, path in enumerate(paths):
            x, y = (index % 5) * 240, (index // 5) * 500
            screenshot = Image.open(path).convert('RGB')
            screenshot = screenshot.resize((230, round(screenshot.height * 230 / screenshot.width)))
            draw.text((x + 4, y + 4), path.stem[len(str(width)) + 1:], fill='#172033')
            sheet.paste(screenshot.crop((0, 0, 230, min(460, screenshot.height))), (x + 4, y + 24))
        sheet.save(root / f'{folder}-{width}-overview.jpg')
print('Contact sheets created from captured browser screenshots.')
