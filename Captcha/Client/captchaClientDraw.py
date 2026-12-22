import pygame

from Captcha.Client import captchaClientState

SCREEN_SIZE = 700
BACKGROUND_COLOR = (24, 24, 32)
CANVAS_COLOR = (245, 245, 250)
CANVAS_BORDER_COLOR = (90, 90, 110)
LINE_COLOR = (40, 90, 220)
TEXT_COLOR = (230, 230, 235)
SUCCESS_COLOR = (60, 200, 100)
FAILURE_COLOR = (220, 70, 70)


def get_canvas_rect():
    '''
    Work out the on-screen rectangle of the square drawing canvas, centered in the window.
    :return: pygame.Rect, the canvas area in screen coordinates
    '''
    canvasSize = captchaClientState.canvasSize
    topLeftX = (SCREEN_SIZE - canvasSize) // 2
    topLeftY = (SCREEN_SIZE - canvasSize) // 2 + 40
    ret = pygame.Rect(topLeftX, topLeftY, canvasSize, canvasSize)
    return ret

def to_canvas_point(screenX, screenY):
    '''
    Turn a screen mouse position into a position relative to the canvas top-left corner.
    :param screenX: int, mouse x position in screen coordinates
    :param screenY: int, mouse y position in screen coordinates
    :return: tuple (localX, localY) as floats
    '''
    canvasRect = get_canvas_rect()
    ret = (float(screenX - canvasRect.left), float(screenY - canvasRect.top))
    return ret

def draw_connecting_screen(screen, font):
    '''
    Show the initial connecting-to-server screen.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used for the message
    :return: None
    '''
    screen.fill(BACKGROUND_COLOR)
    messageSurface = font.render("Connecting to server...", True, TEXT_COLOR)
    screen.blit(messageSurface, messageSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2)))

def draw_drawing_screen(screen, font):
    '''
    Show the active challenge: the prompt, the canvas, the countdown, and the stroke so far.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used for text
    :return: None
    '''
    screen.fill(BACKGROUND_COLOR)
    # show what shape the player needs to draw
    promptSurface = font.render(f"Draw a: {captchaClientState.shapeName}", True, TEXT_COLOR)
    screen.blit(promptSurface, promptSurface.get_rect(center=(SCREEN_SIZE // 2, 25)))
    # draw the canvas background and border
    canvasRect = get_canvas_rect()
    pygame.draw.rect(screen, CANVAS_COLOR, canvasRect)
    pygame.draw.rect(screen, CANVAS_BORDER_COLOR, canvasRect, 3)
    # draw the stroke recorded so far, turning local canvas points back into screen space
    if len(captchaClientState.pathPoints) >= 2:
        screenPoints = [
            (canvasRect.left + point[0], canvasRect.top + point[1]) for point in captchaClientState.pathPoints
        ]
        pygame.draw.lines(screen, LINE_COLOR, False, screenPoints, 4)
    # show the countdown so the player knows how much time is left
    timeLeft = captchaClientState.get_time_left()
    timerSurface = font.render(f"Time left: {timeLeft:.1f}s", True, TEXT_COLOR)
    screen.blit(timerSurface, timerSurface.get_rect(center=(SCREEN_SIZE // 2, canvasRect.bottom + 30)))

def draw_waiting_result_screen(screen, font):
    '''
    Show a short waiting message while the server checks the submitted drawing.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used for the message
    :return: None
    '''
    screen.fill(BACKGROUND_COLOR)
    messageSurface = font.render("Checking your drawing...", True, TEXT_COLOR)
    screen.blit(messageSurface, messageSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2)))

def draw_result_screen(screen, font):
    '''
    Show the server's answer and instructions to continue.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used for text
    :return: None
    '''
    screen.fill(BACKGROUND_COLOR)
    resultColor = SUCCESS_COLOR if captchaClientState.resultSuccess else FAILURE_COLOR
    headline = "Correct!" if captchaClientState.resultSuccess else "Not quite"
    headlineSurface = font.render(headline, True, resultColor)
    screen.blit(headlineSurface, headlineSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 - 30)))
    reasonSurface = font.render(captchaClientState.resultReasonText, True, TEXT_COLOR)
    screen.blit(reasonSurface, reasonSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 + 10)))
    continueSurface = font.render("Press SPACE to continue", True, TEXT_COLOR)
    screen.blit(continueSurface, continueSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 + 60)))
    # show the current streak so the player understands how close they are to passing or failing
    streakText = f"Correct streak: {captchaClientState.successStreak}/3   Mistake streak: {captchaClientState.failureStreak}/2"
    streakSurface = font.render(streakText, True, TEXT_COLOR)
    screen.blit(streakSurface, streakSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 + 100)))

def draw_captcha_passed_screen(screen, font):
    '''
    Show the final success screen once the player reached the needed correct streak.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used for text
    :return: None
    '''
    screen.fill(BACKGROUND_COLOR)
    headlineSurface = font.render("CAPTCHA passed!", True, SUCCESS_COLOR)
    screen.blit(headlineSurface, headlineSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 - 20)))
    reasonSurface = font.render(captchaClientState.resultReasonText, True, TEXT_COLOR)
    screen.blit(reasonSurface, reasonSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 + 20)))

def draw_captcha_failed_screen(screen, font):
    '''
    Show the final failure screen once the player made too many mistakes in a row.
    :param screen: pygame.Surface, the main display surface
    :param font: pygame.font.Font, font used for text
    :return: None
    '''
    screen.fill(BACKGROUND_COLOR)
    headlineSurface = font.render("CAPTCHA failed", True, FAILURE_COLOR)
    screen.blit(headlineSurface, headlineSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 - 20)))
    reasonSurface = font.render(captchaClientState.resultReasonText, True, TEXT_COLOR)
    screen.blit(reasonSurface, reasonSurface.get_rect(center=(SCREEN_SIZE // 2, SCREEN_SIZE // 2 + 20)))
