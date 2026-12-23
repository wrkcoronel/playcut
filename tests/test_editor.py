import os
import re
import subprocess
import sys
import tempfile
import unittest

import imageio_ffmpeg

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QCoreApplication

from editor.clip import Clip, Media
from editor.exporter import Exporter
from editor.probe import parse_media, probe
from editor.timeline import Timeline

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def make_clip(duration: float = 10.0) -> Clip:
    return Clip(Media("a.mp4", duration, 640, 360, 30.0, True), 0.0, duration)


def run_ffmpeg(*arguments: str) -> str:
    result = subprocess.run([FFMPEG, "-hide_banner", *arguments], capture_output=True)
    return result.stderr.decode("utf-8", "replace")


def mean_volume(path: str, start: float, duration: float) -> float:
    report = run_ffmpeg(
        "-ss", str(start), "-t", str(duration), "-i", path,
        "-vn", "-af", "volumedetect", "-f", "null", "-",
    )
    return float(re.search(r"mean_volume: (-?[\d.]+|-inf) dB", report)[1])


class TimelineTest(unittest.TestCase):
    def test_split_and_remove_cuts_the_middle(self):
        timeline = Timeline()
        timeline.add([make_clip()])
        timeline.split_at(3)
        timeline.split_at(7)
        timeline.remove(1)
        ranges = [(clip.start, clip.end) for clip in timeline.clips]
        self.assertEqual(ranges, [(0, 3), (7, 10)])
        self.assertEqual(timeline.locate(4), (1, 1))

    def test_undo_restores_previous_clips(self):
        timeline = Timeline()
        timeline.add([make_clip()])
        timeline.split_at(5)
        timeline.undo()
        self.assertEqual(len(timeline.clips), 1)

    def test_move_changes_order(self):
        timeline = Timeline()
        timeline.add([make_clip(1), make_clip(2)])
        timeline.move(0, 1)
        self.assertEqual([clip.duration for clip in timeline.clips], [2, 1])

    def test_split_at_the_edge_does_nothing(self):
        timeline = Timeline()
        timeline.add([make_clip()])
        self.assertFalse(timeline.split_at(0))
        self.assertFalse(timeline.split_at(10))


class ProbeTest(unittest.TestCase):
    def test_phone_video_swaps_width_and_height(self):
        report = (
            "  Duration: 00:01:02.50, start: 0.0\n"
            "  Stream #0:0: Video: h264, yuv420p, 1920x1080, 29.97 fps, 30 tbr\n"
            "      displaymatrix: rotation of -90.00 degrees\n"
            "  Stream #0:1: Audio: aac\n"
        )
        media = parse_media("a.mp4", report)
        self.assertEqual((media.width, media.height), (1080, 1920))
        self.assertEqual(media.duration, 62.5)
        self.assertTrue(media.has_audio)


class ExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QCoreApplication.instance() or QCoreApplication([])
        cls.folder = tempfile.TemporaryDirectory(prefix="edição de vídeo ")
        cls.with_audio = os.path.join(cls.folder.name, "com som.mp4")
        cls.without_audio = os.path.join(cls.folder.name, "sem som.mp4")
        video = ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
        run_ffmpeg(
            "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=10",
            "-f", "lavfi", "-i", "sine=440:d=10", *video, cls.with_audio,
        )
        run_ffmpeg(
            "-f", "lavfi", "-i", "testsrc2=s=360x640:r=25:d=4",
            *video, cls.without_audio,
        )

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def export(self, *clips: Clip) -> str:
        output = os.path.join(self.folder.name, "saída.mp4")
        errors = []
        exporter = Exporter()
        exporter.finished.connect(lambda _path: self.application.quit())
        exporter.failed.connect(errors.append)
        exporter.failed.connect(lambda _message: self.application.quit())
        exporter.start(clips, output)
        self.application.exec()
        self.assertEqual(errors, [])
        return output

    def test_cut_and_join_with_different_sounds(self):
        first = probe(self.with_audio)
        second = probe(self.without_audio)
        output = self.export(
            Clip(first, 0, 2),
            Clip(first, 5, 7, volume=0.5),
            Clip(first, 7, 9, muted=True),
            Clip(second, 1, 3),
        )
        result = probe(output)
        self.assertAlmostEqual(result.duration, 8, delta=0.1)
        self.assertEqual((result.width, result.height), (640, 360))
        full = mean_volume(output, 0.3, 1.4)
        half = mean_volume(output, 2.3, 1.4)
        self.assertAlmostEqual(full - half, 6, delta=0.5)
        self.assertLess(mean_volume(output, 4.3, 1.4), -80)
        self.assertLess(mean_volume(output, 6.3, 1.4), -80)

    def test_video_without_audio(self):
        output = self.export(Clip(probe(self.without_audio), 0, 2))
        self.assertAlmostEqual(probe(output).duration, 2, delta=0.1)

    def test_fade_in_starts_quiet(self):
        output = self.export(Clip(probe(self.with_audio), 0, 4, fade_in=True))
        beginning = mean_volume(output, 0, 0.2)
        middle = mean_volume(output, 2, 1)
        self.assertLess(beginning, middle - 10)


if __name__ == "__main__":
    unittest.main()
