import time

STATE_CONNECTING = "connecting"
STATE_WAITING_CHALLENGE = "waitingChallenge"
STATE_DRAWING = "drawing"
STATE_WAITING_RESULT = "waitingResult"
STATE_SHOWING_RESULT = "showingResult"
STATE_CAPTCHA_PASSED = "captchaPassed"
STATE_CAPTCHA_FAILED = "captchaFailed"

currentState = STATE_CONNECTING
challengeId = None
shapeName = None
canvasSize = 500
timeLimitSeconds = 15.0
challengeStartTimestamp = None
pathPoints = []
pointTimestamps = []
isMouseDrawing = False
resultSuccess = None
resultReasonText = ""
successStreak = 0
failureStreak = 0


def start_new_challenge(newChallengeId, newShapeName, newCanvasSize, newTimeLimitSeconds):
    '''
    Reset all drawing state when a fresh challenge comes in from the server.
    :param newChallengeId: string, the challenge id from the server
    :param newShapeName: string, the shape the player must draw
    :param newCanvasSize: int, side length of the square drawing canvas in pixels
    :param newTimeLimitSeconds: float, how long the player has to send a drawing
    :return: None
    '''
    global currentState, challengeId, shapeName, canvasSize, timeLimitSeconds, challengeStartTimestamp
    global pathPoints, pointTimestamps, isMouseDrawing, resultSuccess, resultReasonText
    currentState = STATE_DRAWING
    challengeId = newChallengeId
    shapeName = newShapeName
    canvasSize = newCanvasSize
    timeLimitSeconds = newTimeLimitSeconds
    challengeStartTimestamp = time.time()
    pathPoints = []
    pointTimestamps = []
    isMouseDrawing = False
    resultSuccess = None
    resultReasonText = ""

def start_drawing():
    '''
    Begin recording a new stroke: called on mouse button down inside the canvas.
    :return: None
    '''
    global isMouseDrawing, pathPoints, pointTimestamps
    isMouseDrawing = True
    pathPoints = []
    pointTimestamps = []

def add_point(canvasLocalX, canvasLocalY):
    '''
    Record one point of the stroke, only while the mouse button is held down.
    :param canvasLocalX: float, x position relative to the canvas top-left corner
    :param canvasLocalY: float, y position relative to the canvas top-left corner
    :return: None
    '''
    if isMouseDrawing:
        pathPoints.append([canvasLocalX, canvasLocalY])
        pointTimestamps.append(time.time() - challengeStartTimestamp)

def stop_drawing():
    '''
    Stop recording the stroke and move to waiting for the server's answer.
    :return: None
    '''
    global isMouseDrawing, currentState
    isMouseDrawing = False
    currentState = STATE_WAITING_RESULT

def set_result(success, reasonText):
    '''
    Store the server's answer on the submitted drawing so it can be shown, and update the
    locally tracked streak counts purely for on-screen progress display.
    :param success: bool, whether the drawing matched the requested shape
    :param reasonText: string, short explanation shown to the player
    :return: None
    '''
    global currentState, resultSuccess, resultReasonText, successStreak, failureStreak
    currentState = STATE_SHOWING_RESULT
    resultSuccess = success
    resultReasonText = reasonText
    if success:
        successStreak += 1
        failureStreak = 0
    else:
        failureStreak += 1
        successStreak = 0

def set_finished(success, reasonText):
    '''
    Move to the final passed or failed state once the server has decided the whole CAPTCHA.
    :param success: bool, True if the player reached the needed streak of correct drawings
    :param reasonText: string, short explanation of why the CAPTCHA ended
    :return: None
    '''
    global currentState, resultReasonText
    currentState = STATE_CAPTCHA_PASSED if success else STATE_CAPTCHA_FAILED
    resultReasonText = reasonText

def ask_next_challenge():
    '''
    Move to the waiting-for-challenge state after the player asks to continue past a result screen.
    :return: None
    '''
    global currentState
    currentState = STATE_WAITING_CHALLENGE

def get_time_left():
    '''
    Work out how many seconds are left before the current challenge runs out.
    :return: float, seconds left, floored at zero
    '''
    timePassed = time.time() - challengeStartTimestamp
    ret = max(0.0, timeLimitSeconds - timePassed)
    return ret
