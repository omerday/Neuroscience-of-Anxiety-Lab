import random
import pandas
import pandas as pd
import sounddevice as sounddevice
from psychopy import core, visual, event
import time
import pygame
import helpers
from psychopy.iohub import launchHubServer
from psychopy.iohub.client.keyboard import Keyboard
from psychopy.visual import Window, MovieStim3, FINISHED
from psychopy import sound
import psychtoolbox as ptb

import serialHandler
import dataHandler

MIN_LOCATION = -1.1
MAX_LOCATION = 1.85

_FMRI_ASSETS_CACHE = {}

WAIT_TIME_ON_DOOR = 4

MIDDLE_SUMMARY_STR1_HE = "בואו ננוח מעט.\n"
MIDDLE_SUMMARY_STR2Key_HE = "לחצו על הרווח כשאתם מוכנים להמשיך."
MIDDLE_SUMMARY_STR2Joy_HE = "לחצו על הג'ויסטיק כשאתם מוכנים להמשיך."

MIDDLE_SUMMARY_STR1_EN = "Let's rest a bit.\n"
MIDDLE_SUMMARY_STR2Key_EN = "Press the spacebar when you're ready."
MIDDLE_SUMMARY_STR2Joy_EN = "Press the joystick when you're ready."

FINAL_SUMMARY_STR1_EN = "You scored "
FINAL_SUMMARY_STR2_EN = "Coins!\n Well done!\n\nThank you for your participation."

FINAL_SUMMARY_STR1_HE = "צברת "
FINAL_SUMMARY_STR2_HE = "מטבעות\n כל הכבוד!\n\n תודה על השתתפותך בניסוי."

SOUNDS = {
    "lock": "./sounds/click_1s.wav",
    "reward": "./sounds/new_reward.mp3",
    "punishment": "./sounds/monster.mp3",
    "beep": "./sounds/beep_for_anticipation.mp3",
    "scream": "./sounds/shock_sound_1.mp3"
}


def setup_door(window, params, reward: int, punishment: int, draw: bool = True):
    """
    Show door corresponding to the reward and punishment sent as arguments. Chooses the size in which it starts
    either randomly or fixed according to the parameters in order to be able to zoom out nicely.
    :param params: parameters from the main run
    :param window: psychopy windows object
    :param reward: reward (1-7)
    :param punishment: punishment (1-7)
    :return: image: the image object that will be used for movements
    :return: location: the relative location of the subject from the door, should be 1-100
    """
    random.seed()
    if params['startingDistance'] == 'Random':
        location = round(random.uniform(MIN_LOCATION, MAX_LOCATION), 2)
    elif params['startingDistance'] == '40-60':
        location = round(random.uniform(MIN_LOCATION / 5, MAX_LOCATION / 5), 2)
    else:
        location = 0

    imagePath = params['doorImagePathPrefix'] + f"p{punishment}r{reward}" + params['imageSuffix']

    image = visual.ImageStim(window, image=imagePath,
                             size=((2 + location), (2 + location)),
                             units="norm", opacity=1)
    if draw:
        image.draw()
        window.mouseVisible = False
        window.update()
    return image, location


def move_screen(window, params, image: visual.ImageStim, location, units, overlay=None):
    """
    The method brings the image closer or further from the subject, according to the units of movement given.
    The units are converted from 1-100 to 0-1, and added to the location.
    :param window:
    :param params:
    :param image:
    :param location:
    :param units:
    :param overlay: optional ImageStim drawn on top of the door with the same size
    :return: image: the updated image object
    :return: location: the updated location. Will be used to determine the chance of the door opening.
    """
    location = location + (units / 100)
    image.size = (2 + location, 2 + location)
    image.draw()
    if overlay is not None:
        overlay.size = (2 + location, 2 + location)
        overlay.draw()
    window.mouseVisible = False
    window.update()
    return image, location


