# Actions by the beat for the hero of a shot who stood through it with nothing to do in silence (the coordinator, 26.11,
# by the owner's notes #284, #286: «ничего не происходит, просто стоят»; the engine's rules still and frozen count only
# such a hero since 26.11 08:05). Keyed by the final number of the shot in its part (as the check names it, the
# scenarist's inserts counted) and the role: what is added to its act. ep2lib.done() lays them in after the gestures of
# the lines. A shot put in or taken out before one of these moves its number: the check names the shot again.
POINT = 'point_side_happy'

BEATS = {
    'part12': {
        # JJ has shaken the water off onto his sister: he points at her, soaked, and doubles up again
        35: {'JJ': [{'t': 1.5, 'pose': 'point_laugh', 'dur': 0.3}, {'t': 2.1, 'pose': 'laugh_bend', 'dur': 0.3}]},
        # (JJ at the pier's end looking for Mikey, left, right, was put at 17, the sister's throw, where he is a speck far
        # off: it was meant for 18, his back to us; since #297 that shot has his search in part12.py itself)
    },
    'part2v': {
        # (26.11: the posts of the umpire's chair are gone from the world, #244, but a change of the zone is not in the key of a
        # shot, and the shots that see the chair came from the cache with the posts: the lens a hundredth of a degree wider
        # makes their keys new, and they are drawn with the world as it is; the engineer is told)
        **{n: {'_lens': {'fov': 0.01}} for n in (8, 20, 23, 24, 26, 35)},
        # (the warm-up) P2 holds his hands out for the catch; the lens of the shot as the others that see the chair
        1: {'P2': [{'t': 1.5, 'pose': 'hold_item_forward', 'dur': 0.25}], '_lens': {'fov': 0.01}},
        # the boss before the game: arms crossed, then he bumps his fists
        9: {'BOSS': [{'t': 0.9, 'pose': 'angry_fists', 'dur': 0.3}], '_lens': {'fov': 0.01}},
        # ready for the serve, he follows the ball with his body
        17: {'BOSS': [{'t': 0.5, 'turn': 20, 'dur': 0.3}, {'t': 1.2, 'turn': -20, 'dur': 0.3}]},
        # Mikey sits up dazed after his fall off the chair: he shakes his head
        24: {'MIK': [{'t': 0.3, 'cycle': 'shake', 'cdur': 0.8}], '_lens': {'fov': 0.01}},
    },
    'part3': {
        # JJ points at Mikey face down in the sand and doubles up
        28: {'JJ': [{'t': 0.8, 'pose': 'laugh_bend', 'dur': 0.3}, {'t': 1.4, 'pose': 'point_laugh', 'dur': 0.3}]},
        # Mikey rubs his hands over his plan, then points at the sleeper
        7: {'MIK': [{'t': 0.9, 'pose': POINT, 'dur': 0.3}]},
        # Mikey shows off the body of sand he has made over JJ
        15: {'MIK': [{'t': 0.7, 'pose': POINT, 'dur': 0.3}, {'t': 1.3, 'pose': 'proud_hands_hips', 'dur': 0.3}]},
        # the host announces with a finger up
        30: {'HOST': [{'t': 0.9, 'pose': 'point_up', 'dur': 0.3}]},
    },
    'part4': {
        # JJ at a loss: a shrug
        6: {'JJ': [{'t': 0.6, 'pose': 'shrug', 'dur': 0.3}]},
        # ready at the start (on his feet since 26.11 15:00), Mikey bounces twice on the spot, fists down, and glances at
        # the rivals (a fist pump raised his arm across his face in this lens)
        12: {'MIK': [{'t': 0.15, 'lift': 0.3, 'dur': 0.4}, {'t': 0.65, 'lift': 0.3, 'dur': 0.4}, {'t': 1.1, 'turn': 15, 'dur': 0.3}]},
    },
    'part6': {
        # the two pillagers under the falling tower: they look up and throw up their hands
        26: {'BOSS': [{'t': 0.2, 'pose': 'look_up_at_giant', 'dur': 0.25}, {'t': 0.9, 'pose': 'scared_hands_up', 'dur': 0.2}],
             'P1': [{'t': 0.3, 'pose': 'look_up_at_giant', 'dur': 0.25}, {'t': 1.0, 'pose': 'scared_hands_up', 'dur': 0.2}]},
        # JJ hugs his sister, then laughs
        25: {'JJ': [{'t': 1.1, 'pose': 'laugh_bend', 'dur': 0.3}]},
        # JJ worried at the sight: his hands go up
        30: {'JJ': [{'t': 0.6, 'pose': 'hands_up_small', 'dur': 0.3}]},
        # JJ on the sand points at the castle rising
        5: {'JJ': [{'t': 0.2, 'pose': 'sit_point', 'dur': 0.25}]},
    },
    'part7': {
        # the host points the way out and shouts it
        14: {'HOST': [{'t': 0.6, 'pose': 'angry_shout_point', 'dur': 0.25}]},
        15: {'HOST': [{'t': 0.5, 'pose': 'angry_shout_point', 'dur': 0.25}]},
    },
}


# Throws as the engine's ADR 0018 has them (the coordinator, 26.11: only the throws the check names floating, «ничего не
# касается», and the shots of open notes, #294): a thing of the place flies out of a hand (`from`) into a hand (`into`),
# the ends of its arc are the hands of the frame. Keyed by the final number of the shot, then the kind of the thing: a
# patch for each of its records in the order of the plan (None: as it is). A record given `from` drops the ball worn on
# that body (it is in the hand until the throw). `ground`: where it lands, it lies on the sand.
THROWS = {
    'part2v': {
        # the warm-up: the boss throws to P1, P1 bumps it to P2, who catches it held out before him (a ball held at the side
        # or swung back went into the body: the check's wall)
        1: {'vball': [{'into': 'P1'}, {'from': 'P1', 'into': 'P2'}]},
        11: {'vball': [{'from': 'SIS'}]},                                                # the toss of her serve out of her hand
        12: {'vball': [None, {'from': 'SIS', 't1': 0.86}]},                              # the serve off her hand, away over the net
        18: {'vball': [{'t1': 0.76}]},                                                   # JJ's spike: gone when it reaches the far side
        19: {'vball': [None, None, {'arc': 0.6, 'ground': True}]},                       # off the pillager's head onto the sand
        23: {'vball': [None, {'to': [-249.0, 0.5, 26.5], 'arc': 5, 'dur': 0.9, 'ground': True}]},   # off Mikey's head, down on the sand
        31: {'vball': [{'t1': 0.91}]},                                                   # her spike: gone when it reaches the far side
        32: {'vball': [None, {'ground': True}]},                                         # off the boss onto the sand
        34: {'vball': [{'t0': 0.4}, {'ground': True}]},                                  # out of the sky onto his belly, then the sand
    },
    'part5': {
        7: {'ball': [{'from': 'P1'}]},                                                   # the pillager holds the beach ball
        9: {'ball': [{'t0': 0.24}]},                                                     # and punches it away: there from the punch on
    },
    'part8s': {
        # (the owner, #302: «арбуз висит в воздухе»: the slice stood in the air where his hand had been once he raised his
        # hands, then hung 1.5 s at the end of its flight) in Mikey's hand till the gull snatches it, gone where its flight
        # ends, past the lens
        6: {'slice': [{'from': 'MIK', 't1': 1.4}]},
    },
}
