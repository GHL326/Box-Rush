"""플레이 테스트 밸런스. 시간은 초, 속도는 초당 픽셀."""
WIDTH, HEIGHT = 800, 600
LANES = (250, 400, 550)
PLAYER_Y, PLAYER_SIZE, PLAYER_HITBOX = 155, (66, 130), (50, 112)
DURATION = (40, 50, 60)
SPEED = (280, 360, 450)
INTERVAL = (1.2, 1.0, .85)
DOUBLE = (.15, .30, .45)
MOVE = (0, .15, .20, .25, .30, .35)
COOLDOWNS = (0, .30, .45, .60, .75, .90)
INITIAL_HEALTH, MAX_BOXES = 3, 5
INVULNERABLE, OIL_TIME, LIGHT_TIME = 1., 2., 5.
BOOST_TIME, BOOST_CD, DODGE_CD, DODGE_TIME = 1.5, 8., 10., .11
ACCEL, BRAKE, BOOST = 1.30, .65, 1.65
# Fractions of full disc temperature per second.
BRAKE_HEAT_RATE = .5
BRAKE_COOL_RATE = 1 / 6
BRAKE_UNLOCK_HEAT = .4
ENEMY_INTERVAL = (10., 7., 5.4)
WARNING, RECOVER, BOSS_TIME = 1.45, .85, 20.
ITEM_COUNT, SHOP_FACTOR = 3, .85
SIZE = {'box':(48,48),'barrier':(94,94),'oil':(77,51),'civilian_car':(62,106)}
HIT = {'box':(36,40),'barrier':(82,78),'oil':(64,35),'civilian_car':(47,88)}
DAMAGE = {'box':(1,0),'barrier':(1,1),'civilian_car':(1,1),'chaser':(1,1),'blocker':(1,1),'thief':(1,0),'boss':(1,1)}
ITEMS = ('cargo','repair','shield','lightweight')
PATTERNS = ('single','double','zigzag','cross','mixed','chain','traffic')
ENEMIES = ('chaser','blocker','thief','thrower')
BOSS_PATTERNS = ('charge','double','volley','pursuit')
SCORES = dict(box=100,avoid=10,enemy=50,near=20,clean=200,boss=300,hit=-30,accel=3)
GRADES = ((2600,'S'),(2000,'A'),(1400,'B'),(700,'C'),(0,'D'))
MUSIC_VOLUME, SFX_VOLUME, SHAKE = 40, 60, 4


# 실패 연출 전용 시간. 실제 주행 시간과 분리한다.
DEATH_SECONDS = 1.35

# The road edges mark the outside of the truck, not lane centers.
ROAD_MIN, ROAD_MAX = 213., 587.
STEP = 1/120
STEER_SPEED = (0, 360, 330, 300, 273, 246)
DODGE_SPEED, DODGE_LENGTH = 680, .17
ARRIVAL_TIME = 4.2
LURE_LOCK, LURE_WARNING = .85, 1.15
DEPOT_NAMES = ('Market Street', 'Work Tunnel', 'Dawn Depot')
