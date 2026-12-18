
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from video_app.api.serializers import VideoListSerializer
from video_app.models import Video


class VideoListSerializerTests(TestCase):

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media = override_settings(MEDIA_ROOT=self.media_dir.name)
        media.enable()
        self.addCleanup(media.disable)

    def create_video(self):
        return Video.objects.create(
            title="Serializer test",
            description="Test description",
            category="Nature",
            thumbnail=SimpleUploadedFile(
                "serializer.jpg",
                b"image",
                content_type="image/jpeg",
            ),
            video_file=SimpleUploadedFile(
                "serializer.mp4",
                b"video",
                content_type="video/mp4",
            ),
        )

    def test_serializer_returns_empty_thumbnail_url(self):
        video = Video(title="Without thumbnail")
        serializer = VideoListSerializer(video)
        self.assertEqual(serializer.data["thumbnail_url"], "")

    def test_serializer_returns_relative_thumbnail_url(self):
        video = self.create_video()
        serializer = VideoListSerializer(video)
        self.assertEqual(
            serializer.data["thumbnail_url"],
            video.thumbnail.url,
        )
