#!/usr/bin/env python3
"""Original, self-contained visual/audio assets for a LOCAL WordPress demo.

No third-party media, people, music or URLs are used.
Two MP4 demonstration files are generated separately by ffmpeg in CI.
"""
from pathlib import Path
from math import sin, pi
import array
import struct
import wave
import zlib


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def gradient_png(path, variant, width=960, height=540):
    rows = []
    for y in range(height):
        scan = bytearray([0])
        for x in range(width):
            a = ((x * 29 + y * 47) // 25) % 255
            r = int(44 + 19*y/height)
            g = int(20 + 11*x/width)
            b = int(91 + 70*x/width)
            # Original retro-pop shapes.
            if (x - int(width * (.30 if variant == 0 else .73))) ** 2 + (y - int(height * .50)) ** 2 < (height * .32)**2:
                r,g,b = ((221,42,162) if variant == 0 else (201,245,68))
            if ((x > width *.52 and y > height *.15 and y < height *.30)
                 or (x < width*.43 and y > height*.72 and y < height*.82)):
                r,g,b = ((203,247,78) if variant == 0 else (244,72,166))
            if 0.42 < x/width < 0.47 and 0.12 < y/height < .89:
                r,g,b = ((248,248,245) if variant == 0 else (113,61,190))
            scan.extend((r,g,b))
        rows.append(bytes(scan))
    raw = zlib.compress(b"".join(rows), level=8)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB",width,height,8,2,0,0,0)) +
           chunk(b"IDAT", raw) + chunk(b"IEND", b""))
    Path(path).write_bytes(png)


def original_test_tone(path, duration=2.4, rate=22050):
    samples = array.array("h")
    count = int(duration * rate)
    for n in range(count):
        t = n / rate
        frequency = 440 if t < .8 else 523.25 if t < 1.6 else 659.25
        envelope = min(1, t/.04, (duration-t)/.15)
        samples.append(int(7000 * max(0, envelope) * sin(2*pi*frequency*t)))
    with wave.open(str(path), "wb") as dest:
        dest.setnchannels(1)
        dest.setsampwidth(2)
        dest.setframerate(rate)
        dest.writeframes(samples.tobytes())


def main():
    dest = Path("demo_assets")
    dest.mkdir(parents=True, exist_ok=True)
    gradient_png(dest / "genzone-demo-cover.png", 0)
    gradient_png(dest / "genzone-demo-photo1.png", 1)
    gradient_png(dest / "genzone-demo-photo2.png", 0)
    original_test_tone(dest / "genzone-demo-audio.wav")
    for path in dest.iterdir():
        print(path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
