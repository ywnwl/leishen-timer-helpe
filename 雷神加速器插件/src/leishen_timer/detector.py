from PIL import Image


ButtonMatch = tuple[int, int]


def find_pause_button(image: Image.Image) -> ButtonMatch | None:
    rgb = image.convert("RGB")
    width, height = rgb.size
    x_start = int(width * 0.62)
    x_end = width
    y_start = 0
    y_end = int(height * 0.18)

    pixels = rgb.load()
    xs: list[int] = []
    ys: list[int] = []

    for y in range(y_start, y_end):
        for x in range(x_start, x_end):
            r, g, b = pixels[x, y]
            if r >= 180 and g <= 90 and b <= 95 and (r - max(g, b)) >= 80:
                xs.append(x)
                ys.append(y)

    if not xs:
        return None

    left, right = min(xs), max(xs)
    top, bottom = min(ys), max(ys)
    match_width = right - left + 1
    match_height = bottom - top + 1

    if match_width < 40 or match_width > 180:
        return None
    if match_height < 18 or match_height > 70:
        return None

    return ((left + right) // 2, (top + bottom) // 2)
