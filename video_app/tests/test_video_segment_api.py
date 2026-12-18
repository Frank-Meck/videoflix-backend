
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from video_app.models import Video


User = get_user_model()


class VideoSegmentApiTests(TestCase):

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media = override_settings(MEDIA_ROOT=self.media_dir.name)
        media.enable()
        self.addCleanup(media.disable)
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="segment@example.com",
            password="SecurePass123!",
        )
        self.authenticate()
        self.video = self.create_video()

    def authenticate(self):
        token = AccessToken.for_user(self.user)
        self.client.cookies["access_token"] = str(token)

    def create_video(self):
        return Video.objects.create(
            title="Segment test",
            description="Test description",
            category="Nature",
            thumbnail=SimpleUploadedFile(
                "segment.jpg", b"image", content_type="image/jpeg",
            ),
            video_file=SimpleUploadedFile(
                "segment.mp4", b"video", content_type="video/mp4",
            ),
        )

    def segment_url(self, segment="segment_000.ts", resolution="480p"):
        return f"/api/video/{self.video.pk}/{resolution}/{segment}"

    def create_segment(self, filename="segment_000.ts"):
        directory = (
            Path(self.media_dir.name)
            / "videos" / "hls" / str(self.video.pk) / "480p"
        )
        directory.mkdir(parents=True, exist_ok=True)
        segment = directory / filename
        segment.write_bytes(b"test-ts-content")
        return segment

    def test_segment_requires_authentication(self):
        self.client.cookies.clear()
        response = self.client.get(self.segment_url())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_segment_rejects_invalid_token(self):
        self.client.cookies["access_token"] = "invalid-token"
        response = self.client.get(self.segment_url())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_segment_returns_binary_content(self):
        self.create_segment()
        response = self.client.get(self.segment_url())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "video/MP2T")
        content = b"".join(response.streaming_content)
        self.assertEqual(content, b"test-ts-content")

    def test_segment_returns_404_for_missing_video(self):
        response = self.client.get("/api/video/999/480p/segment_000.ts")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_segment_returns_404_for_missing_file(self):
        response = self.client.get(self.segment_url())
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_segment_rejects_unsupported_resolution(self):
        response = self.client.get(self.segment_url(resolution="4k"))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_segment_rejects_invalid_filename(self):
        response = self.client.get(self.segment_url("index.m3u8"))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_segment_supports_trailing_slash(self):
        self.create_segment()
        response = self.client.get(f"{self.segment_url()}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
