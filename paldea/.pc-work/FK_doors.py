"""Run DU with a fresh release pinned to the rebuilt W4Town exterior."""
import DU_interiors as doors

doors.BASE = doors.PRIVATE / 'doors-fk'
doors.LABEL = 'fk-gym'

if __name__ == '__main__':
    raise SystemExit(doors.main())
