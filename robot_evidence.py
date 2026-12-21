"""Check time-aligned 3D position evidence; never starts or publishes to ROS."""
import csv
import hashlib
import io
import math
import os
import re
import stat
from pathlib import Path

HEADER = ['stamp_ns', 'frame_id', 'ref_x_m', 'ref_y_m', 'ref_z_m', 'est_x_m', 'est_y_m', 'est_z_m']
CAP = 8 * 1024 * 1024


def verify(path, frame, max_gap_ns, max_rmse_m, max_error_m, min_samples=3, min_span_ns=1):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_/-]{0,63}', frame):
        raise ValueError('Declare one common reference frame')
    if max_gap_ns < 1 or min_samples < 3 or min_span_ns < 1 or not all(
        math.isfinite(x) and 0 < x <= 1e6 for x in (max_rmse_m, max_error_m)
    ):
        raise ValueError('Limits must be finite, positive, and require at least three samples')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > CAP:
            raise ValueError('Evidence must be a regular CSV of at most 8 MiB')
        raw = stream.read(CAP + 1)
        after = os.fstat(stream.fileno())
        if len(raw) > CAP or (after.st_size, after.st_mtime_ns, after.st_ctime_ns) != (before.st_size, before.st_mtime_ns, before.st_ctime_ns):
            raise ValueError('Evidence exceeded its bound or changed during read')
    rows = csv.reader(io.StringIO(raw.decode('utf-8'), newline=''), strict=True)
    if next(rows, None) != HEADER:
        raise ValueError('Unexpected trace header; expected ' + ','.join(HEADER))
    count = square_sum = largest = gap = 0
    first = previous = None
    try:
        for row in rows:
            if len(row) != len(HEADER) or row[1] != frame or not re.fullmatch(r'[0-9]{1,19}', row[0]):
                raise ValueError(f'Invalid timestamp, columns, or frame at CSV line {rows.line_num}')
            stamp = int(row[0])
            if previous is not None:
                if stamp <= previous:
                    raise ValueError(f'Non-increasing timestamps at CSV line {rows.line_num}')
                gap = max(gap, stamp - previous)
            else:
                first = stamp
            previous = stamp
            vector = [float(value) for value in row[2:]]
            if not all(math.isfinite(x) and abs(x) <= 1e9 for x in vector):
                raise ValueError(f'Invalid coordinate at CSV line {rows.line_num}')
            error = math.dist(vector[:3], vector[3:])
            square_sum += error * error
            largest = max(largest, error)
            count += 1
    except csv.Error as error:
        raise ValueError('Malformed CSV near line ' + str(rows.line_num)) from error
    span = previous - first if count else 0
    rmse = math.sqrt(square_sum/count) if count else None
    failures = []
    if count < min_samples or span < min_span_ns:
        failures.append('insufficient-coverage')
    if gap > max_gap_ns:
        failures.append('sample-gap')
    if rmse is not None and rmse > max_rmse_m:
        failures.append('rmse')
    if largest > max_error_m:
        failures.append('max-error')
    return dict(schema=1, status='fail' if failures else 'pass', failures=failures,
                input_sha256=hashlib.sha256(raw).hexdigest(), frame=frame, samples=count,
                span_ns=span, max_gap_ns=gap, rmse_m=rmse, max_error_m=largest if count else None,
                limits=dict(max_gap_ns=max_gap_ns,max_rmse_m=max_rmse_m,max_error_m=max_error_m,
                            min_samples=min_samples,min_span_ns=min_span_ns),
                scope='offline aligned position evidence; no frame transformation, synchronization or real-world validation')


def dispatch(args):
    import json
    report = verify(Path(args.csv), args.frame, args.max_gap_ns, args.max_rmse_m, args.max_error_m,
                    args.min_samples, args.min_span_ns)
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report['status'] == 'pass' else 1