def get_movement_input_keyboard(window, params, image: visual.ImageStim, location, end_time: time.time,
                                dict_for_df: dict, io, miniDf: pandas.DataFrame, summary_df=None):
    """
    The method gets up/down key state and moves the screen accordingly.
    For the given amount of time, it loops through keyboard events looking for up/down/space keys and performs
    the required operation.

    :param dict_for_df:
    :param window:
    :param params:
    :param image:
    :param location:
    :param end_time:
    :return: location, Df and dictionary
    """

    keyboard = io.devices.keyboard
    keyboard.clearEvents()
    space = False
    while time.time() < end_time and not space:
        for event in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if event.key == "escape":
                helpers.graceful_quitting(window, params, miniDf, summary_df)
                window.close()
                core.quit()
            if event.key == 'up':
                upHold = True
                while upHold:
                    for releaseEvent in keyboard.getKeys(etype=Keyboard.KEY_RELEASE):
                        if releaseEvent.key == 'up':
                            upHold = False
                    # Dividing into segments by location, in order to get the motion smoother.
                    # If we're close to the door, the movements need to be a bit faster, and as we get back we need it
                    # Gradually get slower.
                    if 0.25 <= location < MAX_LOCATION:
                        image, location = move_screen(window, params, image, location,
                                                      params['sensitivity'] * 0.5 * 1.5)
                    elif 0 <= location < 0.25:
                        image, location = move_screen(window, params, image, location,
                                                      params['sensitivity'] * 0.5 * 1.25)
                    elif location < 0:
                        image, location = move_screen(window, params, image, location, params['sensitivity'] * 0.5)
            elif event.key == 'down':
                downHold = True
                while downHold:
                    for releaseEvent in keyboard.getKeys(etype=Keyboard.KEY_RELEASE):
                        if releaseEvent == 'down':
                            downHold = False
                    # Dividing into segments corresponding with the "down" motion
                    if MIN_LOCATION < location < 0:
                        image, location = move_screen(window, params, image, location, params['sensitivity'] * (-0.5))
                    elif 0 <= location <= 0.25:
                        image, location = move_screen(window, params, image, location,
                                                      params['sensitivity'] * (-0.5) * 1.25)
                    elif location > 0.25:
                        image, location = move_screen(window, params, image, location,
                                                      params['sensitivity'] * (-0.5) * 1.5)
            elif event.key == ' ' or event.key == 'space':
                space = True
                break

    location = normalize_location(location)
    dict_for_df = update_movement_in_dict(dict_for_df, location)
    return location, dict_for_df, space


def get_movement_input_joystick(window, params, image: visual.ImageStim, location, end_time: time.time,
                                dict_for_df: dict, miniDf: pandas.DataFrame, summary_df=None):
    """
        The method gets movement gestures from the joystick.
        For the given amount of time, it loops through joystick events looking for up/down/lock/quit keys and performs
        the required operation.

        :param dict_for_df:
        :param miniDf:
        :param summary_df:
        :param window:
        :param params:
        :param image:
        :param location:
        :param end_time:
        :return: location, Df and dictionary

        """
    pygame.init()
    joy = pygame.joystick.Joystick(0)
    joy.init()
    joystickButton = False
    while time.time() < end_time and not joystickButton:

        for event in pygame.event.get():
            if joystickButton:
                break
            if event.type == pygame.QUIT:
                helpers.graceful_quitting(window, params,miniDf, summary_df)
                window.close()
                core.quit()
            if event.type == pygame.JOYBUTTONDOWN:
                if event.button == 7:
                    helpers.graceful_quitting(window, params,miniDf, summary_df)
                    window.close()
                    core.quit()
                elif event.button == 0:
                    joystickButton = True

        joystickMovement = joy.get_axis(1)
        if joystickMovement > 0.55 or joystickMovement < -0.55:
            speed = 2
        elif joystickMovement > 0.25 or joystickMovement < -0.25:
            speed = 1
        else:
            speed = 0

        if joystickMovement > 0 and MIN_LOCATION < location < 0:
            image, location = move_screen(window, params, image, location,
                                          params['sensitivity'] * -0.5 * speed)
        elif joystickMovement > 0 and 0 <= location < 0.25:
            image, location = move_screen(window, params, image, location,
                                          params['sensitivity'] * -0.5 * 1.25 * speed)
        elif joystickMovement > 0 and location >= 0.25:
            image, location = move_screen(window, params, image, location,
                                          params['sensitivity'] * -0.5 * 1.5 * speed)
        elif joystickMovement < 0 and 0.25 <= location < MAX_LOCATION:
            image, location = move_screen(window, params, image, location,
                                          params['sensitivity'] * 0.5 * 1.5 * speed)
        elif joystickMovement < 0 and 0 <= location < 0.25:
            image, location = move_screen(window, params, image, location,
                                          params['sensitivity'] * 0.5 * 1.25 * speed)
        elif joystickMovement < 0 and location < 0:
            image, location = move_screen(window, params, image, location,
                                          params['sensitivity'] * 0.5 * speed)
    location = normalize_location(location)
    dict_for_df = update_movement_in_dict(dict_for_df, location)
    return location, dict_for_df, joystickButton


def normalize_location(location: int):
    """
    Normalizing the location in order to be in a 0-100 scale.
    Args:
        location:

    Returns:

    """
    if location > MAX_LOCATION:
        location = MAX_LOCATION
    elif location < MIN_LOCATION:
        location = MIN_LOCATION
    if location > 0:
        locationNormalized = round((location * 100) / MAX_LOCATION)
    else:
        locationNormalized = round((location * 100) / (-1 * MIN_LOCATION))
    locationNormalized = round(locationNormalized / 2 + 50)
    return locationNormalized


