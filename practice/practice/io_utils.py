from pathlib import Path
import numpy as np


def read_pcd(path):
    # The course frames are ASCII. FIELDS names the attributes and COUNT gives their widths.
    with Path(path).open() as stream:
        header = {}
        for line in stream:
            words = line.split()
            if words and not words[0].startswith("#"):
                header[words[0].upper()] = words[1:]
                if words[0].upper() == "DATA":
                    break
        if header.get("DATA") != ["ascii"]:
            raise ValueError("Expected an ASCII PCD file.")
        fields = header["FIELDS"]
        counts = list(map(int, header.get("COUNT", [1] * len(fields))))
        # Skip any extra fields, including multi-column attributes.
        columns = [sum(counts[:fields.index(axis)]) for axis in ("x", "y", "z")]
        points = np.loadtxt(stream, usecols=columns, ndmin=2)
    # A depth camera may encode missing measurements as NaN or zero depth.
    return points[np.isfinite(points).all(axis=1) & (points[:, 2] > 0)]


def write_ply(path, points, colors):
    # Describe the order and types of the six columns for a PLY reader.
    header = ["ply", "format ascii 1.0", f"element vertex {len(points)}",
              "property double x", "property double y", "property double z",
              "property uchar red", "property uchar green", "property uchar blue", "end_header"]
    # Preserve the input coordinates and attach one RGB triplet to each row.
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(path, np.column_stack((points, colors)), fmt="%.9g %.9g %.9g %d %d %d",
               header="\n".join(header), comments="")
