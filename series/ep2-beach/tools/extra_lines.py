"""Lines added to fill the silences the standard measures (speech from 60% of the time, no silence over 2.5 s, from 70
words a minute; standard.ts): per part, (shot number in the part, second in that shot, who, text). ep2lib.done() puts
them into the plan before the shots are paced; their takes are <part>_xNN.wav (make-voices-ep2.py).
"""
EXTRA = {
    'part12': [
        (1, 0.2, 'MIKF', 'Mmm... pizza...'),   # (the editor, eleven_v4 27.11: the snore is the game's sound, voice/body-sounds.json)
        (3, 0.1, 'MIKF', "Huh? What's that?"),
        (10, 0.1, 'JJ', "I'm coming, buddy!"),
        (12, 0.1, 'SIS', 'JJ! Catch this!'),
        (14, 0.1, 'JJ', 'Mikey? Where are you?'),   # the manager, #172: he must not know the duck flies at him (was «Wait... not at me!»)
        (16, 0.1, 'JJ', 'Whoaaa!'),
        (20, 0.1, 'JJ', 'Uh oh... nice sharky...'),
        (21, 0.1, 'JJ', 'Gulp!'),
        (27, 0.1, 'SIS', 'Hold on, boys! Pulling!'),
        (28, 0.1, 'JJ', "I'm... so... wet..."),
        (11, 0.1, 'JJ', 'Almost there, Mikey!'),
        (25, 0.1, 'JJ', 'Where did it go?'),
        (2, 0.1, 'MIKF', 'Zzz... snore...'),
        (22, 0.1, 'JJ', 'AAAH! Go away, sharky!'),
        (15, 0.25, 'JJ', 'OW!'),
        (30, 1.1, 'SIS', 'Sorry, little brother!'),
        (13, 0.3, 'SIS', 'Heave... HO!'),
        (1, 1.9, 'MIKF', 'Extra... cheese...'),
        # the manager, #113: they jump at the scream with no sound: a gasp each
        (5, 0.1, 'JJ', 'Whoa! A shark?!'),
        (6, 0.05, 'SIS', 'Eeek!'),
    ],
    'part2v': [
        (3, 0.1, 'JJ', 'Hey, a volleyball court!'),
        (9, 0.1, 'MIK', 'Ready... serve!'),
        (10, 0.1, 'SIS', 'Take this!'),
        (12, 0.1, 'P1', 'Got it! Hrrah!'),
        (17, 0.1, 'BOSS', 'Eat sand, kids!'),
        (18, 0.3, 'MIK', 'Ow! My head!'),
        (20, 0.1, 'JJ', 'Ooh... that hurt.'),
        (26, 0.1, 'SIS', 'Special... SERVE!'),
        (27, 0.1, 'BOSS', 'Whoaaa!'),
        (28, 0.1, 'P1', 'Boss? Are you okay?'),
        (23, 0.1, 'JJ', 'I got it! I got... WHOA!'),
        # the two shots at the start (the owner, 25.11, #67: another angle): the pillagers at their game
        (1, 0.6, 'BOSS', 'Hah! Nobody beats us!'),
        (2, 0.2, 'P1', "Mine! I've got it!"),
        # the manager, #120: a sound of the fall, no words
        (19, 0.02, 'MIK', 'Oooof!'),
    ],
    'part3': [
        (4, 0.2, 'MIK', 'Mmm, watermelon! Want some, JJ?'),
        (5, 0.1, 'JJ', 'No thanks...'),   # (the editor, eleven_v4 27.11: the snore is the game's sound)
        (7, 0.1, 'MIK', 'More sand! More sand!'),
        (7, 1.3, 'MIK', 'Sis, help me bury him!'),
        (9, 0.1, 'MIK', 'Pat, pat... a six-pack!'),
        (1, 1.6, 'SIS', 'Race you, boys!'),
    ],
    'part4': [
        (8, 0.1, 'P1', 'Make way, losers!'),
        (14, 0.1, 'JJ', 'Dig, sis, dig!'),
        (15, 0.1, 'BOSS', 'Faster, you lazy lumps!'),
    ],
    'part4m': [
        (3, 0.1, 'MIK', 'Hmm... think, Mikey, think...'),
        (4, 0.1, 'MIK', 'Whoa... whoa... WHOA!'),
    ],
    'part5': [
        (1, 0.1, 'JJ', "Come on, sis, let's build!"),
        (2, 0.1, 'SIS', 'Walls first, JJ!'),
        (8, 0.1, 'P1', 'Hup!'),
        (9, 0.1, 'JJ', 'Hey, watch out!'),
        (15, 0.1, 'P2', 'Go get him, little buddy!'),
        (16, 0.1, 'JJ', 'Tower number two!'),
        (17, 0.1, 'JJ', "What's that clicking?"),
        (29, 0.1, 'P1', 'Grab the barrel!'),
        (30, 0.1, 'BOSS', 'Charge!'),
        (31, 0.1, 'SIS', 'JJ, look out!'),
        (32, 0.1, 'JJ', 'Nooo!'),
        (33, 0.1, 'JJ', 'Blub... blub...'),
        (37, 0.1, 'MIK', "JJ... don't cry, buddy."),
        (38, 0.1, 'SIS', 'They... broke... our castle.'),
        (39, 0.3, 'DSIS', 'Grrrrr...'),
        (40, 0.1, 'P1', 'Uh... boss? The sky...'),
        (41, 0.1, 'BOSS', "W-what's happening?!"),
        (4, 0.1, 'BOSS', 'Faster, faster! Build!'),
        (6, 0.1, 'P1', 'Hmm... a ball...'),
        (13, 0.1, 'SIS', 'Hey! I saw that!'),
        (21, 0.1, 'MIK', 'Whoa... poor JJ.'),
        (23, 0.1, 'P2', 'Huh? Incoming!'),
        (27, 0.1, 'MIK', 'Ta-da! My flag!'),
    ],
    'part6': [
        (3, 0.1, 'DSIS', 'Watch... THIS!'),
        (5, 0.1, 'DSIS', 'Towers! Walls! A dragon!'),
        (6, 0.1, 'MIK', "Whoa, she's a sand tornado!"),
        (7, 0.2, 'DSIS', 'HYAAAH!'),
        (8, 0.1, 'SIS', 'Phew... done.'),
        (13, 0.1, 'SIS', 'Hey, boys! Like it?'),
        (14, 0.1, 'BOSS', 'Run away! Run away!'),
        (18, 0.1, 'MIK', 'Uh... Mr. Judge? Over here!'),
        (21, 0.1, 'MIK', 'Sniff...'),
        (11, 0.1, 'P1', 'Boss... look up...'),
        (2, 0.1, 'JJ', 'Whoa... sis?!'),
        (1, 0.2, 'DSIS', 'Nobody... breaks... our castle!'),
    ],
    'part7': [
        (14, 0.1, 'HOST', "Now then... who's left?"),
        (15, 0.1, 'MIK', 'Is he coming here?'),   # (the editor, eleven_v4 27.11: «Gulp» was cut from the take, a pause in its place)
        (1, 0.2, 'MIK', 'Just some water... for my castle.'),
        (4, 0.2, 'BOSS', 'Ow... my helmet...'),
        (6, 0.1, 'JJ', "Wait... that's the boss!"),
        (8, 0.1, 'MIK', 'It was HIM this morning!'),
        (11, 0.1, 'HOST', 'Off my beach!'),
    ],
    'part8s': [
        (5, 0.1, 'MIK', 'Aaand...'),   # (the editor, eleven_v4 27.11: the bite is the game's sound)
        (9, 0.1, 'MIKF', 'Come back, birdie! Pleeease!'),
        (9, 1.8, 'SIS', "He'll be fine... probably."),
    ],
    'part8b': [
        (1, 0.1, 'SIS', 'What a crazy day, huh?'),
        (2, 0.1, 'JJ', 'The craziest. Look at that sunset!'),
        (5, 0.1, 'MIKF', 'Golden spade...'),   # (the editor, eleven_v4 27.11: the snore is the game's sound, voice/body-sounds.json)
        (6, 0.1, 'MIKF', 'Mmm... floaty... zzz...'),
        (8, 0.1, 'MIKF', 'Zzz... hehe...'),
        (9, 0.1, 'SIS', 'Oh no. Not again.'),
        (11, 0.1, 'MIKF', 'Nice fishy...'),   # (the editor, eleven_v4 27.11: the snore is the game's sound)
        (12, 0.1, 'JJ', 'A dolphin?! No way!'),
        (14, 0.1, 'JJ', 'Best. Beach day. Ever!'),
    ],
    'part9': [
        (1, 0.2, 'MIK', 'Zzz... snore... zzz...'),
        (3, 0.1, 'P1', 'Tiptoe, tiptoe.'),   # (the editor, eleven_v4 27.11: said, not babbled)
        (9, 0.1, 'MIK', 'Crabby... good boy...'),   # (the editor, eleven_v4 27.11: the snore is the game's sound)
        (2, 0.1, 'MIK', 'Zzz... shiny... spade...'),
        (7, 1.0, 'P2', 'Wait for me!'),
        (9, 2.3, 'MIK', 'Zzz... mine... all mine...'),
    ],
}

# who looks at whom in a shot (the standard's gaze: a listener does not look away from who speaks): per part, shot
# number -> (who is looked at, who looks)
GAZE = {
    'part2v': {27: ('BOSS', ['P1']), 30: ('JJ', ['SIS']), 32: ('MIK', ['JJ'])},
    'part5': {1: ('JJ', ['SIS']), 5: ('SIS', ['JJ']), 14: ('JJ', ['SIS']), 22: ('SIS', ['JJ']), 25: ('SIS', ['JJ']), 32: ('JJ', ['SIS']),
              34: ('BOSS', ['P1']), 41: ('BOSS', ['P1']), 4: ('BOSS', ['P2'])},
    'part4': {14: ('JJ', ['SIS'])},
    'part6': {14: ('BOSS', ['P1', 'P2']), 16: ('JJ', ['SIS']), 11: ('P1', ['BOSS'])},
}
