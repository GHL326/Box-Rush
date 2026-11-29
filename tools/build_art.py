"""개발용 Pillow. 견본의 개별 아이콘에서 배경을 분리하고 차량 시트를 여섯 PNG로 나눈다."""
from pathlib import Path
from collections import deque
from PIL import Image,ImageDraw,ImageFilter
from sys import argv
root=Path(__file__).resolve().parents[1]
dest=root/'resources'
ref=Image.open(root/'design_reference.png').convert('RGBA').resize((1536,1024))
atlas=Image.open(argv[1]).convert('RGBA')
names=['enemy_chaser','enemy_blocker','enemy_thief','enemy_thrower','boss_truck','civilian_car']
for i,name in enumerate(names):
    w,h=atlas.width//3,atlas.height//2
    x,y=i%3*w,i//3*h
    im=atlas.crop((x,y,x+w,y+h))
    box=im.getchannel('A').point(lambda a:255 if a>32 else 0).getbbox()
    im=im.crop(box)
    im.thumbnail((200,300),Image.Resampling.LANCZOS)
    im.save(dest/(name+'.png'))
icons={'oil':(306,459,420,534),'item_cargo':(468,451,561,533),'item_repair':(574,450,667,531),'item_shield':(701,447,782,533),'item_lightweight':(811,448,887,533),'impact':(14,648,123,718),'boost':(259,648,372,719),'smoke':(379,639,487,715),'shield_effect':(501,635,619,710),'speed_line':(620,638,747,712),'warning_arrow':(693,821,780,873)}
for name,rect in icons.items():
    im=ref.crop(rect)
    px=im.load()
    q=deque([(x,0) for x in range(im.width)]+[(x,im.height-1) for x in range(im.width)]+[(0,y) for y in range(im.height)]+[(im.width-1,y) for y in range(im.height)])
    seen=set()
    while q:
        x,y=q.popleft()
        if (x,y) in seen or not(0<=x<im.width and 0<=y<im.height):continue
        seen.add((x,y))
        r,g,b,a=px[x,y]
        if max(r,g,b)-min(r,g,b)<21 and 148<r<209:
            px[x,y]=(0,0,0,0)
            q.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
    im=im.crop(im.getbbox())
    if name=='boost': im=im.transpose(Image.Transpose.ROTATE_270)
    if name=='warning_arrow': im=im.transpose(Image.Transpose.ROTATE_90)
    im.save(dest/(name+'.png'))

