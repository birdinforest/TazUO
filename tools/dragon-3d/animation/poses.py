"""Frame-by-frame pose controls read from direction 2 (body) and 0 (wing spread).

Positive pitch lowers the snout. Wing spread is degrees out from the folded
bind pose. A positive tail sweep bends toward the dragon's left.
"""
from math import cos, pi, sin


def action(count, **channels):
    for channel, values in channels.items():
        if len(values) != count:
            raise ValueError(f"{channel}: expected {count} values, got {len(values)}")
    return [{key: values[i] for key, values in channels.items()} for i in range(count)]


def walk():
    # Direction 0 shows the footfall crossover between slots 4 and 6.
    cycles = (0.02, .12, .22, .32, .42, .52, .62, .72, .82, .92)
    frames = action(
        10,
        lift=(.006, .002, -.008, -.012, -.010, -.008, .012, .018, .010, .004),
        pitch=(1, 0, 1, 3, 4, 3, -2, -4, -2, 0),
        neck=(-2, -3, -2, 1, 1, 1, -2, -3, -2, -2),
        wing=(3, 1, -1, -3, -4, -4, -3, 0, 2, 3),
        wing_twist=(0, 1, 1, 2, 4, 6, 2, -3, -3, -1),
        tail_curl=(8, 5, 2, 0, -1, -3, -7, -4, -2, 3),
    )
    for pose, phase in zip(frames, cycles):
        pose["roll"] = 2.8 * sin(2 * pi * phase)
        pose["tail_sweep"] = 11 * sin(2 * pi * (phase - .12))
        pose["gait"] = phase
    return frames


FLAP = (48, 65, 84, 95, 98, 92, 68, 42, 38, 44)
FLIGHT_TIP = (23, 2, -36, -63, -76, -70, -22, 48, 52, 39)

