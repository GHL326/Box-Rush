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


