import random
import time
import uuid


SHAPE_BANK = ["circle", "square", "triangle", "star"]


def make_challenge(lastShape):
    '''
    Create a new random drawing challenge to be stored server-side for one session.
    Avoids repeating the same shape twice in a row so it feels more random.
    :param lastShape: string or None, the shape used in the previous challenge for this connection
    :return: dict with keys challengeId, shapeName, madeAtTimestamp, endsAtTimestamp, used
    '''
    # build the pool of shapes to pick from, skipping the last one when possible
    choices = [shapeName for shapeName in SHAPE_BANK if shapeName != lastShape]
    chosenShape = random.choice(choices)
    madeAtTimestamp = time.time()
    ret = {
        "challengeId": uuid.uuid4().hex,
        "shapeName": chosenShape,
        "madeAtTimestamp": madeAtTimestamp,
        "endsAtTimestamp": madeAtTimestamp + 15.0,
        "used": False
    }
    return ret