def update_movement_in_dict(dict_for_df: dict, locationNormalized):
    dict_for_df['CurrentTime'] = round(time.time() - dict_for_df['StartTime'], 2)
    dict_for_df['CurrentDistance'] = locationNormalized
    if locationNormalized > dict_for_df['Distance_max']:
        dict_for_df['Distance_max'] = locationNormalized
    if locationNormalized < dict_for_df['Distance_min']:
        dict_for_df['Distance_min'] = locationNormalized

    return dict_for_df


def start_door(window: visual.Window, params, image: visual.ImageStim, reward: int, punishment: int, total_coins: int,
               location, dict_for_df: dict, io, scenarioIndex: int, miniDf: pandas.DataFrame,
               summary_df=None, ser=None, scream=False, highValue=False):
    """
    The method executes the entire door logic.
    It shows the door, executes a get_movement method, and after it's complete - it randomizes a 0-1 number that will
    determine whether the door will open, according to the location.
    then, if the door opens, it randomizes a 0-1 number again, to determine whether it will give a punishment or a
    reward. odds for each are equal, 50-50, and the randomization is seeded every time.
    Args:
        window:
        params:
        image:
        reward:
        punishment:
        total_coins:
        location:
        Df:
        dict_for_df:
        io:
        scenarioIndex:
        miniDf:
        summary_df:
        ser:

    Returns:
        coins, total_time, Df, miniDf, dict_for_df, lock

    """
    # Set end time for 10s max
    start_time = time.time()
    end_time = start_time + 10

    # Add initial dict parameters
    dict_for_df['RoundStartTime'] = round(time.time() - dict_for_df['StartTime'], 2)
    dict_for_df["ScenarioIndex"] = scenarioIndex
    dict_for_df["Total_coins"] = total_coins
    if not params['reducedEvents']:
        miniDf = pandas.concat([miniDf, pandas.DataFrame.from_records([dict_for_df])])
        dict_for_df.pop("ScenarioIndex")
    dict_for_df['Distance_max'] = round(normalize_location(location))
    dict_for_df['Distance_min'] = round(normalize_location(location))

    # Get movement for 10 seconds or until the door is locked.
    if params['keyboardMode']:
        location, dict_for_df, lock = get_movement_input_keyboard(window, params, image, location, end_time,
                                                                      dict_for_df, io,
                                                                      miniDf, summary_df)
    else:
        location, dict_for_df, lock = get_movement_input_joystick(window, params, image, location, end_time,
                                                                      dict_for_df,
                                                                      miniDf, summary_df)

    if not params['reducedEvents']:
        dict_for_df["ScenarioIndex"] = scenarioIndex + 50
        if params['recordPhysio']:
            serialHandler.report_event(ser, dict_for_df["ScenarioIndex"])
    total_time = time.time() - start_time
    dict_for_df["DistanceFromDoor_SubTrial"] = location
    dict_for_df['Distance_lock'] = 1 if lock else 0
    dict_for_df["DoorAction_RT"] = round(total_time * 1000, 2) if total_time < 10 else 10
    dict_for_df["CurrentTime"] = round(time.time() - dict_for_df['StartTime'], 2)
    if not params['reducedEvents']:
        miniDf = pandas.concat([miniDf, pandas.DataFrame.from_records([dict_for_df])])
        dict_for_df.pop("ScenarioIndex")

    # Seed randomization for waiting time and for door opening chance:
    random.seed(time.time() % 60)  # Seeding using the current second in order to have relatively random seed
    doorWaitTime = 3 + random.random()  # Randomize waiting time between 3-4 seconds
    dict_for_df["Door_anticipation_time"] = doorWaitTime * 1000

    if params['soundOn']:
        play_sound("lock", 0.5, )

    if scream:
        play_scream(doorWaitTime)
    else:
        helpers.wait_for_time(doorWaitTime)

    # Randomize door opening chance according to location.
    # The randomized number should be between 0 to location/100 in order for the door to open.
    # The higher the location - the greater the chances. If the subject stayed in middle - it's 50-50
    doorOpenChance = random.random()
    isDoorOpening = doorOpenChance <= (location / 100)
    print(f"doorChance - {doorOpenChance}, location - {location / 100}, isOpening - {isDoorOpening}")

    dict_for_df["Door_opened"] = 1 if isDoorOpening else 0
    dict_for_df["DoorStatus"] = 'opened' if isDoorOpening else 'closed'
    dict_for_df["CurrentTime"] = round(time.time() - dict_for_df['StartTime'], 2)
    dict_for_df["Total_coins"] = total_coins
    coins = 0

    if isDoorOpening:
        # Randomize the chances for p/r. If above 0.5 - reward. else - punishment.
        rewardChance = random.random()

        if rewardChance >= 0.5:
            # outcomeString = f'{reward}_reward'
            outcome_string = "reward" if not params['outcomeString'] else f"reward_{reward}"
            coins = reward
            dict_for_df["DidWin"] = 1
            dict_for_df["Door_outcome"] = 'reward'
        else:
            # outcomeString = f'{punishment}_punishment'
            outcome_string = "punishment" if not params['outcomeString'] else f"punishment_{punishment}"
            coins = -1 * punishment
            dict_for_df["DidWin"] = 0
            dict_for_df["Door_outcome"] = 'punishment'

        if highValue:
            outcome_string += "0"
        doorFrameImg = visual.ImageStim(window, image=params['doorOutcomePath'] + outcome_string + ".png",
                                        size=(image.size[0], image.size[1]),
                                        pos=(0, 0), units="norm", opacity=1)
        image.draw()
        # outcomeImage.draw()
        doorFrameImg.draw()
        window.mouseVisible = False
        window.update()

        dict_for_df["ScenarioIndex"] = 200 + coins
        if params['recordPhysio']:
            serialHandler.report_event(ser, dict_for_df["ScenarioIndex"])

        dict_for_df["Total_coins"] += coins
        miniDf = pandas.concat([miniDf, pandas.DataFrame.from_records([dict_for_df])])

        if params['soundOn']:
            play_sound(dict_for_df["Door_outcome"], WAIT_TIME_ON_DOOR)
        else:
            waitTimeStart = time.time()
            while time.time() < waitTimeStart + WAIT_TIME_ON_DOOR:
                dict_for_df["CurrentTime"] = round(time.time() - dict_for_df['StartTime'], 2)
                core.wait(1 / 1000)

        # del outcomeImage
        del doorFrameImg
        window.mouseVisible = False
        window.update()

    else:
        dict_for_df["ScenarioIndex"] = 200
        miniDf = pandas.concat([miniDf, pandas.DataFrame.from_records([dict_for_df])])

        doorFrameImg = visual.ImageStim(window, image=params['doorImagePathPrefix'] + 'lock' + ".png",
                                        size=(image.size[0], image.size[1]),
                                        pos=(0, 0), units="norm", opacity=1)
        image.draw()
        doorFrameImg.draw()
        window.mouseVisible = False
        window.update()

        if params['recordPhysio']:
            serialHandler.report_event(ser, 200)

        waitTimeStart = time.time()
        while time.time() < waitTimeStart + WAIT_TIME_ON_DOOR:
            dict_for_df["CurrentTime"] = round(time.time() - dict_for_df['StartTime'], 2)
            core.wait(1 / 1000)

        del doorFrameImg
        window.mouseVisible = False
        window.update()

    image.setImage('./img/iti.jpg')
    image.setSize((3.2, 3.2))
    image.draw()
    window.mouseVisible = False
    window.update()
    start_time = time.time()
    iti_time = random.uniform(params['ITIDurationMin'], params['ITIDurationMax'])
    print(f"ITI Set time - {iti_time}")
    while time.time() < start_time + iti_time:
        dict_for_df["CurrentTime"] = round(time.time() - dict_for_df['StartTime'], 2)
        dict_for_df["ITI_duration"] = iti_time
        image.size += 0.05
        image.draw()
        window.mouseVisible = False
        window.update()
        core.wait(0.03)
    print(f"ITI actual time - {time.time() - start_time}")

    return coins, total_time, miniDf, dict_for_df, lock


