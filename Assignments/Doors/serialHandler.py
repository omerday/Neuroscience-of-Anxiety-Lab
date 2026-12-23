import time
import serial


"""
The method sends a signal according to the scenario given, to the serial port, then zero-s it back and closes the port.
List of scenarios:
    
    255 - Initialization

    # Scenarios List indexing method:
    # (reward - 1) * 7 + Punishment
    # For example:
    # Reward 1 Punishment 1 - index 1
    # Reward 5 Punishment 2 - index 30
    
    51-99 - Door start
    101-149 - Door lock
    151-199 - Door opening

    # fMRI-specific event codes (all in 1..254, non-overlapping with regular codes):
    10      - Baseline (scan start / fixation cross)
    20 / 21 - ITI (functional / practice)
    50      - Door view (practice); 51-99 for functional (scenario_index)
    40 / 41 - Door movement start (functional / practice)
    100     - Door lock (practice); 101-149 for functional (scenario_index + 50)
    160/161 - Anticipation (functional / practice)
    200/210 - Outcome locked (functional / practice)
    194-206 - Outcome opened (200 + coins_change: 201-206 reward, 194-199 punishment)
"""

FMRI_EVENT_CODES = {
    ('baseline', 'baseline'): 10,
    ('iti', 'functional'): 20,
    ('iti', 'practice'): 21,
    ('door_view', 'practice'): 50,
    ('door_move', 'functional'): 40,
    ('door_move', 'practice'): 41,
    ('door_lock', 'practice'): 100,
    ('anticipation', 'functional'): 160,
    ('anticipation', 'practice'): 161,
    ('outcome', 'practice'): 210,
}


def get_fmri_event_code(stage: str, trial_type: str, scenario_index: int = 0,
                        outcome: str = '', coins_change: int = 0) -> int:
    """Return a unique BioPac integer code for any fMRI Doors event."""
    if stage == 'door_view' and trial_type == 'functional':
        return scenario_index
    if stage == 'door_lock' and trial_type == 'functional':
        return scenario_index + 50
    if stage == 'outcome' and trial_type == 'functional':
        return 200 + (coins_change or 0) if outcome in ('reward', 'punishment') else 200
    return FMRI_EVENT_CODES.get((stage, trial_type), 1)


def report_event(ser: serial.Serial, event_num: int):
    if ser is None:
        return
    if not ser.is_open:
        ser.open()
    print(f"Sending event {event_num} to BioPac - {hex(event_num).encode()}")
    ser.write(hex(event_num).encode())
    time.sleep(0.05)
    print(f"Sending event RR to BioPac - {'RR'.encode()}")
    ser.write("RR".encode())
    ser.close()