"""Regenerate the bundled mono PCM sound effects from deterministic formulas."""

from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random
import wave


RATE = 22050
TAU = 2 * pi


def synthesize(cue, t, noise):
    if cue == "ambient":
        fan = sin(TAU * 46 * t) + .31 * sin(TAU * 91.5 * t)
        return .094 * fan * (.72 + .23 * sin(TAU * .25 * t)) + .007 * noise
    if cue == "relay":
        return .14 * (noise + sin(TAU * 160 * t)) * exp(-36 * t)
    if cue.startswith("use"):
        index = int(cue[-1])
        note = (1130,345,240,670,108,540)[index]
        pitch = note*t + (index-2)*108*t*t
        return (.18*sin(TAU*pitch)+(.035+.022*index)*noise)*exp(-9*t)
    if cue == "live":
        return 0.67 * noise * exp(-29 * t) + 0.34 * sin(TAU * (82 * t - 51 * t * t)) * exp(-10 * t)
    if cue == "blank":
        return (0.43 * noise + 0.22 * sin(TAU * 880 * t)) * exp(-70 * t)
    if cue in ("reload", "item", "select"):
        triggers = {"reload": (0, .10, .22), "item": (0, .07), "select": (0,)}[cue]
        return sum(
            (0.19 * noise + 0.25 * sin(TAU * (355 + i * 240) * (t - start))) * exp(-49 * (t - start))
            for i, start in enumerate(triggers) if t >= start
        )
    tones = (196, 247, 330) if cue == "win" else (146, 123, 98)
    return sum(
        0.16 * sin(TAU * tone * (t - start)) * exp(-5 * (t - start))
        for tone, start in zip(tones, (0, .12, .24)) if t >= start
    )


def main():
    destination = Path(__file__).resolve().parents[1] / "assets" / "audio"
    destination.mkdir(parents=True, exist_ok=True)
    durations = {"live": .32, "blank": .14, "item": .23, "reload": .40, "select": .10, "win": .85, "lose": .85}
    durations.update(ambient=8.0, relay=.18)
    durations.update({f"use{i}":.45 for i in range(6)})
    for cue, length in durations.items():
        rng = Random(172)
        samples = array("h")
        for frame in range(int(length * RATE)):
            t = frame / RATE
            fade = min(1, t * 650, (length - t) * 50)
            samples.append(int(30000 * fade * synthesize(cue, t, rng.uniform(-1, 1))))
        with wave.open(str(destination / f"{cue}.wav"), "wb") as file:
            file.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            file.writeframes(samples.tobytes())


if __name__ == "__main__":
    main()
