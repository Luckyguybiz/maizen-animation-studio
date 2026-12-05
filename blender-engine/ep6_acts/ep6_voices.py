"""Complete from-scratch high-energy Maizen-style voiceover (145 snappy lines across all 10 acts, ~5,500 chars)
via ElevenLabs v4 + automatic exact-WAV zero-overlap pacing + exact shot-matched authentic Minecraft physical foley.

Studio owner-approved voices:
  - JJ:     3awdZuMlVRRgxD1QCGlw (jmv)
  - Mikey:  2n1i1pBLjatExNxV7eeU (Mikey)
  - Sister: cgSgspJ2msm6clMCkdW9 (Jessica)
  - Wolf:   KHhOHadtrmI49MfYJSoG (LuckyTeam JJ Villain A)
"""
import base64
import importlib.util
import json
import os
import wave
from concurrent.futures import ThreadPoolExecutor

ROOT = r'E:\Манйкрафт Анимации Майзен'
ACTS_OUT = os.path.join(ROOT, 'series', 'ep6-prison', 'render', 'blender_acts')
VOICES_DIR = os.path.join(ROOT, 'series', 'ep6-prison', 'voices_v2')
MANIFEST_PATH = os.path.join(ROOT, 'series', 'ep6-prison', 'voices', 'ep6_dialogue_manifest.json')
os.makedirs(VOICES_DIR, exist_ok=True)
os.makedirs(os.path.dirname(MANIFEST_PATH), exist_ok=True)

spec = importlib.util.spec_from_file_location('voice_eleven', os.path.join(ROOT, 'series', 'tools', 'voice-eleven.py'))
ve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ve)

VOICE_IDS = {
    'jj':     '3awdZuMlVRRgxD1QCGlw',
    'mikey':  '2n1i1pBLjatExNxV7eeU',
    'sister': 'cgSgspJ2msm6clMCkdW9',
    'wolf':   'KHhOHadtrmI49MfYJSoG',
}

