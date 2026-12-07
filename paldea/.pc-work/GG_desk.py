"""Run the GG desk plan with the EH Academy ingredient."""
import run_unified_za_qa as qa

if __name__ == '__main__':
    qa.LAYERS['eh_ingredient'] = 'EH_academy_rooms'
    raise SystemExit(qa.main())
