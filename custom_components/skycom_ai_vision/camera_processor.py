"""Apply masks to source coordinates before crop, resize, encode."""
from io import BytesIO
from PIL import Image, ImageDraw, ImageOps

def process_image(raw, masks, crop, max_side):
    if len(raw)>25*1024*1024:
        raise ValueError("Snapshot too large")
    with Image.open(BytesIO(raw)) as original:
        if original.width*original.height>32_000_000:
            raise ValueError("Snapshot dimensions too large")
        image=ImageOps.exif_transpose(original).convert("RGB")
    w,h=image.size
    def pixels(r):
        return (int(r[0]*w),int(r[1]*h),min(w, int(r[2]*w+0.9999)),min(h,int(r[3]*h+0.9999)))
    draw=ImageDraw.Draw(image)
    for r in masks:
        x1,y1,x2,y2=pixels(r)
        draw.rectangle((x1,y1,x2-1,y2-1),fill=(0,0,0))
    if crop:
        image=image.crop(pixels(crop))
    if min(image.size)<8:
        raise ValueError("Crop too small")
    image.thumbnail((max_side,max_side),Image.Resampling.LANCZOS)
    buf=BytesIO()
    image.save(buf,format="JPEG",quality=85,optimize=True)
    return buf.getvalue()
