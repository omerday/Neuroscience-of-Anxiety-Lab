import random
import time
import pygame
from psychopy import core, event, visual
from psychopy.iohub import launchHubServer
from psychopy.iohub.client.keyboard import Keyboard
from psychopy.visual import ratingscale
import dataHandler
import pandas
import datetime


def wait_for_space(window, io, params=None, mini_df=None, summary_df=None):
    """
    Helper method to wait for a Spacebar keypress and keep the window open until then
    :param dict_for_df:
    :param Df:
    :param window:
    :return:
    """
    keyboard = io.devices.keyboard
    accept_keys = (" ", "c") if (params and params.get('fmriVersion')) else (" ",)
    while True:
        for event in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if event.key in accept_keys:
                return
            if event.key == "escape":
                graceful_quitting(window, params, mini_df, summary_df)
                window.close()
                core.quit()


def wait_for_joystick_press(window, params=None, mini_df=None, summary_df=None):
    pygame.init()
    joy = pygame.joystick.Joystick(0)
    joy.init()

    while True:
        core.wait(1 / 1000)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                graceful_quitting(window, params, mini_df, summary_df)
                window.close()
                core.quit()
                break
            if event.type == pygame.JOYBUTTONDOWN:
                if event.button == 7:
                    graceful_quitting(window, params, mini_df, summary_df)
                    window.close()
                    core.quit()
                else:
                    while True:
                        for currEvent in pygame.event.get():
                            if currEvent.type == pygame.JOYBUTTONUP:
                                return


def wait_for_space_with_replay(window, io, params=None, mini_df=None, summary_df=None):
    """
    Helper method to wait for a Spacebar keypress and keep the window open, or get 'r' keypress for replay of the
     InstructionsEnglish. Returns True if needed to replay.
    :param dict_for_df:
    :param Df:
    :param window:
    :return: True/False if r was pressed
    """
    keyboard = io.devices.keyboard
    accept_keys = (" ", "c") if (params and params.get('fmriVersion')) else (" ",)
    while True:
        keys = keyboard.getPresses()
        for event in keys:
            if event.key == 'r' or event.key == 'R':
                return True
            elif event.key in accept_keys:
                return False
            elif event.key == "escape":
                graceful_quitting(window, params, mini_df, summary_df)
                window.close()
                core.quit()


def wait_for_joystick_press_with_replay(window, params=None, mini_df=None, summary_df=None):
    """
    Helper method to wait for a joystick keypress and keep the window open, or get 'r' keypress for replay of the
     InstructionsEnglish. Returns True if needed to replay.
    :param dict_for_df:
    :param Df:
    :param window:
    :return: True/False if r was pressed
    """
    pygame.init()
    joy = pygame.joystick.Joystick(0)
    joy.init()
    while True:
        core.wait(1 / 1000)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                graceful_quitting(window, params, mini_df, summary_df)
                window.close()
                core.quit()
            if event.type == pygame.JOYBUTTONDOWN:
                if event.button == 7:
                    graceful_quitting(window, params, mini_df, summary_df)
                    window.close()
                    core.quit()
                elif event.button == 1:
                    while True:
                        for currEvent in pygame.event.get():
                            if currEvent.type == pygame.JOYBUTTONUP:
                                return True
                else:
                    while True:
                        for currEvent in pygame.event.get():
                            if currEvent.type == pygame.JOYBUTTONUP:
                                return False


def wait_for_space_no_df(window, io, params=None, mini_df=None, summary_df=None):
    """
    Helper method to wait for a Spacebar keypress and keep the window open, without writing to Df.
    :param window:
    :return:
    """
    keyboard = io.devices.keyboard
    keyboard.getKeys()
    core.wait(0.1)
    accept_keys = (" ", "c") if (params and params.get('fmriVersion')) else (" ",)
    while True:
        for event in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if event.key in accept_keys:
                return
            if event.key == "escape":
                graceful_quitting(window, params, mini_df, summary_df)


def wait_for_joystick_no_df(window, params=None, mini_df=None, summary_df=None):
    pygame.init()
    joy = pygame.joystick.Joystick(0)
    joy.init()
    core.wait(0.1)
    while True:
        core.wait(1 / 1000)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                graceful_quitting(window, params, mini_df, summary_df)
                window.close()
                core.quit()
                break
            if event.type == pygame.JOYBUTTONDOWN:
                if event.button == 7:
                    graceful_quitting(window, params, mini_df, summary_df)
                    window.close()
                    core.quit()
                else:
                    while True:
                        for currEvent in pygame.event.get():
                            if currEvent.type == pygame.JOYBUTTONUP:
                                return