def show_screen_pre_match(window: visual.Window, params: dict, session: int, io,
                          mini_df: pd.DataFrame,
                          summary_df: pd.DataFrame, coins=0):
    """
    Show a screen according to the stage the subject is in, mostly a resting message.
    Args:
        window:
        params:
        session:
        io:
        df:
        mini_df:
        summary_df:
        coins:
    """
    if session == 2 or session == 3:
        if params["language"] == "Hebrew":
            message = visual.TextStim(window,
                                      text=MIDDLE_SUMMARY_STR1_HE + (MIDDLE_SUMMARY_STR2Key_HE if params[
                                          "keyboardMode"] else MIDDLE_SUMMARY_STR2Joy_HE),
                                      units="norm",
                                      color=(255, 255, 255), languageStyle='RTL')
        else:
            message = visual.TextStim(window,
                                      text=MIDDLE_SUMMARY_STR1_EN + (MIDDLE_SUMMARY_STR2Key_EN if params[
                                          "keyboardMode"] else MIDDLE_SUMMARY_STR2Joy_EN),
                                      units="norm",
                                      color=(255, 255, 255), languageStyle='LTR')
        message.draw()

    else:
        screenNames = ["practice_start", "start_main_game"]
        image = visual.ImageStim(win=window, units="norm", opacity=1, size=(2, 2))
        if params["language"] == "Hebrew":
            image.image = "./img/InstructionsHebrew/" + screenNames[session] + ".jpeg"
        else:
            image.image = "./img/InstructionsEnglish/" + screenNames[session] + ".jpeg"
        image.draw()
    window.mouseVisible = False
    window.update()
    if params["keyboardMode"] or params.get("fmriVersion", False):
        helpers.wait_for_space_no_df(window, io, params=params, mini_df=mini_df, summary_df=summary_df)
    else:
        helpers.wait_for_joystick_no_df(window, mini_df=mini_df, summary_df=summary_df)


