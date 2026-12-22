import math


def get_distance(firstPoint, secondPoint):
    '''
    Get the straight-line distance between two (x, y) points.
    Written by hand instead of using math.dist, which needs Python 3.8 or newer.
    :param firstPoint: (x, y) tuple
    :param secondPoint: (x, y) tuple
    :return: float, the distance between the two points
    '''
    deltaX = firstPoint[0] - secondPoint[0]
    deltaY = firstPoint[1] - secondPoint[1]
    ret = math.sqrt(deltaX * deltaX + deltaY * deltaY)
    return ret

def spread_points(pathPoints, pointCount):
    '''
    Spread a path out into a fixed number of points, evenly spaced along its length.
    This removes the effect of drawing speed (dense points where the mouse moved slowly).
    :param pathPoints: list of (x, y) tuples, the raw recorded mouse path
    :param pointCount: number of evenly spaced points to produce
    :return: list of (x, y) tuples of length pointCount
    '''
    # add up the distance walked at each original point
    totalsSoFar = [0.0]
    for index in range(1, len(pathPoints)):
        previousPoint = pathPoints[index - 1]
        currentPoint = pathPoints[index]
        stepLength = get_distance(previousPoint, currentPoint)
        totalsSoFar.append(totalsSoFar[-1] + stepLength)
    fullLength = totalsSoFar[-1]
    # guard against a path with zero length
    ret = [pathPoints[0]] * pointCount
    if fullLength > 0:
        # walk along the target positions and interpolate between the original points
        spreadPoints = []
        for pointIndex in range(pointCount):
            targetLength = fullLength * pointIndex / (pointCount - 1)
            # find the part of the original path that contains this target length
            partIndex = 0
            while partIndex < len(totalsSoFar) - 1 and totalsSoFar[partIndex + 1] < targetLength:
                partIndex += 1
            partStart = totalsSoFar[partIndex]
            partEnd = totalsSoFar[min(partIndex + 1, len(totalsSoFar) - 1)]
            partLength = partEnd - partStart
            # how far along this part the target point sits, guarding divide by zero
            fraction = 0.0 if partLength == 0 else (targetLength - partStart) / partLength
            startPoint = pathPoints[partIndex]
            endPoint = pathPoints[min(partIndex + 1, len(pathPoints) - 1)]
            newX = startPoint[0] + (endPoint[0] - startPoint[0]) * fraction
            newY = startPoint[1] + (endPoint[1] - startPoint[1]) * fraction
            spreadPoints.append((newX, newY))
        ret = spreadPoints
    return ret

def get_radius_list(points):
    '''
    Get the distance of every point from the center of all the points.
    :param points: list of (x, y) tuples, evenly spaced along the path
    :return: list of floats, the distance from center for each point
    '''
    # center is the average position of all the points
    centerX = sum(point[0] for point in points) / len(points)
    centerY = sum(point[1] for point in points) / len(points)
    # distance from center for every point
    ret = [get_distance(point, (centerX, centerY)) for point in points]
    return ret

def smooth_list(values, windowSize):
    '''
    Average out a list of numbers a little to reduce hand-jitter noise.
    :param values: list of floats to smooth
    :param windowSize: how many neighbors to average on each side
    :return: list of floats, smoothed values, same length as input
    '''
    smoothed = []
    for index in range(len(values)):
        # average a window around this index, clamped to the list bounds
        windowStart = max(0, index - windowSize)
        windowEnd = min(len(values), index + windowSize + 1)
        windowSlice = values[windowStart:windowEnd]
        smoothed.append(sum(windowSlice) / len(windowSlice))
    ret = smoothed
    return ret

def find_bumps(values, minHeight, windowSize, wantHigh):
    '''
    Find the high points (or low points) in a list of numbers that loops back to itself,
    then merge points that sit close together into a single bump, since a smoothed corner
    spans several samples.
    :param values: list of floats, treated as one closed loop (first and last are neighbors)
    :param minHeight: how much taller (or shorter) than its surroundings a point must be to count
    :param windowSize: how many neighbors on each side count as "nearby"
    :param wantHigh: True to look for high points, False to look for low points
    :return: list of indices, one per found bump
    '''
    pointCount = len(values)
    foundIndexes = []
    # a point counts if it is the best value in its own nearby window, by enough of a margin
    for index in range(pointCount):
        nearbyValues = [values[(index + offset) % pointCount] for offset in range(-windowSize, windowSize + 1)]
        currentValue = values[index]
        if wantHigh:
            isGoodEnough = currentValue == max(nearbyValues) and currentValue - min(nearbyValues) > minHeight
        else:
            isGoodEnough = currentValue == min(nearbyValues) and max(nearbyValues) - currentValue > minHeight
        if isGoodEnough:
            foundIndexes.append(index)
    # merge found points that are close together into one bump
    mergedGroups = []
    for foundIndex in foundIndexes:
        # start a new group unless this point is close to the previous one
        if mergedGroups and foundIndex - mergedGroups[-1][-1] <= windowSize:
            mergedGroups[-1].append(foundIndex)
        else:
            mergedGroups.append([foundIndex])
    # a group at the start and a group at the end might actually be one bump that wraps around
    if len(mergedGroups) > 1 and (mergedGroups[0][0] + pointCount - mergedGroups[-1][-1]) <= windowSize:
        mergedGroups[0] = mergedGroups[-1] + mergedGroups[0]
        mergedGroups.pop()
    ret = [group[0] for group in mergedGroups]
    return ret

