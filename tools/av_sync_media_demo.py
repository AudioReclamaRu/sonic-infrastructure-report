#!/usr/bin/env python3
"""SC-059: generate and measure two lossless, synthetic AV event sequences.

No speech, human observations, external media, or production tolerance.
Requires Python 3 and FFmpeg/ffprobe on PATH. Writes only a new output directory.
"""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import struct
import subprocess
import tempfile
import wave

FPS = 25
RATE = 48000
WIDTH = HEIGHT = 64
FRAMES = 150
SAMPLES = RATE * 6
EVENT_FRAMES = (10, 75, 140)


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE).stdout


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(path, offset):
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / 'video.gray'
        audio = Path(tmp) / 'audio.wav'
        dark = bytes([16]) * (WIDTH * HEIGHT)
        bright = bytes([160]) * (WIDTH * HEIGHT)
        video.write_bytes(b''.join(bright if i in EVENT_FRAMES else dark
                                   for i in range(FRAMES)))
        samples = [0] * SAMPLES
        for i, frame in enumerate(EVENT_FRAMES):
            at = frame * RATE // FPS + (offset if i == 1 else 0)
            # Quiet square-pulse marker, not a speech or listening stimulus.
            samples[at:at + 96] = [512] * 96
        with wave.open(str(audio), 'wb') as w:
            w.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
            w.writeframes(struct.pack('<' + 'h' * len(samples), *samples))
        run('ffmpeg', '-v', 'error', '-nostdin', '-n', '-f', 'rawvideo',
            '-pixel_format', 'gray', '-video_size', '64x64', '-framerate', str(FPS),
            '-i', str(video), '-i', str(audio), '-map', '0:v:0', '-map', '1:a:0',
            '-c:v', 'png', '-pix_fmt', 'gray', '-c:a', 'pcm_s16le',
            '-video_track_timescale', '25000', str(path))


def probe(path, selector):
    return json.loads(run('ffprobe', '-v', 'error', '-select_streams', selector,
                          '-show_streams', '-show_frames', '-show_entries',
                          'stream=codec_name,time_base,start_pts,width,height,sample_rate,channels:'
                          'frame=best_effort_timestamp,nb_samples', '-of', 'json', str(path)))


def measure(path):
    vp, ap = probe(path, 'v:0'), probe(path, 'a:0')
    v, a = vp['streams'][0], ap['streams'][0]
    require(v['codec_name'] == 'png' and v['width'] == WIDTH and v['height'] == HEIGHT,
            'PICTURE_FORMAT')
    require(a['codec_name'] == 'pcm_s16le' and int(a['sample_rate']) == RATE and
            a['channels'] == 1, 'AUDIO_FORMAT')
    require(v['start_pts'] == a['start_pts'] == 0, 'COMMON_ZERO_ORIGIN')
    vt, at = Fraction(v['time_base']), Fraction(a['time_base'])
    vf, af = vp['frames'], ap['frames']
    require(len(vf) == FRAMES, 'PICTURE_FRAME_COUNT')
    for i, frame in enumerate(vf):
        require(int(frame['best_effort_timestamp']) * vt == Fraction(i, FPS),
                'PICTURE_PTS_DISCONTINUITY')
    position = 0
    for frame in af:
        require(int(frame['best_effort_timestamp']) * at == Fraction(position, RATE),
                'AUDIO_PTS_DISCONTINUITY')
        position += int(frame['nb_samples'])
    require(position == SAMPLES, 'AUDIO_SAMPLE_COUNT')
    pixels = run('ffmpeg', '-v', 'error', '-nostdin', '-i', str(path),
                 '-map', '0:v:0', '-pix_fmt', 'gray', '-f', 'rawvideo', '-')
    pcm = run('ffmpeg', '-v', 'error', '-nostdin', '-i', str(path),
              '-map', '0:a:0', '-c:a', 'pcm_s16le', '-f', 's16le', '-')
    require(len(pixels) == FRAMES * WIDTH * HEIGHT and len(pcm) == SAMPLES * 2,
            'DECODED_LENGTH')
    size = WIDTH * HEIGHT
    frames = [pixels[i * size:(i + 1) * size] for i in range(FRAMES)]
    dark, bright = bytes([16]) * size, bytes([160]) * size
    require(all(f in (dark, bright) for f in frames), 'UNEXPECTED_PIXEL_VALUES')
    picture = [i for i, f in enumerate(frames) if f == bright]
    samples = [x[0] for x in struct.iter_unpack('<h', pcm)]
    require(all(x in (0, 512) for x in samples), 'UNEXPECTED_PCM_VALUES')
    audio = [i for i, x in enumerate(samples) if x and (i == 0 or samples[i-1] == 0)]
    require(len(picture) == len(audio) == 3 and sum(x != 0 for x in samples) == 288,
            'EVENT_COUNT_OR_LENGTH')
    manifest = {
        'schema': 'studio-avt/sync-anchors/1', 'source_kind': 'SYNTHETIC',
        'picture_revision': path.name + ':v', 'audio_revision': path.name + ':a',
        'origin_reference': 'decoded zero-origin contiguous PTS',
        'common_origin_confirmed': True,
        'picture_time_base': [1, FPS], 'audio_time_base': [1, RATE],
        'required_anchor_ids': ['E1', 'E2', 'E3'],
        'anchors': [{'id': 'E' + str(i+1), 'picture_tick': pt, 'audio_tick': au,
                     'expected_offset_us': 0, 'early_tolerance_us': 0,
                     'late_tolerance_us': 0, 'uncertainty_us': 0}
                    for i, (pt, au) in enumerate(zip(picture, audio))],
    }
    residuals = [(Fraction(au, RATE) - Fraction(pt, FPS)) * 1000000
                 for pt, au in zip(picture, audio)]
    require(all(r.denominator == 1 for r in residuals), 'NONINTEGER_US')
    return {'file': path.name, 'sha256': sha(path), 'video_frames': len(vf),
            'audio_samples': position, 'picture_event_frames': picture,
            'audio_event_samples': audio, 'residual_us': [int(r) for r in residuals],
            'manifest': manifest, 'decoded_contiguous_pts_verified': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=False, exist_ok=False)
    rows = []
    for name, shift, expected in (('control', 0, [0, 0, 0]),
                                  ('middle_late', 4800, [0, 100000, 0])):
        path = args.output / (name + '.mov')
        generate(path, shift)
        measured = measure(path)
        require(measured['picture_event_frames'] == list(EVENT_FRAMES), 'PICTURE_EVENT_MISMATCH')
        require(measured['residual_us'] == expected, 'MEASUREMENT_MISMATCH')
        (args.output / (name + '.anchors.json')).write_text(
            json.dumps(measured.pop('manifest'), indent=2) + '\n', encoding='utf-8')
        rows.append(measured)
    report = {'schema': 'sc-059/synthetic-media-demo/1',
              'classification': 'SYNTHETIC_DIGITAL_MEASUREMENT',
              'ffmpeg': run('ffmpeg', '-version').decode().splitlines()[0],
              'ffprobe': run('ffprobe', '-version').decode().splitlines()[0],
              'files': rows, 'human_listening_trial': 'NOT_EXECUTED',
              'playback_device_latency': 'NOT_MEASURED',
              'production_release': 'NOT_AUTHORIZED'}
    out = json.dumps(report, indent=2) + '\n'
    (args.output / 'receipt.json').write_text(out, encoding='utf-8')
    print(out, end='')


if __name__ == '__main__':
    main()