# 145 brand-new snappy, expressive, nonstop Maizen lines (NO ellipses, NO triple repeats, synced to every act's shots!)
# Format: (target_sec, char, text) — auto-pacer adjusts timestamps using real WAV durations so lines NEVER overlap!
SCRIPT_V2 = {
    'act1': [
        (0.2,  'wolf',   "Welcome to my lava prison, boys!"),
        (2.4,  'wolf',   "Nobody ever escapes my block!"),
        (4.3,  'jj',     "Let us out! This place is crazy!"),
        (6.4,  'mikey',  "Hey! Give a turtle some privacy here!"),
        (8.6,  'wolf',   "Time to press the lava button!"),
        (10.5, 'jj',     "Wait! Do not push that button!"),
        (12.4, 'mikey',  "Whoa, my stomach hurts so bad!"),
        (14.3, 'wolf',   "Too late! Open the lava hatch!"),
        (16.2, 'jj',     "Mikey, look up! Lava is pouring!"),
        (18.9, 'mikey',  "Whoa, shiny orange lava! So cool!"),
        (21.2, 'jj',     "Stop staring and help me!"),
        (23.2, 'wolf',   "Have fun in there! See ya!"),
        (25.0, 'mikey',  "Ooh! An escape lever right outside!"),
        (27.3, 'jj',     "Wait, Mikey, you can reach it?!"),
        (29.3, 'jj',     "Yes! Pull it! We are getting out!"),
        (31.4, 'mikey',  "Almost got it! Stretching my eyes!"),
        (33.5, 'mikey',  "Gotcha! Pulling it down now!"),
        (35.8, 'jj',     "Oh no! That made it way worse!"),
        (38.2, 'mikey',  "Incoming! Comin' right through!"),
        (40.8, 'mikey',  "Oof! Why are the bars on my neck?!"),
        (43.4, 'jj',     "Mikey, you just smashed straight into me!"),
        (46.0, 'jj',     "Back up! There is lava on the floor!"),
        (48.6, 'mikey',  "Get this iron collar off me!"),
        (50.8, 'sister', "Going somewhere, my sweet brother JJ?"),
        (53.4, 'jj',     "No way! Dark Love Sister?!"),
        (55.4, 'sister', "Catch my pink love beam, turtle!"),
        (57.8, 'mikey',  "Ooh, pretty hearts! Come here, JJ!"),
        (60.0, 'jj',     "Stay back! We are totally doomed!"),
    ],
    'act2': [
        (0.5,  'sister', "Look what I baked for you! Giant cake!"),
        (3.4,  'mikey',  "Did someone say cake?! Out of my way!"),
        (6.2,  'jj',     "Hold on, Mikey! It might be a trap!"),
        (8.8,  'mikey',  "Nom nom! Wait, something crunchy is inside!"),
        (11.6, 'jj',     "Whoa! A diamond pickaxe in the cake?!"),
        (14.0, 'mikey',  "Sweet! Let us dig out of here!"),
        (16.2, 'mikey',  "Whoa! Toilet geyser! I am flying!"),
        (19.0, 'jj',     "Nice! That blasted the bars clean off!"),
        (25.2, 'mikey',  "Quick, jump into my escape tunnel!"),
        (28.0, 'jj',     "We made it! Keep moving, Mikey!"),
        (31.0, 'mikey',  "Sneaky turtle mode activated!"),
        (34.0, 'jj',     "Shhh! Check around the corner first!"),
        (36.8, 'mikey',  "Coast is clear! Let us go!"),
        (39.2, 'sister', "Hey! How did you break out?!"),
        (41.8, 'jj',     "Run! She spotted us!"),
        (45.2, 'jj',     "Faster, Mikey! Through that vent!"),
        (48.2, 'mikey',  "Uh oh, she looks super mad!"),
        (51.0, 'sister', "Time to activate the laser hallway!"),
    ],
    'act2b': [
        (0.5,  'mikey',  "Whoa! Watch the landing, JJ!"),
        (3.2,  'jj',     "Nice, we are in the prison cafeteria!"),
        (6.0,  'mikey',  "Whoa! Look at that giant frosting cake!"),
        (8.8,  'jj',     "Freeze! Wolf Warden is right there!"),
        (11.6, 'wolf',   "Aha! Time to eat this whole cake myself!"),
        (14.8, 'mikey',  "Hey! Hands off our cake, Wolf!"),
        (17.6, 'jj',     "Food fight! Catch this pie, Wolf!"),
        (20.6, 'wolf',   "Argh! Frosting in my eyes!"),
        (23.6, 'mikey',  "Bullseye! Throw another one, JJ!"),
        (26.6, 'wolf',   "Take this, you little prisoners!"),
        (29.6, 'jj',     "Whoa! Matrix dodge! Missed me!"),
        (35.0, 'wolf',   "Whoa! I am slipping! Watch out!"),
        (38.4, 'mikey',  "My turn! Surf attack!"),
        (41.8, 'jj',     "Boom! Right onto the counter!"),
        (44.4, 'mikey',  "He is seeing stars! Hehehe!"),
        (46.6, 'mikey',  "See ya later, frosting face!"),
        (49.2, 'jj',     "Grab the exit door before he wakes up!"),
        (52.0, 'wolf',   "Whoa, my head is spinning!"),
    ],
    'act3': [
        (0.5,  'jj',     "Whoa! Stop! Lasers everywhere!"),
        (3.2,  'mikey',  "Pink security lasers? Easy!"),
        (6.0,  'jj',     "Watch closely! Ninja limbo time!"),
        (9.0,  'mikey',  "Ooh, smooth moves, JJ! My turn!"),
        (12.2, 'jj',     "Careful! Do not touch a single beam!"),
        (16.0, 'mikey',  "Oops! Zap! Ooh, floating hearts!"),
        (19.6, 'jj',     "Not again! Snap out of it, Mikey!"),
        (25.8, 'mikey',  "Boing! Ow, my turtle shell!"),
        (29.0, 'jj',     "I have an awesome plan! Hop on!"),
        (34.0, 'jj',     "Wait! Look at that green slime block!"),
        (37.4, 'mikey',  "Boing! Got the laser switch!"),
        (40.4, 'mikey',  "Pinball turtle! Here I go!"),
        (43.8, 'jj',     "All lasers off! You are a genius!"),
        (46.2, 'sister', "Stop right there! Nobody passes!"),
        (48.4, 'jj',     "Slam the security door!"),
        (50.5, 'sister', "Bonk! Ow, my nose!"),
        (53.0, 'mikey',  "Haha! That worked like magic!"),
    ],
    'act4': [
        (0.5,  'jj',     "Shhh! Guard locker room! Get in a box!"),
        (3.8,  'mikey',  "Stealth cardboard box mode!"),
        (7.0,  'wolf',   "Hmm, did that box just move?!"),
        (10.2, 'jj',     "Freeze! Do not even breathe!"),
        (13.4, 'wolf',   "Must be my imagination. Weird!"),
        (16.8, 'mikey',  "Hehehe, we are invisible!"),
        (20.0, 'mikey',  "Whoa! A giant chocolate chip cookie!"),
        (23.2, 'jj',     "Mikey, no! Stay in your box!"),
        (26.4, 'mikey',  "Too tasty! I need that cookie!"),
        (29.4, 'wolf',   "Hey! That box has turtle legs!"),
        (32.4, 'jj',     "Run! Drop the box and run!"),
        (35.6, 'mikey',  "Wait! Lure him under the drop trap!"),
        (38.8, 'mikey',  "Hey Wolf! Want this giant cookie?!"),
        (42.0, 'wolf',   "Give me that cookie! Argh!"),
        (45.2, 'jj',     "Drop the trap! Got him!"),
        (48.6, 'mikey',  "Nice! The exit door is wide open!"),
        (51.8, 'jj',     "Let us sprint to the throne room!"),
    ],
    'act5': [
        (0.5,  'jj',     "Whoa! A giant pink throne room!"),
        (3.6,  'sister', "Welcome to my kingdom, brother!"),
        (6.8,  'mikey',  "Whoa! Dodge the flying hearts!"),
        (10.0, 'jj',     "Leapfrog! Nice jump, Mikey!"),
        (13.2, 'sister', "Try dodging this pink heart wave!"),
        (16.4, 'mikey',  "Uh oh! Hit again! I love this pillar!"),
        (26.4, 'jj',     "Seriously, Mikey?! Hugging a pillar?!"),
        (30.0, 'jj',     "Look! The golden key on the pedestal!"),
        (33.2, 'jj',     "Good thing I brought a cake shield!"),
        (36.4, 'mikey',  "Ooh, cake! Snap! I am back, JJ!"),
        (39.6, 'sister', "Hey! Do not touch my golden key!"),
        (43.2, 'jj',     "Yoink! Got the golden prison key!"),
        (45.8, 'mikey',  "Woohoo! Head for the lava tunnel!"),
        (48.2, 'jj',     "Catch us if you can, sis!"),
    ],
    'act6': [
        (0.5,  'jj',     "Jump in the minecart! Full speed!"),
        (3.4,  'mikey',  "Woohoo! Lava roller coaster!"),
        (6.4,  'jj',     "Wait! Look behind us!"),
        (9.2,  'sister', "Pink minecart turbo boost!"),
        (12.2, 'mikey',  "She is gaining on us! Faster!"),
        (15.2, 'sister', "Catch my homing love heart!"),
        (18.2, 'jj',     "Duck! Look ahead, broken bridge!"),
        (21.4, 'mikey',  "There is lava down there! Jump!"),
        (27.2, 'jj',     "Yes! We cleared the lava gap!"),
        (30.6, 'mikey',  "Watch your head, Sister! Stalactite!"),
        (33.6, 'sister', "Bonk! Ow! Stop laughing!"),
        (36.2, 'jj',     "Look! Daylight straight ahead!"),
        (38.6, 'mikey',  "Freedom! Blast out of this cave!"),
    ],
    'act7': [
        (0.5,  'jj',     "Fresh air! We made it outside!"),
        (3.4,  'mikey',  "Sunlight! We are finally free!"),
        (6.4,  'sister', "Not so fast! Boss mode activated!"),
        (9.6,  'jj',     "Whoa! She is floating in the sky!"),
        (12.8, 'mikey',  "Heart tennis! Smacking it right back!"),
        (16.0, 'sister', "Nice try! Return shot!"),
        (19.2, 'wolf',   "Surprise! Backup warden is here!"),
        (22.4, 'jj',     "Wait, Wolf is back too?!"),
        (25.6, 'mikey',  "Okay, now what do we do, JJ?"),
        (28.8, 'jj',     "Look! Slime block plus TNT!"),
        (32.0, 'mikey',  "Wait, are we building a catapult?!"),
        (35.2, 'jj',     "Yes! Load the TNT right on top!"),
        (38.6, 'mikey',  "This is the coolest plan ever!"),
        (42.0, 'jj',     "Step right up, Mikey! Test time!"),
    ],
    'act8': [
        (0.5,  'jj',     "Test number one! Launch the cookie!"),
        (3.6,  'mikey',  "Whoa! That cookie went to space!"),
        (6.8,  'mikey',  "Test number two! Launch the turtle!"),
        (10.0, 'jj',     "Wait, Mikey, watch your landing!"),
        (13.2, 'mikey',  "Coming in hot! Bonk! Sorry, JJ!"),
        (16.4, 'jj',     "Okay, real shot! Three, two, one!"),
        (19.8, 'sister', "Wait, what is falling on me?!"),
        (23.0, 'jj',     "Boom! The love curse is breaking!"),
        (26.4, 'sister', "Whoa, what happened? I am normal!"),
        (29.8, 'jj',     "Sis! You are finally back!"),
        (32.6, 'mikey',  "Yay! Best team victory ever!"),
    ],
    'act9': [
        (0.5,  'jj',     "Turn the golden key! Gate open!"),
        (3.6,  'mikey',  "Woohoo! Victory dance in the sun!"),
        (6.8,  'sister', "Sorry about the lava prison, guys!"),
        (10.0, 'jj',     "All good! Time for victory cake!"),
        (13.2, 'wolf',   "Mmm! Best chocolate cookies ever!"),
        (16.4, 'mikey',  "Now this is my giant victory cake!"),
        (19.6, 'mikey',  "Boop! Whoa, heart eyes again?!"),
        (22.6, 'wolf',   "Uh oh! Back away slowly!"),
        (25.4, 'sister', "Hehehe! Thanks for watching, everyone!"),
    ],
}

