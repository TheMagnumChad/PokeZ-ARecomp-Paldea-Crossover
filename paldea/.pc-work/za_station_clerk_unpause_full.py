"""Full two-actor lobby (approved Driver + receptionist) on the train route with the unpause restore, plus a scripted
walk to the reception desk and A presses after control returns, to check the receptionist's talk interaction.
Private, hidden, muted, internal scripted input; the run keeps the original Save steps afterwards."""

import json
from unittest.mock import patch

import za_station_clerk_unpause as unpause

lobby = unpause.lobby
RUN = 'cl-unp-f1'
TALK = '5400:STICK_UP:80,5560:A:10,5800:A:10'
EXTRA_FRAMES = [5500, 5650, 5900]


def merged(spec, extra):
    rows = [item for item in (spec + ',' + extra).split(',') if item]
    return ','.join(sorted(rows, key=lambda item: int(item.split(':')[0])))


def main():
    values = unpause.flags('warm')
    original_control = lobby.control
    talk_input = merged(lobby.INPUT, TALK)

    def control(label=lobby.RUN):
        plan, seed, library = original_control(label)
        plan.update(input=talk_input, capture_frames=sorted(set(plan['capture_frames']) | set(EXTRA_FRAMES)))
        return plan, seed, library

    error = None
    with (unpause.selection(), patch.multiple(lobby, CLERK=RUN, control=control, INPUT=talk_input),
          patch.object(lobby, 'lobby_flags', lambda: values)):
        try:
            lobby.run(clerk_label=RUN)
        except ValueError as failure:
            error = str(failure)
    print(json.dumps({'full_post_check_error': error, 'input': talk_input, 'marks': unpause.marks(RUN)[:120]}), flush=True)


if __name__ == '__main__':
    main()
