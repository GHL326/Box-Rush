"""Versioned route codes for a seed, job and starting load."""
from secrets import randbits

JOBS = (
    ('Free Run', 'Choose 1 to 5 boxes.', None),
    ('Last Box', 'Keep your first box safe.', 1),
    ('Big Load', 'Start with 5. Deliver 3 or more.', 5),
)
PARTS = (('Grip Tires', 'Less time sliding on oil.'),
         ('Cargo Net', 'Saves your cargo once.'))
ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
VERSION = 'B2'


def new_seed():
    return randbits(25)


def encode(seed, job, boxes):
    value = (seed & ((1 << 25) - 1)) * 32 + job * 8 + boxes
    digits = ''.join(ALPHABET[(value >> shift) & 31] for shift in range(25, -1, -5))
    check = ALPHABET[sum((i + 1) * ALPHABET.index(c) for i, c in enumerate(digits)) % 32]
    return VERSION + '-' + digits + check


def decode(raw):
    code = raw.strip().upper().replace('-', '').replace(' ', '')
    if len(code) != 9 or code[:2] != VERSION or any(c not in ALPHABET for c in code[2:]):
        raise ValueError('Enter a valid B2 route code.')
    value = 0
    for char in code[2:-1]:
        value = value * 32 + ALPHABET.index(char)
    seed, load = divmod(value, 32)
    job, boxes = divmod(load, 8)
    if job >= len(JOBS) or boxes not in range(1, 6) or JOBS[job][2] not in (None, boxes):
        raise ValueError('Enter a valid B2 route code.')
    if encode(seed, job, boxes).replace('-', '') != code:
        raise ValueError('Check the route code and try again.')
    return seed, job, boxes