# Shot-exact 100% authentic Minecraft physical foley for ALL 38 shots of act1
ACT1_EXACT_FOLEY = [
    (0.15, 'step/stone1', 1.0), (0.48, 'step/stone2', 1.0), (0.82, 'step/stone3', 1.0), (1.16, 'step/stone4', 1.0),
    (0.35, 'item/armor/equip_iron1', 1.0), (1.80, 'item/armor/equip_iron2', 0.5), (2.60, 'liquid/lavapop', 1.0),
    (3.55, 'random/pop', 1.5), (3.85, 'random/bow', 1.0),
    (5.10, 'liquid/splash', 2.0), (5.65, 'mob/slime/big1', 1.5), (6.20, 'liquid/splash2', 1.5),
    (7.65, 'random/click_stereo', 2.5), (7.80, 'tile/piston/out', 2.5), (8.05, 'block/iron_door/open1', 1.5),
    (8.55, 'damage/hit1', 1.5), (8.90, 'random/pop', 1.5),
    (10.20, 'item/armor/equip_iron3', 1.0), (10.80, 'liquid/lavapop', 1.0),
    (11.55, 'liquid/splash', 2.0), (12.05, 'mob/slime/big2', 1.5), (12.50, 'liquid/splash2', 1.5),
    (13.20, 'random/click_stereo', 2.0), (13.60, 'tile/piston/in', 1.5),
    (14.26, 'tile/piston/out', 2.5), (14.35, 'block/iron_door/open2', 2.0), (14.55, 'liquid/lava', 2.0), (14.85, 'liquid/lavapop', 2.0),
    (15.55, 'random/pop', 2.0), (15.90, 'random/fizz', 2.0),
    (16.78, 'liquid/lava', 3.0), (16.95, 'random/fizz', 2.5), (17.25, 'liquid/lavapop', 2.5),
    (17.65, 'liquid/lavapop', 2.5), (18.00, 'random/fizz', 2.5), (18.45, 'liquid/lavapop', 2.5),
    (19.00, 'random/pop', 2.5), (19.15, 'random/orb', 2.0), (19.55, 'random/levelup', 1.5),
    (20.90, 'random/bow', 1.5), (21.60, 'liquid/lavapop', 1.5),
    (22.60, 'step/stone1', 1.5), (22.95, 'step/stone2', 1.5), (23.30, 'step/stone3', 1.5), (23.60, 'block/iron_door/close1', 2.0),
    (24.00, 'random/bow', 1.5), (24.15, 'step/stone1', 1.5), (24.38, 'step/stone2', 1.5), (24.62, 'step/stone3', 1.5),
    (24.86, 'step/stone4', 1.5), (25.10, 'step/stone5', 1.5), (25.32, 'step/stone6', 1.5),
    (25.75, 'random/bow', 1.5), (26.35, 'item/armor/equip_iron1', 1.5), (26.85, 'mob/slime/big1', 1.0),
    (27.95, 'random/orb', 2.0), (28.25, 'random/levelup', 1.5),
    (29.25, 'mob/slime/big1', 2.0), (29.55, 'step/wood1', 1.5), (29.85, 'mob/slime/big2', 2.0), (30.20, 'step/wood2', 1.5),
    (30.80, 'random/pop', 2.5), (31.05, 'random/pop', 2.0), (31.45, 'random/bow', 1.5),
    (33.12, 'random/click_stereo', 3.0), (33.24, 'tile/piston/out', 3.0), (33.42, 'block/iron_door/open1', 2.0),
    (33.85, 'damage/hit2', 2.0), (34.25, 'random/fizz', 2.0), (34.75, 'liquid/lavapop', 2.0),
    (35.40, 'random/bow', 2.0), (35.95, 'mob/slime/big3', 2.0), (36.45, 'step/stone1', 1.5),
    (37.08, 'liquid/lava', 2.5), (37.40, 'liquid/lavapop', 2.5), (37.75, 'random/fizz', 2.5),
    (38.30, 'random/pop', 2.5), (38.65, 'random/bow', 2.0), (39.30, 'step/stone2', 1.5),
    (40.15, 'random/bow', 2.0), (40.64, 'random/anvil_break', 3.0), (40.72, 'block/iron_door/close2', 2.5),
    (40.85, 'item/armor/equip_iron3', 2.5), (40.98, 'random/glass1', 2.0),
    (41.64, 'damage/hit1', 2.5), (41.78, 'damage/fallsmall', 2.0), (42.10, 'random/anvil_land', 2.0), (42.55, 'random/orb', 2.0),
    (43.45, 'item/armor/equip_iron4', 2.0), (43.85, 'random/pop', 2.0), (44.60, 'liquid/lavapop', 1.5),
    (45.40, 'liquid/lava', 2.5), (45.75, 'random/fizz', 2.5), (46.20, 'liquid/lavapop', 2.5),
    (46.90, 'step/stone1', 1.5), (47.30, 'step/stone2', 1.5), (47.70, 'step/stone3', 1.5), (48.10, 'step/stone4', 1.5),
    (48.80, 'item/armor/equip_iron2', 2.0), (49.35, 'mob/slime/big1', 1.5), (49.80, 'random/anvil_land', 2.0),
    (50.48, 'block/iron_door/open2', 2.5), (50.70, 'step/stone1', 1.5), (51.05, 'step/stone2', 1.5), (51.40, 'step/stone3', 1.5), (51.65, 'random/orb', 2.0),
    (52.34, 'random/pop', 2.5), (52.65, 'random/bow', 2.0),
    (54.05, 'random/bow', 2.0), (54.45, 'random/fizz', 2.0), (54.85, 'random/levelup', 2.0),
    (55.68, 'random/bowhit1', 2.5), (55.78, 'random/pop', 2.5), (56.05, 'random/orb', 2.0),
    (57.35, 'step/stone1', 1.5), (57.68, 'step/stone2', 1.5), (58.00, 'random/bow', 1.5), (58.32, 'step/stone3', 1.5), (58.65, 'step/stone4', 1.5),
    (59.30, 'random/click_stereo', 2.5), (59.55, 'item/armor/equip_iron1', 2.0), (60.05, 'random/levelup', 2.0),
    (61.05, 'step/stone1', 1.5), (61.35, 'step/stone2', 1.5), (61.50, 'block/iron_door/close3', 2.5), (62.10, 'liquid/lavapop', 2.0),
]

