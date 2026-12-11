"""Local ENU medical-delivery trajectory, GNSS fusion and constant-velocity Kalman filter."""
import math
import numpy as np


def trajectory(t, seconds=60):
    """Reference pad-to-pad ground track, east 0 to 500 metres."""
    takeoff, approach = 0.1*seconds, 0.84*seconds
    if t < takeoff:
        return (0., 0., 20*t/takeoff, "takeoff")
    if t < approach:
        return (500*(t-takeoff)/(approach-takeoff), 0., 20., "cruise")
    return (500., 0., max(0., 20*(seconds-t)/(seconds-approach)), "delivery")


def fuse(gps, navic):
    pairs = [(p, s) for p,s in [(gps,3.),(navic,2.5)] if p is not None]
    if not pairs:
        return None, None
    precision = sum(1/s**2 for _,s in pairs)
    return sum(np.array(p)/s**2 for p,s in pairs)/precision, 1/precision


class PositionFilter:
    """2D constant-velocity filter; process noise models unmeasured acceleration."""
    def __init__(self):
        self.x, self.p, self.last = None, None, None

    def update(self, t, measurement, variance):
        if self.last is not None and t <= self.last:
            raise ValueError("Filter sample times must increase")
        if self.x is None:
            if measurement is None:
                return None
            self.x = np.r_[measurement, 0., 0.]
            self.p = np.diag([variance, variance, 100., 100.])
        else:
            dt = t-self.last
            f = np.eye(4)
            f[0,2] = f[1,3] = dt
            g = np.vstack((np.eye(2)*dt**2/2, np.eye(2)*dt))
            self.x = f @ self.x
            self.p = f @ self.p @ f.T + g @ g.T*2.0
            if measurement is not None:
                r = np.eye(2)*variance
                k = np.linalg.solve(self.p[:2,:2]+r, self.p[:2,:]).T
                self.x += k @ (measurement-self.x[:2])
                ikh = np.eye(4)
                ikh[:,:2] -= k
                self.p = ikh @ self.p @ ikh.T + k @ r @ k.T
        self.last = t
        return self.x[:2].copy()


def optional_pair(row, prefix):
    values = [row[prefix+"_e"], row[prefix+"_n"]]
    if all(v == "" for v in values):
        return None
    pair = np.array([float(v) for v in values])
    if not np.isfinite(pair).all():
        raise ValueError("Non-finite GNSS coordinate")
    return pair


def rms(errors):
    return round(math.sqrt(np.mean(np.square(errors))),4) if len(errors) else None
