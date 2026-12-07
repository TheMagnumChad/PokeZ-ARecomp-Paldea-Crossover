import sys

import W8T_trace_run as trace

trace.run.HOST_JOB = 'mh-18'
trace.run.HOST_DIR = 'za-mh-18'
base_runner = trace.run.runner


def runner(env):
    scope = base_runner(env)
    scope['LAYERS']['gk_species'] = 'GK_run'
    return scope


if __name__ == '__main__':
    trace.run.runner = runner
    sys.exit(trace.main(sys.argv[1:]))
