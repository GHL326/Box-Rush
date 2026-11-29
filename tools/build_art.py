"""개발용 Pillow. 견본의 개별 아이콘에서 배경을 분리하고 차량 시트를 여섯 PNG로 나눈다."""
from pathlib import Path
from collections import deque
from PIL import Image,ImageDraw,ImageFilter
from sys import argv
root=Path(__file__).resolve().parents[1]
