from pathlib import Path
import cv2
import numpy as np


def board_coordinates(columns=8, rows=6):
    # Number each inner corner left to right, then top to bottom, in square units.
    grid = np.zeros((columns * rows, 3), np.float32)
    grid[:, :2] = np.mgrid[:columns, :rows].T.reshape(-1, 2)
    return grid


def board_measurements(paths):
    observations, accepted_images = [], []
    for path in paths:
        image = cv2.imread(str(path))
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        # Supply inner intersections (columns, rows), excluding the outer border.
        found, corners = cv2.findChessboardCorners(gray, (8, 6))
        if found:
            # Refine locations from the surrounding intensity gradients.
            stop = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.001)
            refined = cv2.cornerSubPix(gray, corners, (7, 7), (-1, -1), stop)
            observations.append(refined)
            accepted_images.append(image)
    return accepted_images, observations


def fit_camera(images, observations):
    # Each board pose sees the same 48 flat physical corner locations.
    object_points = [board_coordinates() for image in images]
    height, width = images[0].shape[:2]
    # OpenCV initializes from planar views and refines intrinsics, distortion and board poses jointly.
    return cv2.calibrateCamera(object_points, observations, (width, height), None, None)
