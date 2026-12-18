
from django.test import SimpleTestCase

from video_app.models import Video


class VideoModelTests(SimpleTestCase):

    def test_string_representation_returns_title(self):
        video = Video(title="Slagharen")

        self.assertEqual(str(video), "Slagharen")
