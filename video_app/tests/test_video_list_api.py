
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from video_app.models import Video


User = get_user_model()


class VideoListApiTests(TestCase):

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.client = APIClient()
        self.url = "/api/video/"
        self.user = User.objects.create_user(
            email="video@example.com",
            password="SecurePass123!",
        )
        self.authenticate()

    def authenticate(self):
        token = AccessToken.for_user(self.user)
        self.client.cookies["access_token"] = str(token)

    def create_video(self, title):
        return Video.objects.create(
            title=title,
            description=f"Description for {title}",
            category="Nature",
            thumbnail=SimpleUploadedFile(
                f"{title}.jpg", b"test-image", content_type="image/jpeg",
            ),
            video_file=SimpleUploadedFile(
                f"{title}.mp4", b"test-video", content_type="video/mp4",
            ),
        )

    def test_video_list_requires_authentication(self):
        self.client.cookies.clear()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_video_list_rejects_invalid_token(self):
        self.client.cookies["access_token"] = "invalid-token"
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_video_list_returns_empty_list(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_video_list_returns_expected_fields(self):
        video = self.create_video("Nature")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["id"], video.id)
        self.assertEqual(
            set(response.data[0]),
            {"id", "created_at", "title", "description", "thumbnail_url", "category"},
        )

    def test_video_list_contains_thumbnail_url(self):
        self.create_video("Landscape")
        response = self.client.get(self.url)
        self.assertTrue(response.data[0]["thumbnail_url"].endswith(
            "/media/thumbnails/Landscape.jpg"
        ))

    def test_video_list_is_ordered_by_creation_date_descending(self):
        older = self.create_video("Older")
        newer = self.create_video("Newer")
        Video.objects.filter(pk=older.pk).update(
            created_at=timezone.now() - timedelta(days=2)
        )
        Video.objects.filter(pk=newer.pk).update(
            created_at=timezone.now() - timedelta(days=1)
        )
        response = self.client.get(self.url)
        self.assertEqual(
            [item["id"] for item in response.data],
            [newer.id, older.id],
        )
