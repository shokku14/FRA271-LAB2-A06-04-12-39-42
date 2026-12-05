"""Readers for the numeric Simulink Dataset signals used in the FRA271 acquisition."""
from pathlib import Path
import argparse
import hashlib
import re
import h5py
import numpy as np
import pandas as pd
from scipy import ndimage

def paths():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True, help='Extracted Lab2 directory')
    parser.add_argument('--extra', type=Path, required=True, help='Extracted additional_evidence directory')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    for sub in ['tables', 'figures']:
        (args.out / sub).mkdir(parents=True, exist_ok=True)
    return args.data, args.extra, args.out

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def string(dataset):
    return ''.join(chr(int(v)) for v in dataset[()].ravel() if v)

def scalar(dataset):
    return dataset[()].ravel()[0]

def num(text, expr):
    return int(re.search(expr, text, re.I)[1])

def read_mat(path):
    signals, clocks = {}, {}
    types = dict(double='<f8', single='<f4', int16='<i2', uint16='<u2', uint8='u1', boolean='u1')
    with h5py.File(path) as h:
        for ref in h['#refs#/c/Elements'][()].ravel():
            item = h[ref]
            key = string(item['Name'])
            data = item['Values']
            block = h['#sigstream#'][str(int(scalar(data['DataR2'])))]
            count = int(scalar(block['#length#']))
            dtype = np.dtype(types[string(data['SignalAttributes/ClassName'])])
            assert dtype.itemsize == scalar(block['#sampleSize#'])
            values = block['#data#'][()].ravel().view(dtype)[:count].astype(float)
            clock = data.get('CompressedTime')
            if clock is not None and clock.size == 3:
                start, dt, length = clock[()].ravel()
                assert count == length
                times = start + dt * np.arange(count)
            elif count == 1:
                times = np.array([0.0])
            else:
                idx = int(scalar(data['TimeR2']))
                times = h['#sigstream#'][str(idx)]['#data#'][()].ravel().view('<f8')[:count].copy()
            assert values.size == times.size == count and np.all(np.isfinite(values)) and np.all(np.diff(times) >= 0), (path, key)
            signals[key], clocks[key] = values, times
    return signals, clocks

def chunks(mask):
    indexes = np.flatnonzero(mask)
    if not len(indexes):
        return []
    return np.split(indexes, np.flatnonzero(np.diff(indexes) != 1) + 1)

def plateau(values, level, initial=False):
    runs = chunks(np.isclose(values, level, atol=.01))
    if not runs:
        raise ValueError(f'Missing level {level}')
    return runs[0] if initial else max(runs, key=len)

def motor(path):
    s, t = read_mat(path)
    return (s, t['Motor Angular Velocity'], s['Motor Angular Velocity']*30/np.pi,
            s.get('Gain:1'), np.rint(s['PWM Range (echo)']*100/65535) if 'PWM Range (echo)' in s else None)

def save(rows, out, name):
    df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    df.to_csv(out/'tables'/f'{name}.csv', index=False, float_format='%.10g')
    return df
