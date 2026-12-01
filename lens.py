"""Lens model shared by calibration, correction and horizon measurement.

Model (OpenCV fisheye / Kannala-Brandt): r = f * (th + k1*th^3 + k2*th^5),
th = angle from the optical axis, r = pixel radius from the image centre.
A perfect rectilinear lens is r = f*tan(th), i.e. k1 = +1/3, k2 = +2/15.
A perfect equidistant fisheye is k1 = k2 = 0.
"""
import numpy as np

W, H = 1920, 1080
CX, CY = W / 2 - 0.5, H / 2 - 0.5


def th_to_r(th, f, k1, k2):
    return f * (th + k1 * th**3 + k2 * th**5)


def r_to_th(r, f, k1, k2):
    th = np.arctan(r / f)
    for _ in range(8):  # Newton
        g = th + k1 * th**3 + k2 * th**5 - r / f
        th = th - g / (1 + 3 * k1 * th**2 + 5 * k2 * th**4)
    return th


def pix_to_ray(xy, f, k1, k2):
    d = xy - (CX, CY)
    r = np.hypot(d[:, 0], d[:, 1]) + 1e-12
    th = r_to_th(r, f, k1, k2)
    s = np.sin(th) / r
    return np.column_stack([d[:, 0] * s, d[:, 1] * s, np.cos(th)])


def ray_to_pix(v, f, k1, k2):
    th = np.arccos(np.clip(v[:, 2] / np.linalg.norm(v, axis=1), -1, 1))
    rho = np.hypot(v[:, 0], v[:, 1]) + 1e-12
    r = th_to_r(th, f, k1, k2)
    return np.column_stack([CX + v[:, 0] / rho * r, CY + v[:, 1] / rho * r])


def undistort_maps(f, k1, k2, f_out):
    """remap tables: rectilinear output (focal f_out) <- source frame."""
    x, y = np.meshgrid(np.arange(W) - CX, np.arange(H) - CY)
    v = np.column_stack([x.ravel(), y.ravel(), np.full(x.size, float(f_out))])
    p = ray_to_pix(v, f, k1, k2).astype(np.float32)
    return p[:, 0].reshape(H, W), p[:, 1].reshape(H, W)


if __name__ == "__main__":
    xy = np.array([[100.0, 50.0], [1800.0, 1000.0], [960.0, 300.0]])
    for p in [(900, 1 / 3, 2 / 15), (880, 0.0, 0.0), (1000, -0.05, 0.01)]:
        assert np.allclose(ray_to_pix(pix_to_ray(xy, *p), *p), xy, atol=1e-6)
    print("ok")
