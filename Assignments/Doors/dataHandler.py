import os

import pandas
import time
import datetime
# import bioread
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from time import strftime, localtime
import serialHandler

HEADERS = ['Time',
           'ExpermientName',
           'Subject',
           'StartTime',
           'CurrentTime',
           'Section',
           'Session',
           'Variation',
           'BlockType',
           'Round',  # 1 or 2 in Task step, 1 to 3 in VAS step (Beginning-middle-end)
           'Subtrial',  # From 1 to 49 or 36
           'ScenarioIndex',
           'Reward_magnitude',  # The amount offered for win
           'Punishment_magnitude',  # The amount offered for loss
           'DistanceAtStart',  # Initial distance from the screen
           'DistanceFromDoor_SubTrial',  # Distance from the screen upon spacebar / 10 seconds
           'CurrentDistance',
           'Distance_max',  # Maximal Distance from the Door
           'Distance_min',  # Minimal Distance from the Door
           'Distance_lock',
           'RoundStartTime',
           'DoorAction_RT',  # When did the door lock, Ms
           'Door_opened',  # 0 or 1
           'DoorStatus',
           'Door_outcome',
           'DidWin',  # 0 or 1, only if DidDoorOpen is 1!!!
           'Door_anticipation_time',  # How long was the hold before opening the door, Ms
           'ITI_duration',
           'Total_coins',
           'VASQuestionNumber',
           'VAS_score',
           'VAS_type',
           'VAS_RT',
           'Q_type',
           'Q_score',
           'Q_RT']


def setup_data_frame(params: dict):
    params['headers'] = HEADERS

    if params['recordPhysio']:
        params['headers'].append('ECG')
        params['headers'].append('EMG')
        params['headers'].append('EDA')

    miniDf = pandas.DataFrame(columns=params['headers'])
    summary_df = pandas.DataFrame(columns=params['headers'])
    return params, miniDf, summary_df


def create_dict_for_df(params: dict, **kwargs):
    dictLayout = {}
    for header in params['headers']:
        dictLayout[header] = None

    dictLayout['ExperimentName'] = 'Doors'
    dictLayout['Subject'] = params['Subject']
    dictLayout['StartTime'] = params['startTime']
    dictLayout['Session'] = params['Session']
    dictLayout['Variation'] = get_variation(params)
    for key, value in kwargs.items():
        if key in dictLayout.keys():
            dictLayout[key] = value
    return dictLayout


def export_data(params: dict, **kwargs):
    variation = get_variation(params)
    folder = './data'
    if params['Subject'] != "":
        folder = f'./data/{params["Subject"]}'
        if not os.path.exists(folder):
            os.mkdir(folder)

    for key, value in kwargs.items():
        if isinstance(value, pd.DataFrame):
            try:
                df = value.drop_duplicates(keep='first')
                df.to_csv(
                    f'{folder}/Doors_sub-{params["Subject"]}_Session-{params["Session"]}_Variation-{variation}-{"ACT-NEUT" if params["ACTBlock"] == 1 else "NEUT-ACT"}_{key}_{strftime("%Y-%m-%d %H-%M", localtime(params["startTime"]))}.csv')
            except:
                print("Something went wrong, keeping backup")
            else:
                backup_path = f'{folder}/Doors_sub-{params["Subject"]}_Session-{params["Session"]}_Variation-{variation}-{"ACT-NEUT" if params["ACTBlock"] == 1 else "NEUT-ACT"}_{key}_{strftime("%Y-%m-%d %H-%M", localtime(params["startTime"]))}.backup.csv'
                if os.path.exists(backup_path):
                    os.remove(backup_path)


def save_backup(params: dict, **kwargs):
    variation = get_variation(params)
    folder = './data'
    if params['Subject'] != "":
        folder = f'./data/{params["Subject"]}'
        if not os.path.exists(folder):
            os.mkdir(folder)

    for key, value in kwargs.items():
        if isinstance(value, pd.DataFrame):
            df = value.drop_duplicates(keep='first')
            df.to_csv(
                f'{folder}/Doors_sub-{params["Subject"]}_Session-{params["Session"]}_Variation-{variation}-{"ACT-NEUT" if params["ACTBlock"] == 1 else "NEUT-ACT"}_{key}_{strftime("%Y-%m-%d %H-%M", localtime(params["startTime"]))}.backup.csv')

def get_variation(params: dict):
    if params["screamVersion"]:
        return "SCR"
    elif params["cameraVersion"]:
        return "CAM"
    elif params["highValue"]:
        return "HV"
    else:
        return "None"


