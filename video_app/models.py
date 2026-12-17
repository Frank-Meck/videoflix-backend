
from django.db import models


class Video(models.Model):
    RESOLUTION_CHOICES = [
        ('480p', '480p'),
        ('720p', '720p'),
        ('1080p', '1080p'),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100)
    thumbnail = models.ImageField(
        upload_to='thumbnails/',
    )
    video_file = models.FileField(
        upload_to='videos/originals/',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    processing = models.BooleanField(default=False)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-created_at']