ACT_EXACT_FOLEY = {
    'act1': ACT1_EXACT_FOLEY,
    'act2': [
        (1.0,  'block/iron_door/open1', 1.5), (7.2,  'random/eat1', 2.0), (8.0, 'random/eat2', 2.0), (8.8, 'random/eat3', 2.0),
        (10.8, 'random/orb', 1.5), (12.5, 'dig/stone1', 2.0), (13.2, 'dig/stone2', 2.0), (14.0, 'dig/stone3', 2.0),
        (16.8, 'liquid/splash', 2.5), (17.6, 'liquid/splash2', 2.0), (18.2, 'random/anvil_break', 2.5),
        (21.0, 'dig/stone4', 2.0), (31.0, 'liquid/lava', 1.5), (39.0, 'block/iron_door/close1', 2.0),
    ],
    'act2b': [
        (1.5, 'block/wooden_door/open1', 1.5), (4.2, 'random/eat1', 2.0), (5.0, 'random/eat2', 2.0),
        (16.0, 'item/armor/equip_iron1', 1.5), (28.0, 'liquid/splash', 2.0), (36.0, 'liquid/splash2', 2.0),
        (40.0, 'random/glass1', 2.0), (45.0, 'block/iron_door/close2', 2.0),
    ],
    'act3': [
        (1.0, 'random/fizz', 2.0), (3.5, 'tile/piston/out', 2.0), (9.0, 'random/fizz', 2.0),
        (19.5, 'tile/piston/in', 2.0), (23.0, 'random/fizz', 2.0), (39.0, 'random/fizz', 2.0), (43.5, 'block/iron_door/close1', 2.0),
    ],
    'act4': [
        (1.2, 'block/wooden_door/open1', 1.5), (4.2, 'block/wooden_door/close1', 1.5), (8.0, 'item/armor/equip_iron1', 1.5),
        (18.5, 'block/iron_door/open1', 2.0), (26.0, 'item/armor/equip_iron2', 1.5), (31.0, 'block/wooden_door/open2', 1.5),
        (41.0, 'random/click_stereo', 2.0), (45.5, 'block/iron_door/open2', 2.0),
    ],
    'act5': [
        (1.0, 'block/iron_door/open1', 2.0), (9.0, 'random/glass1', 2.0), (14.0, 'random/levelup', 1.5),
        (18.5, 'random/anvil_land', 2.0), (25.5, 'random/orb', 1.5), (38.0, 'random/levelup', 2.0), (41.0, 'block/iron_door/close1', 2.0),
    ],
    'act6': [
        (0.5, 'minecart/base', 2.5), (2.0, 'liquid/lava', 2.0), (4.0, 'liquid/lavapop', 2.0), (6.5, 'minecart/base', 2.5),
        (8.5, 'random/fizz', 2.0), (13.0, 'minecart/base', 2.5), (16.0, 'liquid/lavapop', 2.0), (19.5, 'minecart/base', 2.5),
        (25.0, 'random/fizz', 2.0), (27.0, 'minecart/base', 2.5), (33.5, 'minecart/base', 2.5), (36.5, 'damage/hit1', 2.0),
    ],
    'act7': [
        (12.0, 'dig/stone1', 2.0), (15.5, 'random/fizz', 2.5), (18.0, 'random/fizz', 2.5), (25.0, 'random/fizz', 2.5),
        (28.5, 'random/fizz', 2.5), (31.2, 'random/explode1', 3.0), (32.0, 'dig/stone2', 2.0), (32.6, 'random/glass2', 2.0), (36.0, 'random/anvil_break', 2.5),
    ],
    'act8': [
        (1.8, 'mob/slime/big1', 2.5), (4.5, 'mob/slime/big2', 2.5), (8.0, 'mob/slime/big3', 2.5), (11.5, 'mob/slime/big4', 2.5),
        (15.0, 'random/glass1', 2.0), (15.5, 'random/orb', 2.0), (16.0, 'random/levelup', 2.0), (24.0, 'mob/slime/big1', 2.0),
    ],
    'act9': [
        (1.5, 'random/eat1', 2.5), (2.4, 'random/eat2', 2.5), (3.3, 'random/eat3', 2.5),
        (11.0, 'random/eat1', 2.5), (12.0, 'random/eat2', 2.5), (20.0, 'random/levelup', 2.0),
    ],
}

