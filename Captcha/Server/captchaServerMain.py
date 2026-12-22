import queue

from Captcha.Server.serverComm import ServerComm
from Captcha.Shared.captchaProtocol import (
    OPCODE_ASK_CHALLENGE, OPCODE_SEND_DRAWING,
    encode_message, decode_message,
    make_challenge_message, make_result_message, make_finished_message,
    read_drawing_message
)
from Captcha.Server.captchaServerLogic import start_challenge, check_answer, check_if_done


def send_new_challenge(comm, sessions, addr):
    '''
    Handle an incoming ASK_CHALLENGE message: send a new challenge, unless the CAPTCHA has
    already been decided for this connection.
    :param comm: ServerComm, used to send the reply
    :param sessions: dict, addr tuple -> session info dict, changed in place
    :param addr: tuple, the address that asked for a challenge
    :return: None
    '''
    newChallenge = start_challenge(sessions, addr)
    if newChallenge is not None:
        replyMessage = make_challenge_message(newChallenge["challengeId"], newChallenge["shapeName"])
        comm.send_encrypted_msg(addr, encode_message(replyMessage))

def check_submitted_drawing(comm, sessions, addr, messageData):
    '''
    Handle an incoming SEND_DRAWING message: check it, send the result, then send a final
    CAPTCHA_DONE message if this drawing decided the whole CAPTCHA.
    :param comm: ServerComm, used to send the reply
    :param sessions: dict, addr tuple -> session info dict, changed in place
    :param addr: tuple, the address that sent the drawing
    :param messageData: dict, the decoded drawing message
    :return: None
    '''
    challengeId, pathPoints, timestamps = read_drawing_message(messageData)
    isCorrect, reasonText = check_answer(sessions, addr, challengeId, pathPoints, timestamps)
    comm.send_encrypted_msg(addr, encode_message(make_result_message(isCorrect, reasonText)))
    # check whether this one drawing was enough to decide the whole CAPTCHA
    isDone, didPass = check_if_done(sessions, addr)
    if isDone:
        finalReasonText = "Three correct drawings in a row" if didPass else "Two wrong drawings in a row"
        comm.send_encrypted_msg(addr, encode_message(make_finished_message(didPass, finalReasonText)))

def run_server(port):
    '''
    Start the CAPTCHA server: opens ServerComm on the given port and handles incoming messages.
    :param port: int, the TCP port to listen on
    :return: None
    '''
    recvQ = queue.Queue()
    comm = ServerComm(port, recvQ)
    sessions = {}
    while True:
        # blocks until ServerComm's background thread delivers a decrypted message
        addr, rawData = recvQ.get()
        messageData = decode_message(rawData)
        if messageData["opcode"] == OPCODE_ASK_CHALLENGE:
            send_new_challenge(comm, sessions, addr)
        elif messageData["opcode"] == OPCODE_SEND_DRAWING:
            check_submitted_drawing(comm, sessions, addr, messageData)


if __name__ == "__main__":
    run_server(5555)
