from typing import List, Tuple

def route_pipe(start: Tuple[int, int], end: Tuple[int, int]) -> List[Tuple[int, int]]:
    # Simplified A* routing
    path = [start]
    x, y = start
    x_end, y_end = end
    while (x, y) != (x_end, y_end):
        if x < x_end: x += 1
        elif x > x_end: x -= 1
        elif y < y_end: y += 1
        elif y > y_end: y -= 1
        path.append((x, y))
    return path

def route_duct(start: Tuple[int, int], end: Tuple[int, int]) -> List[Tuple[int, int]]:
    return route_pipe(start, end)