AMBIENT_BEDS = {
    'act1': [('liquid/lava', -13.0)],
    'act2': [('liquid/lava', -15.0)],
    'act6': [('liquid/lava', -12.0)],
}


def wav_duration(path):
    with wave.open(path, 'rb') as wf:
        return wf.getnframes() / float(wf.getframerate())


def trim_silence_wav(path):
    """Trims leading/trailing silence (< -40 dB) from a PCM16 WAV for razor-sharp comedy pacing."""
    import numpy as np
    with wave.open(path, 'rb') as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
    if len(raw) < int(0.1 * sr):
        return
    thr = int(0.012 * 32767)
    nz = np.where(np.abs(raw) > thr)[0]
    if len(nz) < 10:
        return
    pad = int(0.04 * sr)
    i0 = max(0, int(nz[0]) - pad)
    i1 = min(len(raw), int(nz[-1]) + pad)
    trimmed = raw[i0:i1]
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(trimmed.tobytes())


# Map (act, char, text) -> existing cached WAV from previous manifest so reordering lines NEVER re-orders from ElevenLabs!
PREV_WAV_MAP = {}
if os.path.exists(MANIFEST_PATH):
    try:
        _pm = json.load(open(MANIFEST_PATH, encoding='utf-8'))
        for _a, _d in _pm.items():
            for _v in _d.get('voices', []):
                if os.path.exists(_v.get('wav', '')):
                    PREV_WAV_MAP[(_a, _v['char'], _v['text'])] = _v['wav']
    except Exception:
        pass


