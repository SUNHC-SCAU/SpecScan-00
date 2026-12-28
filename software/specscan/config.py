"""Camera, stereo-rig and marker-board configuration.

All scene dimensions are millimetres.  Image coordinates are pixels.  The
default synthetic rig is a nominal parallel stereo pair with a 50 mm baseline
and a 250 mm working distance; the physical rig uses the same baseline at an
18 degree downward camera angle, which is calibrated before a scan.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_BASELINE_MM = 50.0
DEFAULT_WORKING_DISTANCE_MM = 250.0
DEFAULT_FX_PX = 1400.0
DEFAULT_IMAGE_SIZE = (1280, 800)


@dataclass(frozen=True)
class CameraModel:
    """Pinhole camera in OpenCV convention: +x right, +y down, +z forward."""

    K: np.ndarray
    dist: np.ndarray
    width: int
    height: int

    @property
    def fx(self) -> float:
        return float(self.K[0, 0])

    @property
    def fy(self) -> float:
        return float(self.K[1, 1])

    @property
    def cx(self) -> float:
        return float(self.K[0, 2])

    @property
    def cy(self) -> float:
        return float(self.K[1, 2])

    def project(self, points_cam: np.ndarray) -> np.ndarray:
        """Project Nx3 camera-frame points to Nx2 pixels."""

        points = np.asarray(points_cam, dtype=np.float64).reshape(-1, 3)
        z = points[:, 2]
        if np.any(z <= 1e-9):
            raise ValueError("Point lies on or behind the camera plane")
        projected = points @ np.asarray(self.K, dtype=np.float64).T
        return projected[:, :2] / projected[:, 2:3]

    def undistort_points(self, points: np.ndarray) -> np.ndarray:
        """Map distorted pixels to ideal pinhole pixels."""

        pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
        dist = np.asarray(self.dist, dtype=np.float64).reshape(-1)
        if pts.size == 0:
            return pts.copy()
        if np.allclose(dist, 0.0):
            return pts.copy()
        import cv2

        return cv2.undistortPoints(
            pts.reshape(-1, 1, 2), self.K, dist, P=self.K
        ).reshape(-1, 2)

    def to_dict(self) -> dict:
        return {
            "K": np.asarray(self.K, dtype=np.float64).tolist(),
            "dist": np.asarray(self.dist, dtype=np.float64).reshape(-1).tolist(),
            "width": int(self.width),
            "height": int(self.height),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CameraModel":
        return cls(
            K=np.asarray(data["K"], dtype=np.float64),
            dist=np.asarray(data["dist"], dtype=np.float64).reshape(-1),
            width=int(data["width"]),
            height=int(data["height"]),
        )


@dataclass(frozen=True)
class StereoRig:
    """Stereo pair with X_right = R @ X_left + T (left-to-right extrinsics)."""

    left: CameraModel
    right: CameraModel
    R: np.ndarray
    T: np.ndarray

    @property
    def baseline_mm(self) -> float:
        return float(np.linalg.norm(np.asarray(self.T, dtype=np.float64)))

    @property
    def left_center(self) -> np.ndarray:
        return np.zeros(3, dtype=np.float64)

    @property
    def right_center(self) -> np.ndarray:
        R = np.asarray(self.R, dtype=np.float64)
        T = np.asarray(self.T, dtype=np.float64).reshape(3)
        return -R.T @ T

    @property
    def rotation_deg(self) -> float:
        R = np.asarray(self.R, dtype=np.float64)
        cosine = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
        return float(np.rad2deg(np.arccos(cosine)))

    def projection_left(self) -> np.ndarray:
        K = np.asarray(self.left.K, dtype=np.float64)
        return K @ np.hstack([np.eye(3), np.zeros((3, 1))])

    def projection_right(self) -> np.ndarray:
        K = np.asarray(self.right.K, dtype=np.float64)
        R = np.asarray(self.R, dtype=np.float64)
        T = np.asarray(self.T, dtype=np.float64).reshape(3, 1)
        return K @ np.hstack([R, T])

    def to_dict(self) -> dict:
        return {
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
            "R": np.asarray(self.R, dtype=np.float64).tolist(),
            "T": np.asarray(self.T, dtype=np.float64).reshape(3).tolist(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StereoRig":
        return cls(
            left=CameraModel.from_dict(data["left"]),
            right=CameraModel.from_dict(data["right"]),
            R=np.asarray(data["R"], dtype=np.float64),
            T=np.asarray(data["T"], dtype=np.float64).reshape(3),
        )


@dataclass(frozen=True)
class MarkerBoard:
    """Planar marker board on the turntable; local +z is the board normal."""

    dictionary_name: str = "DICT_4X4_50"
    marker_size_mm: float = 30.0
    marker_ids: tuple[int, ...] = (0, 1, 2, 3)
    centers_mm: np.ndarray = field(
        default_factory=lambda: np.array(
            [
                (-40.0, -40.0, 0.0),
                (40.0, -40.0, 0.0),
                (40.0, 40.0, 0.0),
                (-40.0, 40.0, 0.0),
            ],
            dtype=np.float64,
        )
    )
    object_center_mm: np.ndarray = field(
        # The marker face is visible from the -z side of the board frame; the
        # sample sits 40 mm in front of the board, on that side.
        default_factory=lambda: np.array([0.0, 0.0, -40.0], dtype=np.float64)
    )


def default_camera(
    width: int = DEFAULT_IMAGE_SIZE[0],
    height: int = DEFAULT_IMAGE_SIZE[1],
    focal_px: float = DEFAULT_FX_PX,
) -> CameraModel:
    K = np.array(
        [[focal_px, 0.0, width / 2.0], [0.0, focal_px, height / 2.0], [0.0, 0.0, 1.0]],
        dtype=np.float64,
    )
    return CameraModel(K=K, dist=np.zeros(5, dtype=np.float64), width=width, height=height)


def rig_from_calibration(
    K_left: np.ndarray,
    dist_left: np.ndarray,
    K_right: np.ndarray,
    dist_right: np.ndarray,
    R: np.ndarray,
    T: np.ndarray,
    width: int,
    height: int,
) -> StereoRig:
    left = CameraModel(
        K=np.asarray(K_left, dtype=np.float64),
        dist=np.asarray(dist_left, dtype=np.float64).reshape(-1),
        width=int(width),
        height=int(height),
    )
    right = CameraModel(
        K=np.asarray(K_right, dtype=np.float64),
        dist=np.asarray(dist_right, dtype=np.float64).reshape(-1),
        width=int(width),
        height=int(height),
    )
    return StereoRig(
        left=left,
        right=right,
        R=np.asarray(R, dtype=np.float64),
        T=np.asarray(T, dtype=np.float64).reshape(3),
    )


def default_rig(
    baseline_mm: float = DEFAULT_BASELINE_MM,
    focal_px: float = DEFAULT_FX_PX,
) -> StereoRig:
    """Nominal parallel stereo pair; object centre is at (B/2, 0, W)."""

    camera = default_camera(focal_px=focal_px)
    return StereoRig(
        left=camera,
        right=camera,
        R=np.eye(3, dtype=np.float64),
        T=np.array([-baseline_mm, 0.0, 0.0], dtype=np.float64),
    )


def default_board() -> MarkerBoard:
    return MarkerBoard()


def default_object_center_left(
    baseline_mm: float = DEFAULT_BASELINE_MM,
    working_distance_mm: float = DEFAULT_WORKING_DISTANCE_MM,
) -> np.ndarray:
    """Object centre in the nominal left-camera frame."""

    return np.array([baseline_mm / 2.0, 0.0, working_distance_mm], dtype=np.float64)
