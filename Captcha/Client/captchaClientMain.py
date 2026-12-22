import queue
import time

import pygame

from Captcha.Client.clientComm import ClientComm
from Captcha.Client import captchaClientState
from Captcha.Client import captchaClientDraw
from Captcha.Shared.captchaProtocol import (
    OPCODE_NEW_CHALLENGE, OPCODE_DRAWING_RESULT, OPCODE_CAPTCHA_DONE,
    encode_message, decode_message,
    make_ask_message, make_drawing_message,
    read_challenge_message
)

SERVER_IP = "127.0.0.1"
SERVER_PORT = 5555


def read_message(comm, messageData):
    '''
    Apply one decoded message from the server to the client state.
    :param comm: ClientComm, kept in case a future opcode needs to answer right away
    :param messageData: dict, the decoded message
    :return: None
    '''
    opcode = messageData["opcode"]
    if opcode == OPCODE_NEW_CHALLENGE:
        challengeId, shapeName, canvasSize, timeLimitSeconds = read_challenge_message(messageData)
        captchaClientState.start_new_challenge(challengeId, shapeName, canvasSize, timeLimitSeconds)
    elif opcode == OPCODE_DRAWING_RESULT:
        captchaClientState.set_result(messageData["success"], messageData["reasonText"])
    elif opcode == OPCODE_CAPTCHA_DONE:
        captchaClientState.set_finished(messageData["success"], messageData["reasonText"])

def read_all_messages(comm, recvQ):
    '''
    Read every message currently waiting in the receive queue without blocking the render loop.
    :param comm: ClientComm, passed through to the message reader
    :param recvQ: queue.Queue, filled by ClientComm's background thread
    :return: None
    '''
    keepReading = True
    while keepReading:
        try:
            rawData = recvQ.get_nowait()
            read_message(comm, decode_message(rawData))
        except queue.Empty:
            keepReading = False

def handle_mouse_down(comm, mousePosition):
    '''
    Start recording a stroke if the click landed inside the canvas while a challenge is active.
    :param comm: ClientComm, unused here but kept for symmetry with the other handlers
    :param mousePosition: tuple (x, y), screen coordinates of the click
    :return: None
    '''
    if captchaClientState.currentState == captchaClientState.STATE_DRAWING:
        canvasRect = captchaClientDraw.get_canvas_rect()
        if canvasRect.collidepoint(mousePosition):
            captchaClientState.start_drawing()

def handle_mouse_motion(mousePosition):
    '''
    Record a point of the stroke if the mouse is currently drawing, clamped to the canvas.
    :param mousePosition: tuple (x, y), screen coordinates of the mouse
    :return: None
    '''
    if captchaClientState.isMouseDrawing:
        canvasRect = captchaClientDraw.get_canvas_rect()
        clampedX = min(max(mousePosition[0], canvasRect.left), canvasRect.right)
        clampedY = min(max(mousePosition[1], canvasRect.top), canvasRect.bottom)
        localX, localY = captchaClientDraw.to_canvas_point(clampedX, clampedY)
        captchaClientState.add_point(localX, localY)

def handle_mouse_up(comm):
    '''
    Finish the stroke and send the recorded drawing to the server to be checked.
    :param comm: ClientComm, used to send the drawing
    :return: None
    '''
    if captchaClientState.isMouseDrawing:
        captchaClientState.stop_drawing()
        drawingMessage = make_drawing_message(
            captchaClientState.challengeId,
            captchaClientState.pathPoints,
            captchaClientState.pointTimestamps
        )
        comm.send_encrypted_msg(encode_message(drawingMessage))

def handle_key_down(comm, key):
    '''
    Handle keyboard input, right now just SPACE to ask for the next challenge after a result.
    :param comm: ClientComm, used to send the next challenge request
    :param key: int, the pygame key constant that was pressed
    :return: None
    '''
    isContinueKey = key == pygame.K_SPACE
    isOnResultScreen = captchaClientState.currentState == captchaClientState.STATE_SHOWING_RESULT
    if isContinueKey and isOnResultScreen:
        captchaClientState.ask_next_challenge()
        comm.send_encrypted_msg(encode_message(make_ask_message()))

def draw_screen(screen, font):
    '''
    Draw whichever screen matches the current client state.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used across all screens
    :return: None
    '''
    state = captchaClientState.currentState
    if state == captchaClientState.STATE_CONNECTING or state == captchaClientState.STATE_WAITING_CHALLENGE:
        captchaClientDraw.draw_connecting_screen(screen, font)
    elif state == captchaClientState.STATE_DRAWING:
        captchaClientDraw.draw_drawing_screen(screen, font)
    elif state == captchaClientState.STATE_WAITING_RESULT:
        captchaClientDraw.draw_waiting_result_screen(screen, font)
    elif state == captchaClientState.STATE_SHOWING_RESULT:
        captchaClientDraw.draw_result_screen(screen, font)
    elif state == captchaClientState.STATE_CAPTCHA_PASSED:
        captchaClientDraw.draw_captcha_passed_screen(screen, font)
    elif state == captchaClientState.STATE_CAPTCHA_FAILED:
        captchaClientDraw.draw_captcha_failed_screen(screen, font)

def run_client():
    '''
    Set up pygame and the network connection, then run the main event and drawing loop.
    :return: None
    '''
    pygame.init()
    screen = pygame.display.set_mode((captchaClientDraw.SCREEN_SIZE, captchaClientDraw.SCREEN_SIZE))
    pygame.display.set_caption("Drawing CAPTCHA")
    font = pygame.font.SysFont(None, 32)
    clock = pygame.time.Clock()

    recvQ = queue.Queue()
    comm = ClientComm(SERVER_IP, SERVER_PORT, recvQ)

    hasAskedFirstChallenge = False
    isRunning = True
    while isRunning:
        # once the RSA handshake finishes, ask for the first challenge exactly once
        if comm.is_connected and not hasAskedFirstChallenge:
            comm.send_encrypted_msg(encode_message(make_ask_message()))
            hasAskedFirstChallenge = True

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                isRunning = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                handle_mouse_down(comm, event.pos)
            elif event.type == pygame.MOUSEMOTION:
                handle_mouse_motion(event.pos)
            elif event.type == pygame.MOUSEBUTTONUP:
                handle_mouse_up(comm)
            elif event.type == pygame.KEYDOWN:
                handle_key_down(comm, event.key)

        read_all_messages(comm, recvQ)
        draw_screen(screen, font)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    run_client()
