"""외부 폰트 없이 다각형으로 그린 Box Rush 전용 워드마크. Pillow는 제작 시에만 필요하다."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageChops
root=Path(__file__).resolve().parents[1]/'resources'
letters={
'B':([(0,0),(44,0),(54,8),(54,23),(47,29),(55,34),(55,51),(45,61),(0,61)], [[(16,12),(36,12),(39,15),(39,22),(36,24),(16,24)],[(16,36),(37,36),(40,39),(40,45),(36,48),(16,48)]]),
'O':([(10,0),(46,0),(56,10),(56,50),(45,61),(10,61),(0,51),(0,10)], [[(18,13),(37,13),(40,16),(40,44),(37,48),(19,48),(16,45),(16,16)]]),
'X':([(0,0),(19,0),(29,19),(39,0),(57,0),(39,30),(59,61),(39,61),(28,41),(17,61),(0,61),(18,30)],[]),
'R':([(0,0),(45,0),(55,10),(55,28),(44,39),(58,61),(39,61),(27,40),(16,40),(16,61),(0,61)], [[(16,12),(36,12),(40,16),(40,24),(36,28),(16,28)]]),
'U':([(0,0),(16,0),(16,43),(21,48),(35,48),(40,43),(40,0),(56,0),(56,49),(44,61),(12,61),(0,49)],[]),
'S':([(11,0),(55,0),(55,13),(20,13),(16,17),(16,22),(20,25),(45,25),(55,34),(55,50),(44,61),(0,61),(0,48),(35,48),(40,44),(40,39),(36,36),(10,36),(0,27),(0,11)],[]),
'H':([(0,0),(16,0),(16,23),(39,23),(39,0),(55,0),(55,61),(39,61),(39,37),(16,37),(16,61),(0,61)],[])}
def word(text,top,bottom):
    k=3
    mask=Image.new('L',((60*len(text)+28)*k,85*k))
    d=ImageDraw.Draw(mask)
    for i,c in enumerate(text):
        outline,holes=letters[c]
        for poly,col in [(outline,255)]+[(h,0) for h in holes]:
            d.polygon([((8+60*i+x+(61-y)*.23)*k,(5+y)*k) for x,y in poly],fill=col)
    art=Image.new('RGBA',mask.size)
    border=mask.filter(ImageFilter.MaxFilter(13))
    art.paste((6,13,24,255),(0,10*k),border)
    art.paste((14,24,37,255),(0,0),border)
    grad=Image.new('RGB',mask.size)
    dr=ImageDraw.Draw(grad)
    for y in range(grad.height):
        t=min(1,max(0,(y/k-5)/61))
        dr.line((0,y,grad.width,y),fill=tuple(round(a*(1-t)+b*t) for a,b in zip(top,bottom)))
    art.paste(grad,(0,0),mask)
    return art.crop(art.getbbox())
