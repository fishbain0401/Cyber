#Idan and Itamar

import random
import threading
import time
import json
import urllib.request
import urllib.error

import pygame

# Window settings
WIDTH = 800
HEIGHT = 600
FPS = 60
BACKGROUND_COLOR = (20, 20, 30)

# Ball settings
RADIUS = 25
MIN_MOVES = 10
MAX_MOVES = 20
MIN_DELAY = 0.2
MAX_DELAY = 1.0

# Lock that keeps prints from different threads from mixing together
PRINT_LOCK = threading.Lock()

class ActiveCounter:
    '''
    Thread safe counter of the balls that are still moving
    '''

    def __init__(self):
        '''
        Create a counter that starts at zero
        '''
        # Start with no active balls
        self._count = 0
        self._lock = threading.Lock()

    def inc(self):
        '''
        Add one ball
        '''
        # Change the value under the lock
        with self._lock:
            self._count += 1

    def dec(self):
        '''
        Remove one ball
        '''
        # Change the value under the lock
        with self._lock:
            self._count -= 1

    def get(self):
        '''
        Read the current number of active balls
        :return: the number of active balls
        '''
        # Read the value under the lock
        with self._lock:
            count = self._count
        return count

class Ball(threading.Thread):
    '''
    A ball that teleports randomly in its own thread
    '''

    def __init__(self, bounds, counter):
        '''
        Create a ball with a random color, size, position and number of teleports
        :param bounds: (width, height) of the area the ball must stay in
        :param counter: the ActiveCounter shared by all the balls
        '''
        super().__init__()
        # Save the shared objects
        self._width, self._height = bounds
        self._counter = counter
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

        # Choose the random properties of the ball
        self._radius = RADIUS
        self._color = (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))
        self._moves_left = random.randint(MIN_MOVES, MAX_MOVES)
        self._delay = random.uniform(MIN_DELAY, MAX_DELAY)

        # Choose a start position that is fully inside the window
        self._x = random.randint(self._radius, self._width - self._radius)
        self._y = random.randint(self._radius, self._height - self._radius)

        # The ball is visible until its thread finishes
        self._active = True

        # Count the ball as active from the moment it exists
        self._counter.inc()

    def run(self):
        '''
        Thread body - teleport the ball until its moves are over or it is stopped
        '''
        # Announce the start of the thread
        log(f'[{self.name} | id {self.ident}] Ball created, moves to do: {self._moves_left}')

        # Teleport the ball again and again
        while self._moves_left > 0 and not self._stop_event.is_set():
            self.teleport()
            time.sleep(self._delay)

        # Hide the ball, update the counter and announce the end of the thread
        self.deactivate()
        self._counter.dec()
        log(f'[{self.name} | id {self.ident}] Ball finished')

    def teleport(self):
        '''
        Move the ball to a new random place that is fully inside the window
        '''
        with self._lock:
            # Choose a new position without leaving the window
            self._x = random.randint(self._radius, self._width - self._radius)
            self._y = random.randint(self._radius, self._height - self._radius)

            # Count the move
            self._moves_left -= 1

    def deactivate(self):
        '''
        Make the ball disappear from the screen
        '''
        # Change the flag under the lock
        with self._lock:
            self._active = False

    def stop(self):
        '''
        Ask the ball to stop moving as soon as possible
        '''
        # Wake the thread loop so it can finish
        self._stop_event.set()

    def snapshot(self):
        '''
        Get everything needed to draw the ball in one consistent read
        :return: tuple of (x, y, radius, color, active)
        '''
        # Read all values together so the draw never sees half a move
        with self._lock:
            data = (self._x, self._y, self._radius, self._color, self._active)
        return data

    def set_color(self, color):
        '''
        Change the color of the ball
        :param color: new (r, g, b) color
        '''
        # Change the color under the lock
        with self._lock:
            self._color = color

    def set_delay(self, delay):
        '''
        Change the pause between moves, a smaller delay means a faster ball
        :param delay: new delay in seconds
        '''
        # Change the delay under the lock
        with self._lock:
            self._delay = delay

def log(message):
    '''
    Print a message from any thread
    :param message: the text to print
    '''
    # Only one thread may print at a time
    with PRINT_LOCK:
        print(message)