def show_screen_post_simulation(window: visual.Window, params: dict, io, mini_df=None):
    image = visual.ImageStim(win=window, units="norm", opacity=1, size=(2, 2))
    image.image = ("./img/InstructionsHebrew/" if params[
                                                      "language"] == "Hebrew" else "./img/InstructionsEnglish/") + "SimulationRunEnd.jpeg"

    image.draw()
    window.mouseVisible = False
    window.update()

    if params["keyboardMode"] or params.get("fmriVersion", False):
        helpers.wait_for_space_no_df(window, io, params, mini_df)
    else:
        helpers.wait_for_joystick_no_df(window, params, mini_df)


def show_wheel(window: visual.Window, params: dict, io=None):
    """
    A wheel video that randomizes winning 5-6-7 coins. it doesn't actually affect the amount of coins the subject starts
    with.
    Args:
        window:
        params:
        io:

    Returns:

    """
    award_choice = random.choice([5, 6, 7])
    movie_path = f"./img/Wheels/{award_choice}_{params['language'][:3]}.mp4"
    movie = visual.MovieStim3(window, filename=movie_path, size=(2, 2), units="norm")

    while movie.status != FINISHED:
        movie.draw()
        window.mouseVisible = False
        window.flip()

    if params["keyboardMode"] or params.get("fmriVersion", False):
        helpers.wait_for_space_no_df(window, io, params=params)
    else:
        helpers.wait_for_joystick_no_df(window)

    del movie
    return


def show_screen_post_match(window: visual.Window, params: dict, io, coins=0, mini_df=None):
    if params["language"] == "Hebrew":
        message = visual.TextStim(window,
                                  text=FINAL_SUMMARY_STR1_HE + f'{coins} ' + FINAL_SUMMARY_STR2_HE,
                                  units="norm",
                                  color=(255, 255, 255), languageStyle='RTL')
    else:
        message = visual.TextStim(window,
                                  text=FINAL_SUMMARY_STR1_EN + f'{coins} ' + FINAL_SUMMARY_STR2_EN,
                                  units="norm",
                                  color=(255, 255, 255), languageStyle='LTR')
    message.draw()
    window.mouseVisible = False
    window.update()
    if params["keyboardMode"] or params.get("fmriVersion", False):
        helpers.wait_for_space_no_df(window, io, params, mini_df)
    else:
        helpers.wait_for_joystick_no_df(window, params, mini_df)

def play_scream(waitTime: float, volume=.5):
    core.wait(1)
    now = ptb.GetSecs()
    soundToPlay = sound.Sound(SOUNDS["scream"], volume=volume)
    soundToPlay.play(when=now)
    startTime = time.time()
    while time.time() < startTime + 1.5:
        core.wait(1/500)
    soundToPlay.stop()
    while time.time() < startTime + waitTime - 1:
        core.wait(1/500)
    return

def play_sound(soundType: str, waitTime: float, volume=.4):
    """
    The method plays a sound and sleeps through it, while recording data for the DF
    """

    soundToPlay = sound.Sound(SOUNDS[soundType], volume=volume)
    now = ptb.GetSecs()
    soundToPlay.play(when=now)
    startTime = time.time()
    while time.time() < startTime + waitTime:
        core.wait(1 / 1000)
    soundToPlay.stop()
    return


def preload_fmri_scan_assets(window: visual.Window, params: dict, scan_scenarios: list):
    """
    Preload reusable fMRI stimuli (ITI hallway, yellow box, lock overlay) and all door images
    for the upcoming scan before the scanner trigger so stage transitions have zero load latency.
    """
    if window not in _FMRI_ASSETS_CACHE:
        _FMRI_ASSETS_CACHE[window] = {
            'iti': visual.ImageStim(window, image='./img/iti.jpg', size=(3.2, 3.2), units="norm", opacity=1),
            'yellow_box': visual.ImageStim(window, image='./img/yellow_box_around_door.png',
                                           size=(2, 2), pos=(0, 0), units="norm", opacity=1),
            'lock': visual.ImageStim(window, image=params['doorImagePathPrefix'] + 'lock.png',
                                     size=(2, 2), pos=(0, 0), units="norm", opacity=1),
            'doors': {},
        }

    doors_cache = _FMRI_ASSETS_CACHE[window]['doors']
    needed = {(0, 0)} | set(scan_scenarios)
    for reward, punishment in needed:
        if (reward, punishment) not in doors_cache:
            img_path = params['doorImagePathPrefix'] + f"p{punishment}r{reward}" + params['imageSuffix']
            doors_cache[(reward, punishment)] = visual.ImageStim(
                window, image=img_path, size=(2, 2), units="norm", opacity=1)

    return _FMRI_ASSETS_CACHE[window]


