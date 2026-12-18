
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


class VideoPlaylistApiTests(TestCase):

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media = override_settings(MEDIA_ROOT=self.media_dir.name)
        media.enable()
        self.addCleanup(media.disable)
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="playlist@example.com",
            password="SecurePass123!",
        )
        self.client.cookies["access_token"] = str(
            AccessToken.for_user(self.user)
        )
        self.video = self.create_video()

    def create_video(self):
        return Video.objects.create(
            title="Playlist test",
            description="Test description",
            category="Nature",
            thumbnail=SimpleUploadedFile(
                "test.jpg", b"image", content_type="image/jpeg",
            ),
            video_file=SimpleUploadedFile(
                "test.mp4", b"video", content_type="video/mp4",
            ),
        )


    def create_playlist(self, resolution="480p"):
        directory = (
            Path(self.media_dir.name)
            / "videos"
            / "hls"
            / str(self.video.pk)
            / resolution
        )
        directory.mkdir(parents=True, exist_ok=True)
        playlist = directory / "index.m3u8"
        playlist.write_text("#EXTM3U\n#EXT-X-ENDLIST\n")
        return playlist


    def playlist_url(self, video_id, resolution="480p"):
        return f"/api/video/{video_id}/{resolution}/index.m3u8"

    def test_playlist_requires_authentication(self):
        self.client.cookies.clear()
        response = self.client.get(self.playlist_url(self.video.pk))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_playlist_rejects_invalid_token(self):
        self.client.cookies["access_token"] = "invalid-token"
        response = self.client.get(self.playlist_url(self.video.pk))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_playlist_returns_hls_content(self):
        self.create_playlist()
        response = self.client.get(self.playlist_url(self.video.pk))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.apple.mpegurl",
        )
        body = b"".join(response.streaming_content).decode()
        self.assertIn("#EXTM3U", body)

    def test_playlist_returns_404_for_missing_video(self):
        response = self.client.get(self.playlist_url(999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_playlist_returns_404_for_missing_file(self):
        response = self.client.get(self.playlist_url(self.video.pk))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_playlist_rejects_unsupported_resolution(self):
        response = self.client.get(
            self.playlist_url(self.video.pk, "4k")
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
