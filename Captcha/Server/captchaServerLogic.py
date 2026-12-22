import time

from Captcha.Server.shapeGenerator import make_challenge
from Captcha.Server.shapeValidator import check_drawing
from Captcha.Shared.captchaProtocol import NEEDED_CORRECT_IN_ROW, MAX_WRONG_IN_ROW, SMALLEST_SIZE_ALLOWED, TIME_LIMIT_SECONDS


def get_session(sessions, addr):
    '''
    Get the session info for a client address, making a fresh one the first time we see it.
    :param sessions: dict, addr tuple -> session info dict, changed in place
    :param addr: tuple, the client address as used by ServerComm
    :return: dict, the session info for this address
    '''
    if addr not in sessions:
        sessions[addr] = {
            "challenge": None,
            "correctInRow": 0,
            "wrongInRow": 0,
            "isDone": False
        }
    ret = sessions[addr]
    return ret

def start_challenge(sessions, addr):
    '''
    Make a new challenge for this client and store it as the current challenge in its session.
    Returns None once the CAPTCHA is already done (passed or failed) for this connection.
    :param sessions: dict, addr tuple -> session info dict, changed in place
    :param addr: tuple, the client address as used by ServerComm
    :return: dict, the new challenge, or None if the CAPTCHA is already done
    '''
    session = get_session(sessions, addr)
    ret = None
    if not session["isDone"]:
        # avoid repeating the same shape as the last challenge for this client
        lastShape = session["challenge"]["shapeName"] if session["challenge"] else None
        newChallenge = make_challenge(lastShape)
        session["challenge"] = newChallenge
        ret = newChallenge
    return ret

def check_answer(sessions, addr, challengeId, pathPoints, timestamps):
    '''
    Check a submitted drawing against the client's current challenge and update its streak.
    Marks the challenge as used either way, so it can never be answered twice.
    :param sessions: dict, addr tuple -> session info dict, changed in place
    :param addr: tuple, the client address as used by ServerComm
    :param challengeId: string, the challenge id the client says it is answering
    :param pathPoints: list of (x, y) tuples, the recorded mouse path
    :param timestamps: list of floats, seconds since the challenge started for each point
    :return: tuple (isCorrect as bool, reasonText as string)
    '''
    session = get_session(sessions, addr)
    currentChallenge = session["challenge"]
    ret = (False, "No active challenge for this connection")
    if currentChallenge is not None and currentChallenge["challengeId"] == challengeId:
        if currentChallenge["used"]:
            ret = (False, "This challenge was already answered")
        elif time.time() > currentChallenge["endsAtTimestamp"]:
            ret = (False, "Challenge expired")
        else:
            # mark used right away so this challenge can never be answered again
            currentChallenge["used"] = True
            isCorrect, reasonText = check_drawing(
                pathPoints,
                currentChallenge["shapeName"],
                SMALLEST_SIZE_ALLOWED,
                TIME_LIMIT_SECONDS,
                timestamps
            )
            # update the streak counts based on this one drawing
            if isCorrect:
                session["correctInRow"] += 1
                session["wrongInRow"] = 0
            else:
                session["wrongInRow"] += 1
                session["correctInRow"] = 0
            ret = (isCorrect, reasonText)
    return ret

def check_if_done(sessions, addr):
    '''
    Check whether the CAPTCHA has just been decided (passed or failed) for this client, based
    on its current streak, and mark the session as done if so.
    :param sessions: dict, addr tuple -> session info dict, changed in place
    :param addr: tuple, the client address as used by ServerComm
    :return: tuple (isDone as bool, didPass as bool or None if not done yet)
    '''
    session = get_session(sessions, addr)
    ret = (False, None)
    if session["correctInRow"] >= NEEDED_CORRECT_IN_ROW:
        session["isDone"] = True
        ret = (True, True)
    elif session["wrongInRow"] >= MAX_WRONG_IN_ROW:
        session["isDone"] = True
        ret = (True, False)
    return ret
