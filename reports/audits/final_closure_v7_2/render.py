"""Render real PDF pages and flag clipping or missing text for review."""
from pathlib import Path
import json

import pymupdf
from PIL import Image

out = Path(__file__).parent
results = {}
for file in ("deliverables/week8/FINAL_SCIENTIFIC_REPORT.pdf", "deliverables/week8/IEEE_MANUSCRIPT.pdf",
             "../v72slides.pdf"):
    doc = pymupdf.open(file)
    data = []
    width = 300 if len(doc) == 12 else 220
    height = 180 if len(doc) == 12 else 320
    sheet = Image.new("RGB", (4*width, height*((len(doc)+3)//4)), "#cacaca")
    for page in doc:
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        img.thumbnail((width-3, height-3))
        sheet.paste(img, (page.number % 4 * width, page.number // 4 * height))
        words = page.get_text("words", clip=pymupdf.INFINITE_RECT())
        data.append(dict(page=page.number+1, words=len(words), replacement=page.get_text().count("\ufffd"),
                         outside=sum(not (page.rect + (-1,-1,1,1)).contains(pymupdf.Rect(w[:4])) for w in words)))
    results[Path(file).stem] = data
    sheet.save(out / (Path(file).stem+".jpg"), quality=92)
(out / "RENDER.json").write_text(json.dumps(results, indent=2))
print({k:(len(v),sum(i["outside"] for i in v),sum(i["replacement"] for i in v)) for k,v in results.items()})
