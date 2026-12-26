import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

import imageio_ffmpeg

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from editor.audio_item import AudioItem
from editor.caption import Caption
from editor.clip import Clip, Media
from editor.exporter import Exporter
from editor.fonts import POWER_BI_FONTS, create_caption_font, load_bundled_fonts
from editor.language import ENGLISH_TEXTS, PORTUGUESE_TEXTS
from editor.output_format import output_format
from editor.probe import parse_media, probe
from editor.theme import THEMES
from editor.timeline import Timeline
from editor.updater import Release, is_newer, parse_release

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def make_clip(duration: float = 10.0) -> Clip:
    return Clip(Media("a.mp4", duration, 640, 360, 30.0, True), 0.0, duration)


def luminance(color: str) -> float:
    channels = [int(color[start : start + 2], 16) / 255 for start in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    darker, lighter = sorted((luminance(first), luminance(second)))
    return (lighter + 0.05) / (darker + 0.05)


def run_ffmpeg(*arguments: str) -> str:
    result = subprocess.run([FFMPEG, "-hide_banner", *arguments], capture_output=True)
    return result.stderr.decode("utf-8", "replace")


def mean_volume(path: str, start: float, duration: float) -> float:
    report = run_ffmpeg(
        "-ss", str(start), "-t", str(duration), "-i", path,
        "-vn", "-af", "volumedetect", "-f", "null", "-",
    )
    return float(re.search(r"mean_volume: (-?[\d.]+|-inf) dB", report)[1])


def band_volume(path: str, frequency: int, start: float) -> float:
    report = run_ffmpeg(
        "-ss", str(start), "-t", "0.6", "-i", path, "-vn", "-af",
        f"bandpass=f={frequency}:width_type=h:w=50,volumedetect", "-f", "null", "-",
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


class CaptionTest(unittest.TestCase):
    def setUp(self):
        self.timeline = Timeline()
        self.timeline.add([make_clip(10), make_clip(10)])

    def test_caption_follows_its_clip(self):
        self.timeline.add_caption("a", 12)
        self.timeline.move(0, 1)
        self.assertEqual(self.timeline.captions[0].start, 2)
        self.timeline.undo()
        self.assertEqual(self.timeline.captions[0].start, 12)
        self.timeline.remove(0)
        self.assertEqual(self.timeline.captions[0].start, 2)

    def test_caption_stays_reachable(self):
        self.timeline.add_caption("a", 19)
        self.assertEqual(self.timeline.captions[0].start, 17)
        self.timeline.remove(1)
        self.assertEqual(self.timeline.captions[0].start, 7)
        self.timeline.remove(0)
        self.assertEqual(self.timeline.captions, ())

    def test_typing_is_one_undo_step(self):
        self.timeline.add_caption("", 0)
        for text in ("O", "Ol", "Olá"):
            self.timeline.change_caption(0, "text", text=text)
        self.timeline.undo()
        self.assertEqual(self.timeline.captions[0].text, "")
        self.timeline.undo()
        self.assertEqual(self.timeline.captions, ())

    def test_image_duration_moves_what_comes_after(self):
        image = Clip(Media("a.png", 5, 640, 360, 30.0, False, True), 0, 5)
        timeline = Timeline()
        timeline.add([image, make_clip(10)])
        timeline.add_caption("a", 6)
        timeline.change_image_duration(0, 8)
        self.assertEqual(timeline.duration, 18)
        self.assertEqual(timeline.captions[0].start, 9)

    def test_first_video_decides_the_output(self):
        image = Clip(Media("a.png", 5, 4000, 3000, 30.0, False, True), 0, 5)
        output = output_format((image, make_clip()))
        self.assertEqual((output.width, output.height), (640, 360))
        output = output_format((image,))
        self.assertEqual((output.width, output.height), (1920, 1440))


class ThemeTest(unittest.TestCase):
    def test_texts_are_readable(self):
        for theme in THEMES:
            pairs = [
                (theme.text, theme.background),
                (theme.text, theme.block),
                (theme.muted, theme.background),
                (theme.selected_text, theme.selected),
            ]
            pairs += [(theme.clip_text, color) for color in theme.clip_colors]
            for text, background in pairs:
                with self.subTest(theme=theme.key, text=text, background=background):
                    self.assertGreaterEqual(contrast(text, background), 4.5)


class AudioTest(unittest.TestCase):
    def setUp(self):
        self.timeline = Timeline()
        self.timeline.add([make_clip(10)])
        music = Clip(Media("m.mp3", 60, 0, 0, 30.0, True, is_audio=True), 0, 60)
        self.timeline.add_audio(music, 4)

    def test_trimming_the_start_keeps_the_rest_in_place(self):
        self.timeline.trim_audio_start(0, 6)
        item = self.timeline.audios[0]
        self.assertEqual((item.start, item.clip.start, item.end), (6, 2, 64))
        self.timeline.trim_audio_start(0, 0)
        item = self.timeline.audios[0]
        self.assertEqual((item.start, item.clip.start), (4, 0))

    def test_duration_stops_at_the_end_of_the_file(self):
        self.timeline.change_audio_duration(0, 500)
        self.assertEqual(self.timeline.audios[0].duration, 60)
        self.assertEqual(self.timeline.audios[0].heard_until(10).duration, 6)

    def test_undo_and_empty_timeline(self):
        self.timeline.remove(0)
        self.assertEqual(self.timeline.audios, ())
        self.timeline.undo()
        self.assertEqual(len(self.timeline.audios), 1)


class LanguageTest(unittest.TestCase):
    def test_translation_can_go_back(self):
        self.assertEqual(len(PORTUGUESE_TEXTS), len(ENGLISH_TEXTS))


class UpdateTest(unittest.TestCase):
    def test_compares_versions_by_number(self):
        self.assertTrue(is_newer("1.10.0", "1.9.0"))
        self.assertFalse(is_newer("1.0.0", "1.0.0"))
        self.assertFalse(is_newer("0.9.9", "1.0.0"))

    def test_reads_only_a_release_with_a_checked_installer(self):
        installer = {
            "name": "Playcut-Setup.exe",
            "digest": "sha256:abc",
            "browser_download_url": "https://exemplo/x.exe",
        }
        report = {"tag_name": "v1.2.0", "assets": [installer]}
        expected = Release("1.2.0", "https://exemplo/x.exe", "abc")
        self.assertEqual(parse_release(json.dumps(report).encode()), expected)
        installer["digest"] = None
        for broken in (report, {"tag_name": "v2"}, [], {"message": "limite"}):
            self.assertIsNone(parse_release(json.dumps(broken).encode()))
        self.assertIsNone(parse_release(b"<html>"))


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
        cls.application = QApplication.instance() or QApplication([])
        load_bundled_fonts()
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

    def make_image(self, name: str, color: str, width: int, height: int) -> Clip:
        path = os.path.join(self.folder.name, name)
        image = QImage(width, height, QImage.Format.Format_ARGB32)
        image.fill(QColor(color))
        image.save(path)
        media = probe(path)
        return Clip(media, 0, media.duration)

    def color_at(self, path: str, second: float, x: int, y: int) -> QColor:
        frame = os.path.join(self.folder.name, "quadro.png")
        run_ffmpeg("-y", "-ss", str(second), "-i", path, "-frames:v", "1", frame)
        return QImage(frame).pixelColor(x, y)

    def assert_color(self, found: QColor, expected: str):
        for channel, wanted in zip(found.getRgb(), QColor(expected).getRgb()):
            self.assertAlmostEqual(channel, wanted, delta=12, msg=found.name())

    def export(self, *clips: Clip, captions=(), audios=()) -> str:
        output = os.path.join(self.folder.name, "saída.mp4")
        errors = []
        exporter = Exporter()
        exporter.finished.connect(lambda _path: self.application.quit())
        exporter.failed.connect(errors.append)
        exporter.failed.connect(lambda _message: self.application.quit())
        exporter.start(clips, output, captions, audios)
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

    def test_image_between_videos_with_captions(self):
        first, second = probe(self.with_audio), probe(self.without_audio)
        image = self.make_image("foto.png", "#2060c0", 300, 300)
        caption = Caption("█████", 3.5, 2.0, "Arial", 0.4, "#ff0000", y=0.5)
        output = self.export(
            Clip(first, 0, 2), replace(image, end=3.0), Clip(second, 0, 2),
            captions=(caption, replace(caption, start=0.5, duration=0.5, text=" ")),
        )
        self.assertAlmostEqual(probe(output).duration, 7, delta=0.1)
        self.assert_color(self.color_at(output, 3.4, 320, 180), "#2060c0")
        self.assert_color(self.color_at(output, 3.4, 20, 180), "#000000")
        self.assert_color(self.color_at(output, 3.6, 320, 180), "#ff0000")
        self.assert_color(self.color_at(output, 5.4, 320, 180), "#ff0000")
        self.assertLess(self.color_at(output, 3.6, 320, 20).red(), 60)

    def test_audios_play_together_over_the_video(self):
        songs = []
        for frequency in (1000, 3000):
            path = os.path.join(self.folder.name, f"{frequency}.mp3")
            source = f"sine={frequency}:d=6"
            run_ffmpeg("-f", "lavfi", "-i", source, path)
            media = probe(path)
            self.assertTrue(media.is_audio)
            songs.append(Clip(media, 0, media.duration))
        output = self.export(
            Clip(probe(self.with_audio), 0, 6),
            audios=(AudioItem(songs[0], 1), AudioItem(songs[1], 3)),
        )
        self.assertAlmostEqual(probe(output).duration, 6, delta=0.1)
        for frequency, silent, loud in ((1000, 0.3, 1.3), (3000, 2.3, 3.3)):
            before = band_volume(output, frequency, silent)
            after = band_volume(output, frequency, loud)
            self.assertGreater(after, before + 15)
        self.assertGreater(band_volume(output, 1000, 4), -35)
        self.assertGreater(band_volume(output, 440, 4), -35)

    def test_only_images(self):
        clear = self.make_image("vazia.png", "#00000000", 400, 300)
        green = self.make_image("verde.png", "#30a050", 1000, 800)
        output = self.export(replace(green, end=1.0), replace(clear, end=0.5))
        result = probe(output)
        self.assertAlmostEqual(result.duration, 1.5, delta=0.1)
        self.assertEqual((result.width, result.height), (1000, 800))
        self.assert_color(self.color_at(output, 0.5, 500, 400), "#30a050")
        self.assert_color(self.color_at(output, 1.2, 500, 400), "#000000")

    def test_missing_image_fails_and_cleans_up(self):
        image = self.make_image("some.png", "#ffffff", 100, 100)
        os.remove(image.media.path)
        errors = []
        exporter = Exporter()
        exporter.failed.connect(errors.append)
        exporter.start((image,), os.path.join(self.folder.name, "x.mp4"))
        self.assertEqual(len(errors), 1)
        self.assertFalse(exporter.is_running)

    def test_every_font_can_be_created(self):
        for name in POWER_BI_FONTS:
            self.assertTrue(create_caption_font(name, 20).family())

    def test_fade_in_starts_quiet(self):
        output = self.export(Clip(probe(self.with_audio), 0, 4, fade_in=True))
        beginning = mean_volume(output, 0, 0.2)
        middle = mean_volume(output, 2, 1)
        self.assertLess(beginning, middle - 10)


if __name__ == "__main__":
    unittest.main()