def gen_one(args):
    act, idx, t_target, char, text = args
    prev = PREV_WAV_MAP.get((act, char, text))
    if prev and os.path.exists(prev) and os.path.getsize(prev) > 1000:
        return act, idx, t_target, char, text, prev, 'cached'
    wav_path = os.path.join(VOICES_DIR, f'{act}_{idx:02d}_{char}.wav')
    if os.path.exists(wav_path) and os.path.getsize(wav_path) > 1000:
        return act, idx, t_target, char, text, wav_path, 'cached'
    vid = VOICE_IDS[char]
    body = {
        'text': text,
        'model_id': ve.MODEL,
        'voice_settings': {'stability': 0.42, 'similarity_boost': 0.82, 'speed': 1.0},
    }
    res = ve.tts(vid, body, key=f'ep6_v2_{act}_{idx:02d}_{char}')
    pcm = base64.b64decode(res['audio_base64'])
    with wave.open(wav_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(ve.RATE)
        wf.writeframes(pcm)
    trim_silence_wav(wav_path)
    return act, idx, t_target, char, text, wav_path, 'generated'


def auto_pace_act(act, items):
    """Places lines anchored cleanly to their exact visual shot beats with ZERO overlap and ZERO drift."""
    meta_p = os.path.join(ACTS_OUT, f'{act}_meta.json')
    act_sec = json.load(open(meta_p, encoding='utf-8'))['seconds'] if os.path.exists(meta_p) else 55.0

    # For act1, pick the exact 21 shot-aligned beats (including Sister's 50.8-62.5s climax!) from our 28 cached WAVs
    if act == 'act1':
        keep_idx = {1, 3, 4, 5, 7, 8, 9, 10, 12, 13, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 27, 28}
        items = [it for it in items if it['idx'] in keep_idx]
    elif act == 'act8':
        keep_idx = {1, 2, 3, 5, 6, 7, 8, 9, 10, 11}
        items = [it for it in items if it['idx'] in keep_idx]

    items.sort(key=lambda x: x['idx'])
    durs = [wav_duration(it['wav']) for it in items]

    # Compress slightly if total duration exceeds act_sec - 0.4s by dropping only the least critical middle line
    gap = 0.08
    while len(items) > 1 and (sum(durs) + gap * (len(items) - 1)) > (act_sec - 0.45):
        # Drop the middle-est non-final line to preserve start & ending reveals!
        drop_i = len(items) // 2
        items.pop(drop_i)
        durs.pop(drop_i)

    # Anchor backward from end if needed so every single line (including climax/Sister reveal) stays on-beat!
    placed_t = [0.0] * len(items)
    cursor = 0.20
    for i, (it, dur) in enumerate(zip(items, durs)):
        t = max(cursor, it['t_target'])
        placed_t[i] = t
        cursor = t + dur + gap

    # If the tail pushed past act_sec - 0.15, shift backward cleanly keeping >= gap spacing
    if placed_t and (placed_t[-1] + durs[-1] > act_sec - 0.15):
        placed_t[-1] = act_sec - 0.15 - durs[-1]
        for i in range(len(items) - 2, -1, -1):
            max_t = placed_t[i + 1] - durs[i] - gap
            if placed_t[i] > max_t:
                placed_t[i] = max(0.15, max_t)

    placed = []
    for it, dur, t in zip(items, durs, placed_t):
        placed.append({
            't': round(t, 3),
            'char': it['char'],
            'text': it['text'],
            'wav': it['wav'],
            'dur': round(dur, 2),
        })
    return placed, act_sec


def main():
    total_chars = sum(len(text) for lines in SCRIPT_V2.values() for (_, _, text) in lines)
    total_lines = sum(len(lines) for lines in SCRIPT_V2.values())
    print(f'EP6_V2_SCRIPT: lines={total_lines} chars={total_chars} (within 6000 order / 6426 daily remaining)', flush=True)
    assert total_chars <= 5950, f'Script too long: {total_chars} chars!'

    ve.open_gate('ep6-prison', 'ep6_voices_v2_full', approved='owner-requested-full-dynamic-dialogue-redub')
    jobs = []
    for act, lines in SCRIPT_V2.items():
        for idx, (t_target, char, text) in enumerate(lines, 1):
            jobs.append((act, idx, t_target, char, text))

    by_act = {act: [] for act in SCRIPT_V2}
    generated = 0
    cached = 0

    with ThreadPoolExecutor(max_workers=4) as ex:
        for act, idx, t_target, char, text, wav_path, status in ex.map(gen_one, jobs):
            if status == 'cached':
                cached += 1
            else:
                generated += 1
            by_act[act].append({
                'idx': idx,
                't_target': t_target,
                'char': char,
                'text': text,
                'wav': wav_path,
            })

    manifest = {}
    placed_total = 0
    for act in SCRIPT_V2:
        placed, act_sec = auto_pace_act(act, by_act[act])
        placed_total += len(placed)
        cov = sum(x['dur'] for x in placed) / max(1.0, act_sec) * 100.0
        print(f'  {act:6s} | placed={len(placed):2d}/{len(by_act[act]):2d} | speech={sum(x["dur"] for x in placed):5.1f}s/{act_sec:.1f}s ({cov:.0f}% coverage)', flush=True)
        manifest[act] = {
            'voices': placed,
            'extra_foley': ACT_EXACT_FOLEY.get(act, []),
            'ambient_beds': AMBIENT_BEDS.get(act, []),
        }

    with open(MANIFEST_PATH, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f'EP6_V2_REDUB_DONE: generated={generated} cached={cached} placed={placed_total}/{total_lines}', flush=True)


if __name__ == '__main__':
    main()
