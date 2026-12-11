"""Calibrated synthetic landing camera, image features and a small trained classifier."""
import numpy as np
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 240, 136
ROI = (61, 27, 180, 108)  # inclusive pixel bounds


def reference(seed):
    rng = np.random.default_rng(seed)
    noise = rng.integers(-4, 5, (HEIGHT, WIDTH), dtype=np.int16)
    rgb = np.array([46, 62, 66]) + noise[:, :, None]
    image = Image.fromarray(np.uint8(rgb))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle(ROI, radius=5, fill=(67, 79, 82), outline=(173, 194, 180), width=2)
    pen.ellipse((96, 44, 145, 93), outline=(174, 188, 173), width=2)
    for rect in [(110, 58, 113, 79), (129, 58, 132, 79), (111, 67, 131, 70)]:
        pen.rectangle(rect, fill=(191, 197, 177))
    for x in range(0, WIDTH, 26):
        pen.line((x, 122, x+12, 122), fill=(136, 144, 127), width=2)
    return image


def scene(base, t, obstructed, level, variant):
    image = base.copy()
    pen = ImageDraw.Draw(image)
    x = int(12 + (t*9) % 195)
    pen.rectangle((x, 114, x+9, 119), fill=(153, 146, 129))
    if obstructed:
        x = 80 + int((t*5+variant) % 60)
        y = 53 + int(variant % 13)
        pen.rectangle((x, y, x+16, y+11), fill=(204, 144, 73), outline=(224, 188, 121))
    if level:
        return Image.fromarray(np.uint8(np.clip(np.asarray(image, dtype=np.int16)+level, 0, 255)))
    return image


def features(a, b, adaptive=True):
    """Count changed pixels and measure the largest row span in the monitored region."""
    delta = a.astype(np.int16) - b.astype(np.int16)
    if adaptive:
        delta -= np.median(delta[:14], axis=(0, 1)).astype(np.int16)
    x1,y1,x2,y2 = ROI
    mask = np.max(np.abs(delta[y1:y2+1, x1:x2+1]), axis=2) > 26
    return np.array([mask.sum()/200, mask.sum(axis=1).max()/17]), mask


def box(mask):
    ys, xs = np.nonzero(mask)
    if not xs.size:
        return None
    return [int(xs.min())+ROI[0], int(ys.min())+ROI[1],
            int(xs.max())+ROI[0], int(ys.max())+ROI[1]]


class AreaModel:
    """Two-feature logistic regression trained only on generated calibration scenes."""
    def __init__(self):
        rows, labels = [], []
        for seed in range(100, 108):
            base = reference(seed)
            for level in (-32, -10, 0, 16, 35):
                for occupied in (False, True):
                    frame = scene(base, 3.5, occupied, level, seed)
                    feat, _ = features(np.asarray(frame), np.asarray(base))
                    rows.append([1, *feat])
                    labels.append(int(occupied))
        x, y = np.array(rows), np.array(labels)
        self.weights = np.zeros(3)
        for _ in range(380):
            p = 1/(1+np.exp(-np.clip(x @ self.weights, -40, 40)))
            self.weights -= 0.35 * (x.T @ (p-y)/len(y) + 0.002*self.weights*[0,1,1])

    def detect(self, image, base):
        feat, mask = features(image, base)
        score = float(1/(1+np.exp(-np.clip(np.r_[1,feat] @ self.weights, -40, 40))))
        crude, _ = features(image, base, adaptive=False)
        return ("blocked" if score >= 0.5 else "clear", round(score, 5),
                box(mask) if score >= 0.5 else None, "blocked" if crude[0] >= 0.4 else "clear")