def wait_for_click(window):
    mouse = event.Mouse()
    mousePressed = mouse.getPressed()
    while mousePressed[0] != 1:
        mousePressed = mouse.getPressed()
    return


def display_vas(win, params, text, labels, questionNo: int, roundNo: int, io):
    """
    A helper method that displays VAS question (text object) and places a scale using psychopy.visual.ratingscale.
    The scale goes between two labels, and the answer (1-100) is saved to Df, along with the response time
    :param roundNo:
    :param questionNo:
    :param win:
    :param params:
    :param text:
    :param labels:
    :return: The VAS rating, along with the Dataframe and dict
    """

    keyboard = io.devices.keyboard
    keyboard.getKeys()

    is_fmri = params.get("fmriVersion", False)
    left_keys = ['left', 'b'] if is_fmri else 'left'
    right_keys = ['right', 'd'] if is_fmri else 'right'
    accept_keys = [" ", "space", "c"] if is_fmri else [" ", "space"]

    if params["language"] == "Hebrew":
        scale = ratingscale.RatingScale(win,
                                        labels=[labels[0][::-1], labels[1][::-1]],  # Labels at the edges of the scale
                                        scale=None, choices=None, low=0, high=10, precision=1, tickHeight=0, size=2,
                                        textSize=0.6, acceptText='Continue', showValue=False, showAccept=True,
                                        markerColor="Yellow", acceptKeys=accept_keys, markerStart=5,
                                        noMouse=True, leftKeys=left_keys, rightKeys=right_keys,
                                        acceptPreText=("לחצו לנעילה" if is_fmri else "לחצו על הרווח")[::-1],
                                        acceptSize=1.5)
        textItem = visual.TextStim(win, text=text, height=.12, units='norm', pos=[0, 0.3], wrapWidth=2,
                                   languageStyle='RTL', font="Open Sans")

    else:
        scale = ratingscale.RatingScale(win,
                                        labels=[labels[0], labels[1]],  # Labels at the edges of the scale
                                        scale=None, choices=None, low=0, high=10, precision=1, tickHeight=0, size=2,
                                        textSize=0.6, acceptText='Continue', showValue=False, showAccept=True,
                                        markerColor="Yellow", acceptKeys=accept_keys, markerStart=5,
                                        noMouse=True, leftKeys=left_keys, rightKeys=right_keys,
                                        acceptPreText="Press to Lock" if is_fmri else "Press Spacebar",
                                        acceptSize=1.5)
        textItem = visual.TextStim(win, text=text, height=.12, units='norm', pos=[0, 0.3], wrapWidth=2,
                                   languageStyle="LTR", font="Open Sans")

    dict_for_df = dataHandler.create_dict_for_df(params, Section='VAS', VASQuestionNumber=questionNo, Round=roundNo)

    core.wait(0.05)
    keyboard.getKeys()

    while scale.noResponse:

        scale.draw()
        textItem.draw()
        win.mouseVisible = False
        win.flip()
        for event in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            #TODO: Add graceful quitting
            if event.key == "escape":
                win.close()
                core.quit()

            core.wait(0.05)

    return scale.getRating(), dict_for_df


def get_escape():
    keys = event.getKeys()
    if keys == ['q'] or keys == ['Q'] or keys == ['Esc']:
        core.quit()


def get_p_r_couples(size: int):
    """
    the method returns a list with all the combos of p and r according to the size received from the user
    :param size:
    :return:
    """
    comboList = []
    for i in range(size):
        for j in range(size):
            comboList.append((i + 1, j + 1))
    return comboList


def display_image_for_time(window: visual.Window, params: dict, imagePath: str, timeframe: int, Df: pandas.DataFrame,
                           dict_for_df: dict):
    image = visual.ImageStim(win=window, image=imagePath, units='pix', size=(params['screenSize'][0],
                                                                             params['screenSize'][1]),
                             opacity=1)
    image.draw()
    window.mouseVisible = False
    window.update()
    key = event.getKeys()
    endTime = time.time() + timeframe
    while time.time() < endTime and 'space' not in key:
        dict_for_df['CurrentTime'] = round(time.time() - dict_for_df['StartTime'], 2)
        Df = pandas.concat([Df, pandas.DataFrame.from_records([dict])])
        key = event.getKeys()
    return Df


