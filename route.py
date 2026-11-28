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


