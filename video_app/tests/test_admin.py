
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings

from video_app.admin import VideoAdmin
from video_app.models import Video
from video_app.tasks import process_video


User = get_user_model()


class VideoAdminTests(TestCase):

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media = override_settings(MEDIA_ROOT=self.media_dir.name)
        media.enable()
        self.addCleanup(media.disable)
        self.model_admin = VideoAdmin(Video, admin.site)
        self.request = RequestFactory().post("/admin/video_app/video/")
        self.request.user = User.objects.create_user(
            email="admin-test@example.com",
            password="SecurePass123!",
        )

    def create_video(self):
        return Video.objects.create(
            title="Admin test",
            description="Test description",
            category="Nature",
            thumbnail=SimpleUploadedFile(
                "admin.jpg", b"image", content_type="image/jpeg",
            ),
            video_file=SimpleUploadedFile(
                "admin.mp4", b"video", content_type="video/mp4",
            ),
        )

    def test_thumbnail_preview_without_image(self):
        video = Video(title="No thumbnail")
        self.assertEqual(
            self.model_admin.thumbnail_preview(video),
            "Kein Bild vorhanden",
        )

    def test_thumbnail_preview_with_image(self):
        preview = self.model_admin.thumbnail_preview(self.create_video())
        self.assertIn("<img", preview)
        self.assertIn("admin.jpg", preview)

    @patch("video_app.admin.get_queue")
    def test_new_video_is_added_to_queue(self, get_queue):
        video = Video(
            title="New video",
            description="Description",
            category="Nature",
            thumbnail=SimpleUploadedFile("new.jpg", b"image"),
            video_file=SimpleUploadedFile("new.mp4", b"video"),
        )
        self.model_admin.save_model(
            self.request, video, SimpleNamespace(changed_data=[]), False,
        )
        get_queue.return_value.enqueue.assert_called_once_with(
            process_video, video.pk,
        )
        self.assertTrue(Video.objects.get(pk=video.pk).processing)

    @patch("video_app.admin.get_queue")
    def test_video_edit_without_file_change_is_not_queued(self, get_queue):
        video = self.create_video()
        video.title = "Updated title"
        self.model_admin.save_model(
            self.request, video,
            SimpleNamespace(changed_data=["title"]), True,
        )
        get_queue.assert_not_called()
        self.assertFalse(Video.objects.get(pk=video.pk).processing)

    @patch("video_app.admin.get_queue")
    def test_video_file_change_is_queued(self, get_queue):
        video = self.create_video()
        video.video_file = SimpleUploadedFile("updated.mp4", b"video")
        self.model_admin.save_model(
            self.request, video,
            SimpleNamespace(changed_data=["video_file"]), True,
        )
        get_queue.return_value.enqueue.assert_called_once_with(
            process_video, video.pk,
        )
        self.assertTrue(Video.objects.get(pk=video.pk).processing)

    @patch("video_app.admin.get_queue")
    def test_queue_error_resets_processing(self, get_queue):
        get_queue.return_value.enqueue.side_effect = RuntimeError("Redis error")
        video = Video(
            title="Queue error",
            description="Description",
            category="Nature",
            thumbnail=SimpleUploadedFile("error.jpg", b"image"),
            video_file=SimpleUploadedFile("error.mp4", b"video"),
        )
        with self.assertRaisesRegex(RuntimeError, "Redis error"):
            self.model_admin.save_model(
                self.request, video,
                SimpleNamespace(changed_data=[]), False,
            )
        self.assertFalse(Video.objects.get(pk=video.pk).processing)
