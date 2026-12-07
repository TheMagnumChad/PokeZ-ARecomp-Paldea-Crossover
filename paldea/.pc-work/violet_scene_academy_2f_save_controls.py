"""Admit two exact position and Save controls for the existing combined Academy layer."""

from violet_scene_academy_2f_collision import NAME, RUN, WORK, control as combined_control, load_control


HOLD, WALK = 'acad-2f-sv-hold-01', 'acad-2f-sv-walk-01'
RUNS = (HOLD, WALK)
RESUME = 'acad-2f-sv-resume-02'
RESUME_HOLD = 'acad-2f-sv-resume-hold-01'
RETURN = 'acad-2f-sv-return-01'
RETURN_BRACKET = 'acad-2f-sv-route-bracket-01'
WALK_REPORT_SHA = '1219f7598fd820bfe2303c694aade43387eb782ed4f0daaf2ac9ebb26981b84a'
STOCK = 'hotel-elevator-2f-save-01'
STOCK_CONTROL_SHA = 'ebee01f44985a8a83e89e87e34eb077f8e7a9f3c1fa17a394b383e97114e07ff'
MOVE = ',6280:STICK_UP:12'
SAVE = ',6520:X:10,6880:R:10,7240:A:10'
FRAMES = [5800, 6100, 6260, 6320, 6500, 6700, 7060, 7770]
STOP = 7850


def admitted_control(label):
    if label not in RUNS:
        raise ValueError('Expected one exact combined Academy Save replay')
    combined = combined_control()
    stock, digest = load_control(WORK / f'unified-za-{STOCK}.json')
    if (digest != STOCK_CONTROL_SHA or stock['qa_save_seed'] != combined['qa_save_seed']
            or stock['input'].removesuffix(SAVE) + ',6000:RSTICK_RIGHT:30' + MOVE != combined['input']
            or 7770 not in stock['capture_frames']):
        raise ValueError('Expected the reviewed combined arrival and stock 2F Save timings')
    motion = combined['input'] if label == WALK else combined['input'].removesuffix(MOVE)
    expected = combined | {'label': label, 'stop_frame': STOP, 'capture_frames': FRAMES, 'input': motion + SAVE}
    trial, _ = load_control(WORK / f'unified-za-{label}.json')
    if trial != expected or trial['violet_courtyard_additive_ingredient'] != NAME:
        raise ValueError('The matched combined Academy Save control differs from its exact input plan')
    return trial


def committed_pair():
    from za_native_hotel_saved_pose_compare import released_report

    report = released_report('paldea-unified-violet-acad-2f-saved-motion-01', WALK_REPORT_SHA)
    if not (tuple(arm['run'] for arm in report['arms']) == RUNS and report['same_native_area_and_ordered_party']
            and report['position_record_delta']['paired_delta_length_36_40'] > 0):
        raise ValueError('Expected the verified private Academy saves')
    return {row['run']: row['committed_main_sha256'] for row in report['arms']}


def admitted_resume(label=RESUME):
    if label not in (RESUME, RESUME_HOLD):
        raise ValueError('Expected the exact Academy walk or hold Continue')
    seed = WALK if label == RESUME else HOLD
    expected = {'label': label, 'stop_frame': 3460, 'capture_frames': [1800, 2180, 2900, 3400],
                'input': '900:A:10', 'qa_save_seed': seed, 'trace_reads': True,
                'fs_read_ordinal': 850, 'violet_courtyard_additive_ingredient': NAME}
    trial, _ = load_control(WORK / f'unified-za-{label}.json')
    if trial != expected:
        raise ValueError('Expected the exact verified Academy private save and one-button Continue')
    return trial, committed_pair()[seed]


def admitted_return(label=RETURN):
    from za_native_hotel_2f_collision_carrier import RETURN_RUN, check_control

    if label not in (RETURN, RETURN_BRACKET):
        raise ValueError('Expected the exact Academy return or its pre-selection bracket')
    base = check_control(RETURN_RUN)
    expected = base | {'label': label, 'qa_save_seed': HOLD, 'fs_read_ordinal': 850,
                       'violet_courtyard_additive_ingredient': NAME}
    if label == RETURN_BRACKET:
        expected.update(stop_frame=5800, capture_frames=[2180, 3180, 3470, 3720, 4180, 4500, 4870, 5480, 5770],
                        input=base['input'].split(',5960:', 1)[0])
    trial, _ = load_control(WORK / f'unified-za-{label}.json')
    if trial != expected:
        raise ValueError('Expected the original return input from the private Academy hold save')
    return trial, committed_pair()[HOLD]


if __name__ == '__main__':
    hold, walk = map(admitted_control, RUNS)
    assert walk == hold | {'label': WALK, 'input': hold['input'].replace(SAVE, MOVE + SAVE)}
    assert all(admitted_control(run)['fs_read_ordinal'] == 1133 for run in RUNS)
    assert (combined_control()['label'], FRAMES[2:4]) == (RUN, [6260, 6320])
    print('Both combined Academy Save controls match except for the one exact forward input')
