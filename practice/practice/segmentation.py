"""From-scratch geometric models and consensus search for the course depth frames."""
from colorsys import hsv_to_rgb
import numpy as np


def plane_model(points):
    # The least-squares plane passes through the centroid.
    center = points.mean(axis=0)
    # The least varying direction is perpendicular to the plane.
    _, singular_values, axes = np.linalg.svd(points - center, full_matrices=False)
    if singular_values[1] < 1e-10:
        return None
    normal = axes[-1]
    return normal, normal @ center


def plane_errors(points, model):
    # The normal has unit length, so this is a distance in the original coordinate units.
    normal, offset = model
    return np.abs(points @ normal - offset)


def sphere_model(points):
    # Subtract the mean to improve conditioning when coordinates are large.
    origin = points.mean(axis=0)
    centered = points - origin
    # Expanding |p-c|²=r² gives a linear equation in the center and one scalar.
    design = np.column_stack((2 * centered, np.ones(len(centered))))
    squared_lengths = np.sum(centered ** 2, axis=1)
    solution, _, rank, _ = np.linalg.lstsq(design, squared_lengths, rcond=None)
    if rank < 4:
        return None
    local_center = solution[:3]
    radius_squared = solution[3] + local_center @ local_center
    if radius_squared <= 0:
        return None
    return origin + local_center, np.sqrt(radius_squared)


def sphere_errors(points, model):
    # Compare measured center-to-point distance with the predicted radius.
    center, radius = model
    return np.abs(np.linalg.norm(points - center, axis=1) - radius)


def visible_shell(points, model, tolerance):
    # In a depth scan the sensor looks from the origin onto the near side of the sphere.
    center, radius = model
    facing_sensor = np.sum((points - center) * points, axis=1) <= 0
    return facing_sensor & (sphere_errors(points, model) <= tolerance)


def estimate_noise(points, generator):
    # Small patches on a smooth surface look locally flat.
    sample = points[generator.choice(len(points), min(6000, len(points)), replace=False)]
    deviations = []
    for anchor in sample[generator.choice(len(sample), min(48, len(sample)), replace=False)]:
        squared_distances = np.sum((sample - anchor) ** 2, axis=1)
        count = min(25, len(sample))
        patch = sample[np.argpartition(squared_distances, count - 1)[:count]]
        model = plane_model(patch)
        if model is not None:
            signed = patch @ model[0] - model[1]
            deviations.append(np.median(np.abs(signed - np.median(signed))))
    # Median absolute deviation resists outliers. 1.4826 gives a Gaussian noise scale.
    return max(1e-6, 1.4826 * np.median(deviations))


def find_sphere(points, tolerance, generator):
    # Score on a subset to keep repeated trials cheap.
    sample = points[generator.choice(len(points), min(5000, len(points)), replace=False)]
    scene_span = np.linalg.norm(np.ptp(sample, axis=0))
    best_model, best_count = None, 0
    for attempt in range(900):
        # Local sampling raises the chance that four points come from the same object.
        anchor = sample[generator.integers(len(sample))]
        neighbors = sample[np.linalg.norm(sample - anchor, axis=1) < scene_span / 10]
        if len(neighbors) < 4:
            continue
        model = sphere_model(neighbors[generator.choice(len(neighbors), 4, replace=False)])
        # Very large spheres can mimic a flat wall. This bound encodes the small-object assumption.
        if model is None or model[1] > scene_span / 4:
            continue
        support = visible_shell(sample, model, tolerance).sum()
        if support > best_count:
            best_model, best_count = model, support
    if best_count < 4:
        raise ValueError("No supported sphere was found.")
    # Refit with the consensus measurements, then label the entire frame.
    for iteration in range(2):
        consensus = visible_shell(points, best_model, tolerance)
        refined = sphere_model(points[consensus])
        if refined is not None:
            best_model = refined
    return best_model, visible_shell(points, best_model, tolerance)


def find_plane(points, tolerance, generator, trials=300):
    best_count, best_mask = 0, np.zeros(len(points), bool)
    for attempt in range(trials):
        # Three non-collinear points determine one proposed plane.
        model = plane_model(points[generator.choice(len(points), 3, replace=False)])
        if model is None:
            continue
        mask = plane_errors(points, model) <= tolerance
        if mask.sum() > best_count:
            best_count, best_mask = mask.sum(), mask
    if best_count >= 3:
        # All inliers now contribute to the least-squares normal.
        model = plane_model(points[best_mask])
        best_mask = plane_errors(points, model) <= tolerance
    return best_mask


def segment(points):
    generator = np.random.default_rng(42)
    noise = estimate_noise(points, generator)
    # These multipliers are exercise settings. Broader tolerances admit more distant points.
    sphere, sphere_mask = find_sphere(points, 3.5 * noise, generator)
    labels = np.zeros(len(points), dtype=int)
    labels[sphere_mask] = -1
    minimum_support = max(3, int(np.ceil(0.035 * len(points))))
    plane_count = 0
    while True:
        # Consensus removal makes the next best plane visible to the next search.
        available = np.flatnonzero(labels == 0)
        if len(available) < minimum_support:
            break
        accepted = find_plane(points[available], 6 * noise, generator)
        if accepted.sum() < minimum_support:
            break
        plane_count += 1
        labels[available[accepted]] = plane_count
    return labels, sphere, noise


def label_colors(labels):
    # Label zero is the neutral residual. Positive labels each receive a distinct hue.
    palette = [[140, 140, 140]]
    for number in range(int(labels.max())):
        red_green_blue = hsv_to_rgb((0.58 + number * 0.618) % 1, 0.78, 0.9)
        palette.append(np.rint(255 * np.array(red_green_blue)))
    # Label -1 indexes the final entry, reserved for the yellow sphere.
    palette.append([255, 255, 0])
    return np.uint8(palette)[labels]