def count_bumps_and_dips(values, minHeight):
    '''
    Count the high points and low points in a list of numbers that loops back to itself.
    :param values: list of floats, treated as one closed loop (first and last are neighbors)
    :param minHeight: how much taller or shorter than its surroundings a point must be to count
    :return: tuple (bumpCount, dipCount)
    '''
    # a window of 3 samples on each side is wide enough to span one smoothed corner
    highIndexes = find_bumps(values, minHeight, 3, True)
    lowIndexes = find_bumps(values, minHeight, 3, False)
    ret = (len(highIndexes), len(lowIndexes))
    return ret

def get_shape_info(pathPoints):
    '''
    Turn a raw drawn path into a small set of numbers used to guess which shape it is.
    The path is closed by hand, adding the starting point to the end before checking it,
    so the user does not need to return to the exact pixel where they started drawing.
    :param pathPoints: list of (x, y) tuples, the raw recorded mouse path
    :return: dict with keys "sizeChange", "bumpCount", "dipCount"
    '''
    # close the loop by hand so the shape is always treated as complete, no matter where drawing ended
    closedPoints = list(pathPoints) + [pathPoints[0]]
    # spread the path into a fixed number of points so the result does not depend on drawing speed
    evenPoints = spread_points(closedPoints, 64)
    # turn the positions into a distance-from-center list
    radiusList = get_radius_list(evenPoints)
    # smooth the list to remove small hand-jitter before looking for bumps
    smoothRadiusList = smooth_list(radiusList, 2)
    # how much the radius changes tells a circle (low) apart from anything with corners (high)
    averageRadius = sum(smoothRadiusList) / len(smoothRadiusList)
    sizeChange = (max(smoothRadiusList) - min(smoothRadiusList)) / averageRadius if averageRadius > 0 else 0
    # how tall a bump needs to be scales with the drawing size so it works at any scale
    minBumpHeight = averageRadius * 0.08
    bumpCount, dipCount = count_bumps_and_dips(smoothRadiusList, minBumpHeight)
    ret = {"sizeChange": sizeChange, "bumpCount": bumpCount, "dipCount": dipCount}
    return ret

def guess_shape(pathPoints):
    '''
    Guess which of the four known shapes a raw drawn path is, or "unknown".
    The circle check is on purpose forgiving, since a hand-drawn circle is never perfectly round.
    :param pathPoints: list of (x, y) tuples, the raw recorded mouse path
    :return: string, one of "circle", "triangle", "square", "star", "unknown"
    '''
    info = get_shape_info(pathPoints)
    # a small size change with few real corners means a roughly round shape, so a circle
    ret = "unknown"
    if info["sizeChange"] < 0.40 and info["bumpCount"] <= 3:
        ret = "circle"
    # a star switches between outward points and inward notches, so five bumps and five dips
    elif info["bumpCount"] == 5 and info["dipCount"] == 5:
        ret = "star"
    # a triangle has three outward corners
    elif info["bumpCount"] == 3:
        ret = "triangle"
    # a square has four outward corners
    elif info["bumpCount"] == 4:
        ret = "square"
    return ret

def check_drawing(pathPoints, wantedShape, smallestSize, timeLimit, timestamps):
    '''
    Decide whether a recorded drawing matches the requested shape and looks human-drawn.
    :param pathPoints: list of (x, y) tuples, the raw recorded mouse path
    :param wantedShape: string, the shape name the server asked the user to draw
    :param smallestSize: smallest width or height in pixels allowed, blocks trivial clicks or tiny scribbles
    :param timeLimit: longest allowed time between the first and last recorded point
    :param timestamps: list of floats, seconds since the challenge started for each point in pathPoints
    :return: tuple (isCorrect as bool, reasonText as string) explaining the outcome either way
    '''
    ret = (False, "Not enough points were recorded")
    # too few points to say anything meaningful
    if len(pathPoints) >= 8:
        # too small to be a real, deliberate drawing
        widthSpan = max(point[0] for point in pathPoints) - min(point[0] for point in pathPoints)
        heightSpan = max(point[1] for point in pathPoints) - min(point[1] for point in pathPoints)
        # took an unrealistic amount of time, too short or too long
        timeTaken = timestamps[-1] - timestamps[0]
        isBigEnough = widthSpan >= smallestSize and heightSpan >= smallestSize
        if not isBigEnough:
            ret = (False, "The drawing was too small")
        elif timeTaken <= 0.15:
            ret = (False, "The drawing was drawn too quickly to be plausible")
        elif timeTaken > timeLimit:
            ret = (False, "The drawing took too long")
        else:
            # the real check: does the guess match what was requested
            guessedShape = guess_shape(pathPoints)
            if guessedShape == wantedShape:
                ret = (True, "Shape matched")
            else:
                ret = (False, f"Expected {wantedShape} but got {guessedShape}")
    return ret