def _choose_starting_location(params: dict) -> float:
    random.seed()
    if params['startingDistance'] == 'Random':
        return round(random.uniform(MIN_LOCATION, MAX_LOCATION), 2)
    elif params['startingDistance'] == '40-60':
        return round(random.uniform(MIN_LOCATION / 5, MAX_LOCATION / 5), 2)
    return 0


def run_fmri_iti(window: visual.Window, params: dict, io, duration: float,
                 dict_for_df: dict, mini_df=None, summary_df=None, iti_image=None,
                 end_time: float = None):
    """Show the expanding hallway ITI image until `end_time` (or for `duration` seconds)."""
    keyboard = io.devices.keyboard
    start_size = 3.2
    end_size = 6.0
    if iti_image is None:
        iti_image = visual.ImageStim(window, image='./img/iti.jpg', size=(start_size, start_size),
                                     units="norm", opacity=1)
    start_time = time.time()
    if end_time is None:
        end_time = start_time + duration
    total_dur = max(end_time - start_time, 1e-6)
    dict_for_df["ITI_duration"] = round(duration, 3)

    while True:
        now = time.time()
        if now >= end_time:
            break
        for ev in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if ev.key == "escape":
                helpers.graceful_quitting(window, params, mini_df, summary_df)

        progress = min(1.0, (now - start_time) / total_dur)
        curr_size = start_size + (end_size - start_size) * progress
        iti_image.setSize((curr_size, curr_size))
        iti_image.draw()
        window.mouseVisible = False
        window.flip()
        dict_for_df["CurrentTime"] = round(now - dict_for_df['StartTime'], 2)
        core.wait(0.03)


def _step_forward(window, params, image, location, overlay=None):
    if 0.25 <= location < MAX_LOCATION:
        return move_screen(window, params, image, location, params['sensitivity'] * 0.5 * 1.5, overlay=overlay)
    elif 0 <= location < 0.25:
        return move_screen(window, params, image, location, params['sensitivity'] * 0.5 * 1.25, overlay=overlay)
    elif location < 0:
        return move_screen(window, params, image, location, params['sensitivity'] * 0.5, overlay=overlay)
    return image, location


def _step_backward(window, params, image, location, overlay=None):
    if MIN_LOCATION < location < 0:
        return move_screen(window, params, image, location, params['sensitivity'] * (-0.5), overlay=overlay)
    elif 0 <= location <= 0.25:
        return move_screen(window, params, image, location, params['sensitivity'] * (-0.5) * 1.25, overlay=overlay)
    elif location > 0.25:
        return move_screen(window, params, image, location, params['sensitivity'] * (-0.5) * 1.5, overlay=overlay)
    return image, location


def get_movement_input_fmri(window, params, image: visual.ImageStim, location, duration: float,
                            dict_for_df: dict, io, mini_df: pandas.DataFrame, summary_df=None,
                            yellow_box=None, yellow_box_dur: float = 0.0):
    """
    Handle fMRI button-box movement for `duration` seconds:
      'b' = forward (approach), 'd' = backward (avoid), 'c' = lock.
    If `yellow_box` is provided, it is shown on top of the door for the first `yellow_box_dur`
    seconds of movement (following door movement) and then removed.
    If locked manually before `duration` elapses, movement stops but we still wait until the full
    `duration` has passed so scan timing stays exact.
    """
    keyboard = io.devices.keyboard
    keyboard.clearEvents()
    start_time = time.time()
    end_time = start_time + duration
    cue_end = start_time + yellow_box_dur
    cue_visible = yellow_box is not None and yellow_box_dur > 0
    locked = False
    lock_rt = duration
    holding = None  # 'b' or 'd'

    if cue_visible:
        yellow_box.setSize((image.size[0], image.size[1]))
        image.draw()
        yellow_box.draw()
        window.mouseVisible = False
        window.flip()

    while time.time() < end_time and not locked:
        if cue_visible and time.time() >= cue_end:
            cue_visible = False
            image.draw()
            window.mouseVisible = False
            window.flip()

        for ev in keyboard.getKeys(etype=Keyboard.KEY_PRESS):
            if ev.key == "escape":
                helpers.graceful_quitting(window, params, mini_df, summary_df)
            elif ev.key == 'c':
                locked = True
                lock_rt = time.time() - start_time
                break
            elif ev.key in ('b', 'd'):
                holding = ev.key

        if locked:
            break

        for rel in keyboard.getKeys(etype=Keyboard.KEY_RELEASE):
            if rel.key == holding:
                holding = None

        overlay = yellow_box if cue_visible else None
        if holding == 'b':
            image, location = _step_forward(window, params, image, location, overlay=overlay)
        elif holding == 'd':
            image, location = _step_backward(window, params, image, location, overlay=overlay)
        else:
            core.wait(0.01)

    if cue_visible:
        image.draw()
        window.mouseVisible = False
        window.flip()

    if locked:
        if params['soundOn']:
            remaining = end_time - time.time()
            if remaining > 0.05:
                play_sound("lock", min(0.5, remaining))
        remaining = end_time - time.time()
        if remaining > 0:
            helpers.wait_for_time_with_escape(window, params, io, remaining,
                                              mini_df=mini_df, summary_df=summary_df)

    normalized = normalize_location(location)
    dict_for_df = update_movement_in_dict(dict_for_df, normalized)
    return normalized, dict_for_df, locked, lock_rt


