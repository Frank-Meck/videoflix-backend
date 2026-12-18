
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from video_app import tasks
from video_app.models import Video


class VideoTaskTests(TestCase):

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media = override_settings(MEDIA_ROOT=self.media_dir.name)
        media.enable()
        self.addCleanup(media.disable)
        self.video = Video.objects.create(
            title="Task test",
            description="Test description",
            category="Nature",
            thumbnail=SimpleUploadedFile(
                "task.jpg", b"image", content_type="image/jpeg",
            ),
            video_file=SimpleUploadedFile(
                "task.mp4", b"video", content_type="video/mp4",
            ),
        )

    def test_set_processing_updates_database(self):
        tasks._set_processing(self.video, True)
        self.video.refresh_from_db()
        self.assertTrue(self.video.processing)

    def test_prepare_output_directory_creates_and_cleans_directory(self):
        output = Path(self.media_dir.name) / "videos" / "hls"
        output /= str(self.video.pk)
        output.mkdir(parents=True)
        old_file = output / "old.ts"
        old_file.write_bytes(b"old")
        result = tasks._prepare_output_directory(self.video.pk)
        self.assertTrue(result.is_dir())
        self.assertFalse(old_file.exists())

    def test_build_ffmpeg_command_contains_hls_options(self):
        command = tasks._build_ffmpeg_command(
            "/input.mp4", "/output/index.m3u8",
            "/output/segment_%03d.ts", 480,
        )
        self.assertIn("scale=-2:480", command)
        self.assertIn("libx264", command)
        self.assertIn("hls", command)

    @patch("video_app.tasks.subprocess.run")
    def test_run_ffmpeg_executes_command(self, run_mock):
        command = ["ffmpeg", "-version"]
        tasks._run_ffmpeg(command)
        run_mock.assert_called_once_with(
            command, check=True, capture_output=True, text=True,
        )

    @patch("video_app.tasks.subprocess.run")
    def test_run_ffmpeg_raises_runtime_error(self, run_mock):
        run_mock.side_effect = subprocess.CalledProcessError(
            1, ["ffmpeg"], stderr="Encoding failed",
        )
        with self.assertRaisesRegex(RuntimeError, "Encoding failed"):
            tasks._run_ffmpeg(["ffmpeg"])

    @patch("video_app.tasks._run_ffmpeg")
    def test_create_variant_builds_playlist_and_segments(self, run_mock):
        output = Path(self.media_dir.name) / "hls"
        tasks._create_variant("/input.mp4", output, "480p", 480)
        playlist = output / "480p" / "index.m3u8"
        command = run_mock.call_args.args[0]
        self.assertTrue(playlist.parent.is_dir())
        self.assertEqual(command[-1], str(playlist))
        self.assertIn(
            str(playlist.parent / "segment_%03d.ts"),
            command,
        )

    @patch("video_app.tasks._create_variant")
    def test_convert_video_creates_all_resolutions(self, variant_mock):
        tasks._convert_video(self.video)
        self.assertEqual(variant_mock.call_count, 3)
        resolutions = [
            call.args[2] for call in variant_mock.call_args_list
        ]
        self.assertEqual(resolutions, ["480p", "720p", "1080p"])
        self.assertTrue(variant_mock.call_args.args[0].endswith("task.mp4"))

    @patch("video_app.tasks._convert_video")
    def test_process_video_finishes_successfully(self, convert_mock):
        def check_processing(video):
            self.assertTrue(Video.objects.get(pk=video.pk).processing)

        convert_mock.side_effect = check_processing
        result = tasks.process_video(self.video.pk)
        self.video.refresh_from_db()
        self.assertFalse(self.video.processing)
        self.assertIn(str(self.video.pk), result)

    @patch("video_app.tasks._convert_video")
    def test_process_video_resets_status_after_failure(self, convert_mock):
        convert_mock.side_effect = RuntimeError("FFmpeg failed")
        with self.assertRaisesRegex(RuntimeError, "FFmpeg failed"):
            tasks.process_video(self.video.pk)
        self.video.refresh_from_db()
        self.assertFalse(self.video.processing)

    def test_process_video_rejects_unknown_video(self):
        with self.assertRaises(Video.DoesNotExist):
            tasks.process_video(99999)