def display_image_until_key(window: visual.Window, params: dict, imagePath: str, key: str, Df: pandas.DataFrame,
                            dict_for_df: dict):
    image = visual.ImageStim(win=window, image=imagePath, units='pix', size=(params['screenSize'][0],
                                                                             params['screenSize'][1]),
                             opacity=1)
    image.draw()
    window.mouseVisible = False
    window.update()
    pressedKey = event.getKeys()
    while key not in pressedKey:
        dict_for_df['CurrentTime'] = round(time.time() - dict_for_df['StartTime'], 2)
        Df = pandas.concat([Df, pandas.DataFrame.from_records([dict])])
        pressedKey = event.getKeys()
    return Df


def graceful_quitting(window: visual.Window, params: dict, miniDf=None, summary_df=None):
    dataHandler.export_data(params, miniDF=miniDf, summary=summary_df)
    window.close()
    core.quit()


def countdown_before_door_open(window: visual.Window, image: visual.ImageStim, params: dict, df: pandas.DataFrame,
                               dict_for_df: dict):
    text_stim = visual.TextStim(window, text='3', pos=(0, 0), bold=True, height=40 * image.size[0], color='black')
    print(image.size)
    for i in [3, 2, 1]:
        text_stim.text = str(i)
        image.draw()
        text_stim.draw()
        window.mouseVisible = False
        window.flip()
        df = wait_for_time(1, df, dict_for_df)
    del text_stim
    image.draw()
    window.mouseVisible = False
    window.flip()
    df = wait_for_time(1, df, dict_for_df)
    return df


def wait_for_time(time_to_wait: float):
    start_time = time.time()
    while time.time() < start_time + time_to_wait:
        core.wait(0.05)
    return

def show_version_specific_message(window: visual.Window, params: dict, block:int, io):
    cond = "act" if params["ACTBlock"] == block else "neut"
    if params["screamVersion"]:
        if cond == "neut" and block == 1:
            path = f"./img/versionSpecificInstructions/scream_neut_1_{params['language'][0]}.jpeg"
        elif cond == "neut" and block == 2:
            path = f"./img/versionSpecificInstructions/scream_neut_2_{params['language'][0]}.jpeg"
        else:
            path = f"./img/versionSpecificInstructions/scream_{cond}_{params['language'][0]}.jpeg"
    elif params["cameraVersion"]:
        path = f"./img/versionSpecificInstructions/camera_{cond}_{params['language'][0]}.jpeg"
    elif params["highValue"]:
        path = f"./img/versionSpecificInstructions/high_value_{cond}_{params['language'][0]}.jpeg"
    else:
        return
    image = visual.ImageStim(window, image=path, size=(2,2), units='norm')
    image.draw()
    window.mouseVisible = False
    window.update()
    if params['keyboardMode'] or params.get('fmriVersion', False):
        wait_for_space_no_df(window, io, params=params)
    else:
        wait_for_joystick_no_df(window)


def wait_for_time_with_escape(window: visual.Window, params: dict, io, duration: float,
                              mini_df=None, summary_df=None):
    """Wait for `duration` seconds while polling for Escape to quit gracefully."""
    keyboard = io.devices.keyboard
    end_time = time.time() + duration
    while time.time() < end_time:
        for ev in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if ev.key == "escape":
                graceful_quitting(window, params, mini_df, summary_df)
        core.wait(0.02)


def wait_for_fmri_key(window: visual.Window, io, target_keys, params=None, mini_df=None, summary_df=None):
    """Clear buffered keys and wait until one of `target_keys` is pressed (or Escape to quit)."""
    keyboard = io.devices.keyboard
    keyboard.getKeys()
    core.wait(0.1)
    while True:
        for ev in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if ev.key in target_keys:
                return ev.key
            if ev.key == "escape":
                graceful_quitting(window, params, mini_df, summary_df)
        core.wait(0.02)


def show_fmri_waiting_for_ra(window: visual.Window, params: dict, io,
                             mini_df=None, summary_df=None):
    """Separate scans with an RA Spacebar press before waiting for the scanner '5' trigger."""
    if params["language"] == "Hebrew":
        text = "ממתין לנסיין"
        lang_style = 'RTL'
    else:
        text = "Waiting for the RA"
        lang_style = 'LTR'

    msg = visual.TextStim(window, text=text, units="norm", color="white", height=0.09,
                          wrapWidth=1.8, languageStyle=lang_style)
    msg.draw()
    window.mouseVisible = False
    window.flip()
    wait_for_fmri_key(window, io, (" ", "space"), params=params, mini_df=mini_df, summary_df=summary_df)