HEADERS_FMRI_EVENTS = [
    'timestamp',
    'time_from_task_start',
    'onset',
    'duration',
    'actual_duration',
    'scan',
    'trial',
    'trial_type',
    'stage',
    'biopac_code',
    'reward',
    'punishment',
    'distance',
    'locked_manually',
    'rt_ms',
    'outcome',
    'coins_change',
    'total_coins',
]


def setup_fmri_events_df():
    return pd.DataFrame(columns=HEADERS_FMRI_EVENTS)


def log_fmri_event(params: dict, events_df: pd.DataFrame, ser,
                   scan: int, trial: int, trial_type: str, stage: str,
                   duration: float = 0.0, reward: int = 0, punishment: int = 0,
                   scenario_index: int = 0, distance=None, locked_manually=None,
                   rt_ms=None, outcome: str = '', coins_change=None, total_coins=None):
    """
    Single source-of-truth logger for fMRI events:
    1. Computes the BioPac event code and sends it to BioPac (if recordPhysio is enabled).
    2. Appends a complete record (wall time, scan onset, stage, R/P, distance, outcome, etc.)
       to `events_df` for fMRI regressor construction and behavioral/physio alignment.
    """
    now = time.time()
    biopac_code = serialHandler.get_fmri_event_code(
        stage=stage, trial_type=trial_type, scenario_index=scenario_index,
        outcome=outcome, coins_change=coins_change if coins_change is not None else 0)

    if params.get('recordPhysio') and ser is not None:
        serialHandler.report_event(ser, biopac_code)

    if events_df is None:
        return events_df

    onset = round(now - params['fmriStartTime'], 3)

    if events_df is not None and len(events_df) > 0:
        # Backfill actual_duration on the most recent timed (duration > 0) stage
        for prev_idx in range(len(events_df) - 1, -1, -1):
            if events_df.at[prev_idx, 'duration'] > 0 and pd.isna(events_df.at[prev_idx, 'actual_duration']):
                events_df.at[prev_idx, 'actual_duration'] = round(onset - events_df.at[prev_idx, 'onset'], 3)
                break

    row = {
        'timestamp': round(now, 3),
        'time_from_task_start': round(now - params['startTime'], 3),
        'onset': onset,
        'duration': round(duration, 3),
        'actual_duration': None,
        'scan': scan,
        'trial': trial,
        'trial_type': trial_type,
        'stage': stage,
        'biopac_code': biopac_code,
        'reward': reward,
        'punishment': punishment,
        'distance': distance,
        'locked_manually': locked_manually,
        'rt_ms': rt_ms,
        'outcome': outcome,
        'coins_change': coins_change,
        'total_coins': total_coins,
    }
    return pd.concat([events_df, pd.DataFrame.from_records([row])], ignore_index=True)


def finalize_last_fmri_event_duration(params: dict, events_df: pd.DataFrame):
    """Fill in actual_duration for the final timed event at the end of a scan."""
    if events_df is None or len(events_df) == 0:
        return events_df
    end_onset = round(time.time() - params['fmriStartTime'], 3)
    for prev_idx in range(len(events_df) - 1, -1, -1):
        if events_df.at[prev_idx, 'duration'] > 0 and pd.isna(events_df.at[prev_idx, 'actual_duration']):
            events_df.at[prev_idx, 'actual_duration'] = round(end_onset - events_df.at[prev_idx, 'onset'], 3)
            break
    return events_df


def _fmri_events_path(params: dict, scan_num, backup: bool = False) -> str:
    folder = './data'
    if params['Subject'] != "":
        folder = f'./data/{params["Subject"]}'
        if not os.path.exists(folder):
            os.mkdir(folder)
    timestamp = strftime("%Y-%m-%d_%H-%M", localtime(params["startTime"]))
    suffix = ".backup.tsv" if backup else ".tsv"
    return f'{folder}/Doors_sub-{params["Subject"]}_Session-{params["Session"]}_scan-{scan_num}_events_{timestamp}{suffix}'


def save_fmri_events_df(params: dict, events_df: pd.DataFrame, scan_num, backup: bool = False):
    """Save the fMRI events DataFrame as a TSV (backup after every trial, final at scan end)."""
    if events_df is None:
        return
    path = _fmri_events_path(params, scan_num, backup=backup)
    events_df.to_csv(path, sep="\t", index=False)
    if not backup:
        backup_path = _fmri_events_path(params, scan_num, backup=True)
        if os.path.exists(backup_path):
            os.remove(backup_path)