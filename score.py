"""Original 16-bar instrumental. All oscillators, no samples."""

from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

HZ = 48000
BEAT = 46 / 64
# Bass, broken chord, melody (onsets in eighth notes). D major.
BARS = [
    (38, [50, 57, 61, 66], [(1, 66), (2, 69), (4, 76), (7, 73)]),
    (37, [49, 57, 64, 69], [(0, 71), (2, 69), (3, 66), (5, 64)]),
    (35, [47, 54, 62, 66], [(0, 62), (1, 66), (3, 71), (4, 73), (6, 74)]),
    (33, [45, 52, 61, 64], [(0, 73), (3, 69), (5, 64), (7, 66)]),
    (31, [43, 50, 59, 62], [(0, 67), (2, 71), (4, 78), (7, 76)]),
    (30, [42, 50, 57, 61], [(0, 74), (2, 73), (4, 69), (6, 66)]),
    (28, [40, 47, 55, 62], [(0, 64), (1, 67), (2, 71), (4, 74), (5, 71), (7, 67)]),
    (33, [45, 52, 59, 64], [(0, 69), (3, 71), (4, 73), (6, 76)]),
    (38, [50, 57, 62, 66], [(0, 78), (2, 76), (3, 74), (5, 81), (7, 78)]),
    (37, [49, 57, 61, 64], [(0, 76), (2, 73), (4, 71), (5, 69), (7, 73)]),
    (35, [47, 54, 57, 62], [(0, 74), (3, 78), (4, 73), (6, 71)]),
    (30, [42, 49, 57, 61], [(0, 69), (1, 66), (4, 64), (6, 66)]),
    (31, [43, 50, 59, 62], [(0, 67), (1, 71), (3, 74), (5, 78), (6, 79)]),
    (33, [45, 52, 57, 61], [(0, 76), (2, 73), (4, 69), (5, 71), (7, 73)]),
    (31, [43, 50, 59, 62], [(0, 74), (2, 71), (3, 67), (4, 69), (6, 76)]),
    (38, [50, 57, 62, 66], [(0, 74)]),
]


def compose(path):
    rng = np.random.default_rng(375)
    audio = np.zeros((46 * HZ, 2))

    def note(beat, pitch, hold, level, pan, box=False):
        start = max(0, round((beat * BEAT + rng.normal(0, 0.006)) * HZ))
        n = min(len(audio) - start, int(HZ * (hold * BEAT + 1.6)))
        t = np.arange(n) / HZ
        freq = 440 * 2 ** ((pitch - 69) / 12)
        phase = 2 * np.pi * freq * t
        decay = (freq / 440) ** 0.4
        tone = np.zeros(n)
        partials = (
            [(1, 1), (2.004, 0.15), (3.01, 0.058), (5.42, 0.087), (8.91, 0.017)]
            if box
            else [
                (1, 0.86),
                (1.0017, 0.26),
                (2.0007, 0.34),
                (3.002, 0.145),
                (4.007, 0.052),
                (5.018, 0.027),
            ]
        )
        for k, amp in partials:
            tone += amp * np.sin(k * phase) * np.exp(-t * decay * (0.75 + 0.43 * k**1.25))
        tone *= (1 - np.exp(-t * (260 if box else 105))) ** 2
        tone *= np.exp(-5 * np.maximum(t - hold * BEAT, 0))
        tone *= level * rng.uniform(0.92, 1.04)
        audio[start : start + n, 0] += tone * np.sqrt(1 - pan)
        audio[start : start + n, 1] += tone * np.sqrt(1 + pan)

    for i, (bass, chord, tune) in enumerate(BARS):
        a = i * 4
        gain = [1, 0.93, 1.05, 1, 1.12, 0.83, 1.04, 0.93][i // 2]
        note(a, bass, 3.8, 0.31 * gain, -0.10)
        patterns = [
            [0, 1, 2, 3, None, 2, 1, 2],
            [0, 2, 3, None, 1, 2, 3, None],
            [0, 1, None, 2, 3, 2, None, 1],
        ]
        pattern = patterns[i % 3] if i != 15 else [0, 1, 2, 3]
        for j, k in enumerate(pattern):
            if k is not None:
                note(a + j * 0.5 + 0.022, chord[k], 2, 0.145 * gain, -0.24 + 0.07 * k)
        for j, (when, key) in enumerate(tune):
            length = ((tune[j + 1][0] if j + 1 < len(tune) else 8) - when) * 0.5
            note(a + when * 0.5, key, length + 0.24, 0.38 * gain, 0.12, True)
            if when in (0, 4):
                note(a + when * 0.5 + 0.02, key - 12, length, 0.126 * gain, 0.19)
        if i in (1, 4, 8, 11, 13, 15):
            note(a + (1.54 if i == 15 else 3.04), tune[-1][1] + 12, 1, 0.072, -0.36, True)
    dry = audio.copy()
    for c in range(2):
        t = np.arange(2 * HZ) / HZ
        ir = rng.normal(size=t.size) * np.exp(-4.3 * t) * (t > 0.031)
        ir = signal.sosfilt(signal.butter(2, 4500, fs=HZ, output="sos"), ir)
        ir *= 0.185 / np.linalg.norm(ir)
        for d in (0.064, 0.117, 0.211):
            ir[int((d + c * 0.009) * HZ)] += 0.086
        audio[:, c] += signal.fftconvolve(dry[:, 1 - c], ir)[: len(audio)]
    audio[-HZ * 2 :] *= np.cos(np.linspace(0, np.pi / 2, 2 * HZ))[:, None] ** 2
    audio *= min(0.67 / abs(audio).max(), 0.087 / np.sqrt(np.mean(audio**2)))
    wavfile.write(path, HZ, np.round(audio * 32767).astype("<i2"))


if __name__ == "__main__":
    Path("work").mkdir(exist_ok=True)
    compose("work/score.wav")