def read_ball_count():
    '''
    Ask the user how many balls to run
    :return: a positive number of balls
    '''
    count = 0

    # Ask again until the user gives a valid number
    while count <= 0:
        text = input('How many balls do you want? ')
        if text.isdigit() and int(text) > 0:
            count = int(text)
        else:
            print('Please enter a positive whole number')
    return count

def create_balls(amount, counter):
    '''
    Create the balls without starting them
    :param amount: how many balls to create
    :param counter: the ActiveCounter shared by all the balls
    :return: list of Ball objects
    '''
    # Build one ball for each requested place
    balls = [Ball((WIDTH, HEIGHT), counter) for _ in range(amount)]
    return balls

def draw_balls(screen, balls):
    '''
    Draw the background and all the active balls
    :param screen: the pygame surface to draw on
    :param balls: list of Ball objects
    '''
    # Clear the previous frame
    screen.fill(BACKGROUND_COLOR)

    # Draw only the balls that are still active
    for ball in balls:
        x, y, radius, color, active = ball.snapshot()
        if active:
            pygame.draw.circle(screen, color, (x, y), radius)

    # Show the finished frame
    pygame.display.flip()

def ai_analyze_colors(balls):
    '''
     Agent role: Receive the list of balls, extract their colors, and analyze them via Ollama without external libraries
    :param balls: List of all active balls
    :return: void
    '''
    log("[AI Agent] Analyzing ball colors...")

    # Extract RGB values from all balls
    colors_list = []
    for ball in balls:
        _, _, _, color, _ = ball.snapshot()
        colors_list.append(str(color))

    # Build the prompt for the LLM
    prompt = (
        f"You are a vision assistant. I have generated a few random colored balls on a screen.\n"
        f"Here is the list of their RGB values: {', '.join(colors_list)}.\n"
        f"Please provide a short summary: How many colors/balls are there in total? "
        f"Briefly describe the dominant tones (e.g., mostly bright, mostly reddish, very diverse, etc.). "
        f"Keep your response to the point."
    )

    # Standard local Ollama API endpoint
    url = "http://localhost:11434/api/generate"
    data = {
        "model": "llama3",
        "prompt": prompt,
        "stream": False  # Request the full response at once instead of streaming
    }

    try:
        # Encode data to JSON and bytes format
        encoded_data = json.dumps(data).encode('utf-8')

        # Create HTTP request
        req = urllib.request.Request(
            url,
            data=encoded_data,
            headers={'Content-Type': 'application/json'}
        )

        # Send request and receive response from Ollama
        with urllib.request.urlopen(req) as response:
            res_body = response.read().decode('utf-8')
            res_json = json.loads(res_body)
            ai_response = res_json.get("response", "")

            # Print the AI response safely using the print lock
            log(f"\n=== AI Agent Report ===\n{ai_response}\n=======================\n")

    except urllib.error.URLError as e:
        log(f"[AI Agent Error] Could not connect to Ollama server: {e}")
    except Exception as e:
        log(f"[AI Agent Error] An error occurred: {e}")

def run_app(amount):
    '''
    Run the whole application until the last ball finishes or the window is closed
    :param amount: how many balls to run
    '''
    # Prepare pygame and the window
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Ball')
    clock = pygame.time.Clock()

    # Create the balls and start all the threads
    counter = ActiveCounter()
    balls = create_balls(amount, counter)

    for ball in balls:
        ball.start()

    running = True
    last_active = None
    ai_triggered = False  # Flag to ensure the AI runs only once when finished

    # Main loop - handle events, draw and report the active balls
    while running:
        # Close the window when the user asks
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Draw the current state of all the balls
        draw_balls(screen, balls)

        # Print the number of active balls only when it changes
        active = counter.get()
        if active != last_active:
            log(f'Active balls: {active}')
            last_active = active

        # Close the application after the last ball finished
        if active == 0:
            if not ai_triggered:
                ai_triggered = True
                # Trigger the AI analysis only when active balls reach 0
                ai_analyze_colors(balls)
            running = False

        # Keep a steady frame rate
        clock.tick(FPS)

    # Stop the threads that are still alive and wait for all of them
    for ball in balls:
        ball.stop()
    for ball in balls:
        ball.join()

    # Close pygame
    pygame.quit()

def main():
    '''
    Program entry point
    '''
    # Get the amount of balls from the user and run
    amount = read_ball_count()
    run_app(amount)


if __name__ == '__main__':
    main()