def show_fmri_waiting_for_scanner(window: visual.Window, params: dict, io,
                                  mini_df=None, summary_df=None):
    """Display waiting-for-scanner screen and return the timestamp when '5' is received."""
    if params["language"] == "Hebrew":
        text = "ממתין לסורק"
        lang_style = 'RTL'
    else:
        text = "Waiting for the scanner"
        lang_style = 'LTR'

    msg = visual.TextStim(window, text=text, units="norm", color="white", height=0.09,
                          wrapWidth=1.8, languageStyle=lang_style)
    msg.draw()
    window.mouseVisible = False
    window.flip()
    wait_for_fmri_key(window, io, ("5",), params=params, mini_df=mini_df, summary_df=summary_df)
    return time.time()


def run_fmri_baseline(window: visual.Window, params: dict, io, duration: float,
                      mini_df=None, summary_df=None):
    """Show a centered fixation cross for `duration` seconds."""
    fixation = visual.TextStim(window, text="+", units="norm", color="white", height=0.25)
    fixation.draw()
    window.mouseVisible = False
    window.flip()
    wait_for_time_with_escape(window, params, io, duration, mini_df=mini_df, summary_df=summary_df)


def create_fmri_timing_array(params: dict, max_attempts: int = 100000):
    """
    Randomize per-trial durations for an fMRI scan (practice + functional trials) so that
    baseline + sum(all trials) falls within [fmriRunDurationMin, fmriRunDurationMax].
    Returns (practice_timings, trial_timings).
    """
    n_practice = params['fmriPracticeTrialsPerScan']
    n_trials = params['fmriTrialsPerScan']
    baseline = params['fmriBaselineDuration']
    min_run = params['fmriRunDurationMin']
    max_run = params['fmriRunDurationMax']

    def _trial_bounds(outcome_dur):
        t_min = (params['fmriITIDurationMin'] + params['fmriDoorViewDurationMin']
                 + params['fmriMoveDuration'] + params['fmriAnticipationDurationMin'] + outcome_dur)
        t_max = (params['fmriITIDurationMax'] + params['fmriDoorViewDurationMax']
                 + params['fmriMoveDuration'] + params['fmriAnticipationDurationMax'] + outcome_dur)
        return t_min, t_max

    p_min, p_max = _trial_bounds(params['fmriPracticeOutcomeDuration'])
    t_min, t_max = _trial_bounds(params['fmriOutcomeDuration'])
    possible_min = baseline + n_practice * p_min + n_trials * t_min
    possible_max = baseline + n_practice * p_max + n_trials * t_max

    if possible_min > max_run or possible_max < min_run:
        raise ValueError(
            f"Impossible fMRI timing constraints: possible scan duration is "
            f"[{possible_min:.1f}s, {possible_max:.1f}s], outside target [{min_run}s, {max_run}s]."
        )

    random.seed(time.time())
    for _ in range(max_attempts):
        practice_timings = []
        for _ in range(n_practice):
            practice_timings.append({
                'iti': random.uniform(params['fmriITIDurationMin'], params['fmriITIDurationMax']),
                'door_view': random.uniform(params['fmriDoorViewDurationMin'], params['fmriDoorViewDurationMax']),
                'move': params['fmriMoveDuration'],
                'anticipation': random.uniform(params['fmriAnticipationDurationMin'], params['fmriAnticipationDurationMax']),
                'outcome': params['fmriPracticeOutcomeDuration'],
            })

        trial_timings = []
        for _ in range(n_trials):
            trial_timings.append({
                'iti': random.uniform(params['fmriITIDurationMin'], params['fmriITIDurationMax']),
                'door_view': random.uniform(params['fmriDoorViewDurationMin'], params['fmriDoorViewDurationMax']),
                'move': params['fmriMoveDuration'],
                'anticipation': random.uniform(params['fmriAnticipationDurationMin'], params['fmriAnticipationDurationMax']),
                'outcome': params['fmriOutcomeDuration'],
            })

        total = baseline + sum(sum(t.values()) for t in practice_timings) + sum(sum(t.values()) for t in trial_timings)
        if min_run <= total <= max_run:
            print(f"fMRI Scan Timing Sum = {total:.2f}s (target: {min_run}-{max_run}s)")
            return practice_timings, trial_timings

    raise RuntimeError(
        f"Failed to sample fMRI timings within [{min_run}s, {max_run}s] after {max_attempts} attempts."
    )
