import json


CANVAS_SIZE = 500
NEEDED_CORRECT_IN_ROW = 3
MAX_WRONG_IN_ROW = 2
TIME_LIMIT_SECONDS = 15.0
SMALLEST_SIZE_ALLOWED = 60

OPCODE_ASK_CHALLENGE = 1
OPCODE_NEW_CHALLENGE = 2
OPCODE_SEND_DRAWING = 3
OPCODE_DRAWING_RESULT = 4
OPCODE_CAPTCHA_DONE = 5


def encode_message(messageDict):
    '''
    Convert a message dict into bytes ready to be handed to send_msg or send_encrypted_msg.
    :param messageDict: dict, one of the message shapes built by the functions below
    :return: bytes, UTF-8 encoded JSON
    '''
    ret = json.dumps(messageDict).encode()
    return ret

def decode_message(rawData):
    '''
    Convert received data back into a message dict. Accepts either bytes or an already decoded string,
    since the server queue delivers bytes while the client queue delivers strings.
    :param rawData: bytes or string, raw data pulled from a recvQ
    :return: dict, the decoded message
    '''
    textData = rawData.decode() if isinstance(rawData, bytes) else rawData
    ret = json.loads(textData)
    return ret

def make_ask_message():
    '''
    Build the message the client sends to ask the server for a new drawing challenge.
    :return: dict ready to be passed to encode_message
    '''
    ret = {"opcode": OPCODE_ASK_CHALLENGE}
    return ret

def make_challenge_message(challengeId, shapeName):
    '''
    Build the message sent to the client when a new drawing challenge is given.
    Only the shape name and public info are included, never the checking logic.
    :param challengeId: string, unique id for this challenge
    :param shapeName: string, the shape the client should draw
    :return: dict ready to be passed to encode_message
    '''
    ret = {
        "opcode": OPCODE_NEW_CHALLENGE,
        "challengeId": challengeId,
        "shapeName": shapeName,
        "canvasSize": CANVAS_SIZE,
        "timeLimitSeconds": TIME_LIMIT_SECONDS
    }
    return ret

def make_drawing_message(challengeId, pathPoints, timestamps):
    '''
    Build the message the client sends with the recorded drawing for checking.
    :param challengeId: string, the challenge id this drawing answers
    :param pathPoints: list of [x, y] pairs recorded while the user drew
    :param timestamps: list of floats, seconds since the challenge started for each point
    :return: dict ready to be passed to encode_message
    '''
    ret = {
        "opcode": OPCODE_SEND_DRAWING,
        "challengeId": challengeId,
        "pathPoints": pathPoints,
        "timestamps": timestamps
    }
    return ret

def make_result_message(success, reasonText):
    '''
    Build the message sent to the client after a submitted drawing has been checked.
    :param success: bool, whether the drawing matched the requested shape
    :param reasonText: string, a short explanation shown to the user
    :return: dict ready to be passed to encode_message
    '''
    ret = {"opcode": OPCODE_DRAWING_RESULT, "success": success, "reasonText": reasonText}
    return ret

def make_finished_message(success, reasonText):
    '''
    Build the final message sent to the client once the whole CAPTCHA is decided, either
    because the player reached the needed streak or missed too many times in a row.
    :param success: bool, True if the player passed the whole CAPTCHA, False if they failed it
    :param reasonText: string, short explanation
    :return: dict ready to be passed to encode_message
    '''
    ret = {"opcode": OPCODE_CAPTCHA_DONE, "success": success, "reasonText": reasonText}
    return ret

def read_drawing_message(messageData):
    '''
    Pull the challenge id, path points, and timestamps out of a decoded drawing message.
    :param messageData: dict, a decoded message with opcode OPCODE_SEND_DRAWING
    :return: tuple (challengeId, pathPoints as list of (x, y) tuples, timestamps as list of floats)
    '''
    challengeId = messageData["challengeId"]
    # turn the raw [x, y] pairs coming over the wire into tuples for the checker
    pathPoints = [(pointPair[0], pointPair[1]) for pointPair in messageData["pathPoints"]]
    timestamps = messageData["timestamps"]
    ret = (challengeId, pathPoints, timestamps)
    return ret

def read_challenge_message(messageData):
    '''
    Pull the challenge id, shape name, canvas size, and time limit out of a decoded new-challenge message.
    :param messageData: dict, a decoded message with opcode OPCODE_NEW_CHALLENGE
    :return: tuple (challengeId, shapeName, canvasSize, timeLimitSeconds)
    '''
    ret = (
        messageData["challengeId"],
        messageData["shapeName"],
        messageData["canvasSize"],
        messageData["timeLimitSeconds"]
    )
    return ret