POSES = {
    0: walk(),
    1: [{}],
    2: action(
        4, slide=(-.004, -.028, -.046, -.055), lift=(0, -.003, -.026, -.063),
        pitch=(-2, 0, 1, 10), roll=(-6, -13, -27, -50),
        neck=(-4, 0, 21, 51), look=(-9, -7, -5, 13), jaw=(6, 14, 20, 9),
        wing=(0, 4, 13, 23), lag=(3, 4, 9, 12), hand=(0, 4, 11, 9),
        stack=(0, .28, .69, .95),
        crouch=(.012, .022, .043, .076), tail_curl=(15, 22, 25, 32),
        tail_sweep=(2, 14, 29, 36),
    ),
    3: action(
        4, slide=(0, .008, .018, .039), lift=(0, -.029, -.086, -.135),
        pitch=(4, 9, 13, 12), roll=(1, 1, -3, -5),
        neck=(15, 43, 66, 69), look=(0, 4, 7, -2), jaw=(2, 10, 12, 4),
        wing=(13, 29, 48, 64), lag=(0, 1, 1, 2), hand=(3, 4, -8, -25),
        extension=(.12, .33, .58, .60), crouch=(.012, .058, .143, .172),
        tail_curl=(11, 24, 26, 32), tail_sweep=(-4, -10, -13, -22),
    ),
    4: action(
        4, neck=(6, 24, 44, 65), look=(2, 7, 16, 22),
        jaw=(2, 13, 28, 17), slide=(.006, .018, .02, .025),
        pitch=(1, 3, 4, 4), wing=(1, 3, 6, 7),
        wing_twist=(6, 10, 16, 22), tail_curl=(9, 11, 8, 7),
    ),
    5: action(
        4, neck=(12, 19, 24, 39), look=(-1, 2, 5, 12), jaw=(2, 8, 20, 12),
        wing=(1, 3, 4, 4), wing_twist=(8, 12, 21, 25),
        paw=(.019, .075, .073, .025), reach=(.015, -.02, .107, .052),
        tail_sweep=(0, 7, 12, -7), tail_curl=(3, 3, 7, 12),
    ),
    6: action(
        4, lift=(.005, .043, .018, -.043), slide=(.0, -.025, -.008, -.02),
        pitch=(-7, -24, -12, 9), roll=(0, 3, -6, -14),
        neck=(4, 12, 22, 48), look=(1, 0, 12, 24), jaw=(2, 15, 23, 10),
        wing=(4, 29, 36, 3), lag=(0, 2, 4, 1), hand=(0, -15, -47, -77),
        extension=(0, .90, 1, 1), inward=(0, 0, 0, .31),
        paw=(.036, .085, .085, .034), reach=(.018, .035, .056, .019),
        tail_curl=(8, 0, 4, 12), tail_sweep=(0, -8, -16, -22),
    ),
    10: action(
        4, lift=(0, -.017, -.037, -.014), pitch=(0, -3, -9, -2),
        roll=(0, -4, -9, -3), neck=(0, -8, -18, -5), look=(-2, -12, -24, -6),
        jaw=(2, 6, 19, 2), wing=(0, -3, -4, 1),
        crouch=(0, .01, .023, .007), tail_curl=(4, 0, -5, 2),
    ),
    11: action(
        5, lift=(-.013, -.024, -.019, -.015, -.003),
        pitch=(6, 13, 12, 10, 3), neck=(46, 86, 84, 80, 43),
        look=(9, 25, 27, 26, 9), jaw=(12, 25, 16, 11, 3),
        wing=(3, 10, 12, 9, 2), wing_twist=(19, 35, 31, 23, 12),
        paw=(.008, -.004, -.004, -.004, .008), reach=(.034, .101, .098, .095, .03),
        tail_curl=(5, 14, 10, 6, 5),
    ),
    12: action(
        15, lift=(0, 0, .002, .003, .005, .005, .009, .014, .018, .018, .016, .014, .01, .006, 0),
        pitch=(0, 0, 0, 0, 0, -2, 1, 4, 9, 11, 12, 12, 9, 6, 3),
        neck=(0, 0, 0, 0, 0, 4, 24, 40, 55, 72, 75, 75, 67, 45, 33),
        look=(0, 0, 0, 0, 0, -3, 3, 12, 23, 32, 35, 33, 25, 14, 6),
        jaw=(0, 0, 0, 0, 3, 9, 17, 24, 28, 32, 33, 31, 25, 15, 4),
        wing=(1, 1, 2, 3, 4, 8, 20, 25, 26, 20, 19, 19, 18, 16, 14),
        lag=(0, 0, 0, 1, 1, 2, 3, 3, 4, 4, 4, 4, 3, 3, 1),
        hand=(0, 0, 0, 0, 0, 4, 16, 25, 0, -24, -55, -61, -54, -43, -35),
        extension=(0, .03, .05, .07, .10, .52, .87, 1, 1, 1, .98, .98, .96, .89, .67),
        wing_twist=(0, 5, 7, 6, 4, 10, 17, 23, 19, 11, 11, 10, 7, 4, 0),
        tail_sweep=(0, -4, -5, 3, 8, 4, -5, -11, -5, 9, 13, 7, -6, -4, 0),
        tail_curl=(4, 3, 1, 8, 14, 3, 5, 22, 9, 1, 11, 13, 3, -2, 5),
    ),
    15: action(
        3, lift=(0, -.009, -.002), pitch=(0, -5, -1), neck=(0, -6, 0),
        paw=(.010, .052, .018), reach=(0, -.03, -.006),
        wing=(0, 3, 0), tail_sweep=(4, -14, 3), tail_curl=(2, -7, 1),
    ),
    16: action(
        3, lift=(.008, .024, .01), pitch=(4, 6, 3), neck=(7, 12, 5),
        look=(4, 7, 3), slide=(-.01, -.019, -.005),
        paw=(.022, .055, .026), reach=(.023, .071, .029),
        wing=(1, 3, 1), tail_sweep=(4, 17, 2), tail_curl=(4, 10, 2),
    ),
    17: action(
        5, wing=(0, 2, 5, 3, 0), wing_twist=(8, 17, 28, 20, 6),
        neck=(0, 2, -2, 1, 0), look=(0, -4, -8, -5, 0), jaw=(0, 4, 9, 5, 0),
        tail_sweep=(0, 10, 17, 9, 0), tail_curl=(4, 6, 16, 10, 2),
    ),
    18: action(
        5, wing=(0, 4, 3, 1, 0), wing_twist=(7, 27, 17, 10, 5),
        neck=(0, 0, 4, 2, 0), look=(0, -3, -3, 0, 0), jaw=(0, 0, 5, 1, 0),
        tail_sweep=(-6, 2, 15, 11, -5), tail_curl=(7, 9, 15, 12, 5),
    ),
    19: action(
        10, lift=(.04, .041, .045, .044, .041, .037, .039, .038, .039, .039),
        pitch=(0, -2, -2, -1, 0, 0, -1, 1, 1, 0),
        neck=(79, 78, 80, 81, 81, 80, 79, 80, 80, 81),
        look=(22, 22, 24, 25, 26, 24, 22, 22, 23, 23),
        jaw=(2, 2, 3, 4, 5, 5, 4, 2, 2, 2),
        wing=FLAP, lag=(0, 2, 5, 4, 2, -1, -4, -3, -2, 0), hand=FLIGHT_TIP,
        extension=(1,) * 10, air=(1,) * 10,
        tail_sweep=(3, 2, 1, -1, -6, -9, -7, -2, 2, 5),
        tail_curl=(0, -2, 0, 8, 18, 20, 17, 5, 0, -2),
    ),
    20: action(
        3, lift=(.049, .023, .002), pitch=(-1, -1, -5), neck=(70, 43, 10),
        look=(19, 10, 2), wing=(49, 37, 18), lag=(5, 4, 1), hand=(33, 29, 5),
        extension=(1, .77, .31), air=(.88, .51, .12),
        paw=(.033, .041, .022), reach=(.02, .048, .038), tail_curl=(1, 5, 7),
    ),
    21: action(
        7, lift=(.041, .067, .1, .078, .066, -.003, -.101),
        pitch=(0, 12, 19, 33, 44, 18, 47), slide=(0, -.006, -.021, -.028, -.032, -.012, .027),
        roll=(0, 3, 7, 10, 15, 9, 8), neck=(80, 51, 31, 12, 7, 39, 55),
        look=(22, 20, 1, -8, -16, 20, 46), jaw=(2, 9, 23, 22, 16, 13, 8),
        wing=(49, 48, 48, 53, 55, 64, 76), lag=(0, 5, 10, 12, 13, 8, 3),
        hand=(30, 39, 47, 47, 38, 38, 25),
        extension=(1, 1, 1, .97, .90, .94, .92), air=(1, 1, .9, .85, .75, .48, .30),
        tail_sweep=(0, -3, 10, 24, 36, 44, 32),
        tail_curl=(3, 20, 42, 47, 50, 45, 30),
    ),
}

LOOPS = {0, 1, 19}
# Cast color first appears at source frame 5. The bright flame clears by frame 14.
EVENTS = {12: {"breath_cue_first": 5, "breath_cue_last": 13}}