def start_fmri_door(window: visual.Window, params: dict, reward: int, punishment: int, total_coins: int,
                    dict_for_df: dict, io, scenario_index: int, mini_df: pandas.DataFrame,
                    summary_df: pandas.DataFrame, timing: dict, scan_num: int, trial_num: int,
                    is_practice: bool = False, ser=None, events_df=None):
    """
    Execute a single fMRI trial (practice or functional) in exact order:
      1. ITI (5-7s hallway zoom)
      2. Door view with movement disabled (2-3s)
      3. Movement window until manual or automatic lock (6s total)
      4. Anticipation (2-4s)
      5. Outcome (4s: locked for practice; locked / reward / punishment for functional trials)
    Every stage is logged to `events_df` and reported to BioPac via `dataHandler.log_fmri_event`.
    """
    trial_type = 'practice' if is_practice else 'functional'

    def _log(stage, duration=0.0, distance=None, locked_manually=None,
             rt_ms=None, outcome='', coins_change=None, cur_coins=total_coins):
        return dataHandler.log_fmri_event(
            params, events_df, ser,
            scan=scan_num, trial=trial_num, trial_type=trial_type, stage=stage,
            duration=duration, reward=reward, punishment=punishment,
            scenario_index=scenario_index, distance=distance,
            locked_manually=locked_manually, rt_ms=rt_ms,
            outcome=outcome, coins_change=coins_change, total_coins=cur_coins)

    # Retrieve preloaded assets (preloaded before scan start for zero-latency flips)
    assets = preload_fmri_scan_assets(window, params, [(reward, punishment)])
    iti_image = assets['iti']
    yellow_box = assets['yellow_box']
    lock_img = assets['lock']
    image = assets['doors'][(reward, punishment)]

    # 1. ITI
    iti_image.setSize((3.2, 3.2))
    iti_image.draw()
    window.mouseVisible = False
    window.flip()
    stage_end = time.time() + timing['iti']
    events_df = _log('iti', duration=timing['iti'])
    run_fmri_iti(window, params, io, timing['iti'], dict_for_df,
                 mini_df=mini_df, summary_df=summary_df, iti_image=iti_image, end_time=stage_end)

    # 2. Door shown on screen, moving disabled
    location = _choose_starting_location(params)
    image.setSize((2 + location, 2 + location))
    image.draw()
    window.mouseVisible = False
    window.flip()
    stage_end = time.time() + timing['door_view']

    start_distance = round(normalize_location(location))
    dict_for_df['DistanceAtStart'] = location * 100 if (not is_practice and location != 0) else (
        location * 100 if is_practice else 50)
    dict_for_df['RoundStartTime'] = round(time.time() - dict_for_df['StartTime'], 2)
    dict_for_df['ScenarioIndex'] = scenario_index
    dict_for_df['Total_coins'] = total_coins
    dict_for_df['Distance_max'] = start_distance
    dict_for_df['Distance_min'] = start_distance

    if not params['reducedEvents']:
        mini_df = pandas.concat([mini_df, pandas.DataFrame.from_records([dict_for_df])])
        dict_for_df.pop('ScenarioIndex')

    events_df = _log('door_view', duration=timing['door_view'], distance=start_distance)
    remaining = stage_end - time.time()
    if remaining > 0:
        helpers.wait_for_time_with_escape(window, params, io, remaining,
                                          mini_df=mini_df, summary_df=summary_df)

    # 3. Movement window (6s fixed; yellow box cue shown for the first 0.5s of movement)
    stage_end = time.time() + timing['move']
    events_df = _log('door_move', duration=timing['move'], distance=start_distance)
    remaining = stage_end - time.time()
    location, dict_for_df, lock, rt = get_movement_input_fmri(
        window, params, image, location, max(0.0, remaining), dict_for_df, io, mini_df, summary_df,
        yellow_box=yellow_box, yellow_box_dur=params.get('fmriYellowBoxDuration', 0.5))

    rt_ms = round(rt * 1000, 2) if lock else round(timing['move'] * 1000, 2)
    dict_for_df['DistanceFromDoor_SubTrial'] = location
    dict_for_df['Distance_lock'] = 1 if lock else 0
    dict_for_df['DoorAction_RT'] = round(rt * 1000, 2) if lock else timing['move']
    dict_for_df['CurrentTime'] = round(time.time() - dict_for_df['StartTime'], 2)

    if not params['reducedEvents']:
        dict_for_df['ScenarioIndex'] = scenario_index + 50
        mini_df = pandas.concat([mini_df, pandas.DataFrame.from_records([dict_for_df])])
        dict_for_df.pop('ScenarioIndex')

    events_df = _log('door_lock', duration=0.0, distance=location,
                     locked_manually=1 if lock else 0, rt_ms=rt_ms)

    # 4. Anticipation (determine outcome & preload outcome texture during this 2-4s wait)
    anticipation_dur = timing['anticipation']
    stage_end = time.time() + anticipation_dur
    dict_for_df['Door_anticipation_time'] = round(anticipation_dur * 1000, 2)
    events_df = _log('anticipation', duration=anticipation_dur, distance=location,
                     locked_manually=1 if lock else 0)

    if params['soundOn'] and not lock:
        remaining = stage_end - time.time()
        if remaining > 0.05:
            play_sound("lock", min(0.5, remaining))

    # Pre-compute outcome and preload its overlay texture during anticipation so outcome flips instantly
    coins = 0
    outcome_label = 'lock'
    if is_practice:
        is_door_opening = False
    else:
        random.seed(time.time() % 60)
        door_open_chance = random.random()
        is_door_opening = door_open_chance <= (location / 100)
        print(f"doorChance - {door_open_chance}, location - {location / 100}, isOpening - {is_door_opening}")

    if is_door_opening:
        reward_chance = random.random()
        if reward_chance >= 0.5:
            outcome_string = "reward" if not params['outcomeString'] else f"reward_{reward}"
            coins = reward
            outcome_label = 'reward'
        else:
            outcome_string = "punishment" if not params['outcomeString'] else f"punishment_{punishment}"
            coins = -1 * punishment
            outcome_label = 'punishment'
        outcome_overlay = visual.ImageStim(window, image=params['doorOutcomePath'] + outcome_string + ".png",
                                           size=(image.size[0], image.size[1]),
                                           pos=(0, 0), units="norm", opacity=1)
    else:
        lock_img.setSize((image.size[0], image.size[1]))
        outcome_overlay = lock_img

    remaining = stage_end - time.time()
    if remaining > 0:
        helpers.wait_for_time_with_escape(window, params, io, remaining,
                                          mini_df=mini_df, summary_df=summary_df)

    # 5. Outcome (preloaded texture flips immediately)
    outcome_dur = timing['outcome']
    image.draw()
    outcome_overlay.draw()
    window.mouseVisible = False
    window.flip()
    stage_end = time.time() + outcome_dur

    dict_for_df['Door_opened'] = 1 if is_door_opening else 0
    dict_for_df['DoorStatus'] = 'opened' if is_door_opening else 'closed'
    dict_for_df['CurrentTime'] = round(time.time() - dict_for_df['StartTime'], 2)
    dict_for_df['Total_coins'] = total_coins

    if is_door_opening:
        dict_for_df['DidWin'] = 1 if outcome_label == 'reward' else 0
        dict_for_df['Door_outcome'] = outcome_label
        dict_for_df['ScenarioIndex'] = 200 + coins
        dict_for_df['Total_coins'] += coins
    else:
        dict_for_df['ScenarioIndex'] = 200

    mini_df = pandas.concat([mini_df, pandas.DataFrame.from_records([dict_for_df])])
    events_df = _log('outcome', duration=outcome_dur, distance=location,
                     locked_manually=1 if lock else 0, outcome=outcome_label,
                     coins_change=coins, cur_coins=total_coins + coins)

    remaining = stage_end - time.time()
    if remaining > 0:
        if is_door_opening and params['soundOn']:
            play_sound(outcome_label, remaining)
        else:
            helpers.wait_for_time_with_escape(window, params, io, remaining,
                                              mini_df=mini_df, summary_df=summary_df)

    if is_door_opening:
        del outcome_overlay

    return coins, rt, mini_df, dict_for_df, lock, events_df
