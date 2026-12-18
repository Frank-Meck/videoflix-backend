
import re
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404

from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from auth_app.authentication import CookieJWTAuthentication
from video_app.models import Video

from .serializers import VideoListSerializer


ALLOWED_RESOLUTIONS = {"480p", "720p", "1080p"}
HLS_PLAYLIST_CONTENT_TYPE = "application/vnd.apple.mpegurl"
HLS_SEGMENT_CONTENT_TYPE = "video/MP2T"
SEGMENT_FILENAME_PATTERN = re.compile(r"segment_\d+\.ts")


class VideoListView(ListAPIView):
    queryset = Video.objects.all()
    serializer_class = VideoListSerializer
    authentication_classes = (CookieJWTAuthentication,)
    permission_classes = (IsAuthenticated,)


class VideoPlaylistView(APIView):
    authentication_classes = (CookieJWTAuthentication,)
    permission_classes = (IsAuthenticated,)

    def get(self, request, movie_id, resolution):
        if resolution not in ALLOWED_RESOLUTIONS:
            raise Http404
        video = get_object_or_404(Video, pk=movie_id)
        playlist = self.get_playlist_path(video, resolution)
        if not playlist.is_file():
            raise Http404
        return FileResponse(
            playlist.open("rb"),
            content_type=HLS_PLAYLIST_CONTENT_TYPE,
        )

    def get_playlist_path(self, video, resolution):
        return (
            Path(settings.MEDIA_ROOT)
            / "videos"
            / "hls"
            / str(video.pk)
            / resolution
            / "index.m3u8"
        )


class VideoSegmentView(APIView):
    authentication_classes = (CookieJWTAuthentication,)
    permission_classes = (IsAuthenticated,)

    def get(self, request, movie_id, resolution, segment):
        if resolution not in ALLOWED_RESOLUTIONS:
            raise Http404
        if not SEGMENT_FILENAME_PATTERN.fullmatch(segment):
            raise Http404
        video = get_object_or_404(Video, pk=movie_id)
        segment_path = self.get_segment_path(video, resolution, segment)
        if not segment_path.is_file():
            raise Http404
        return FileResponse(
            segment_path.open("rb"),
            content_type=HLS_SEGMENT_CONTENT_TYPE,
        )

    def get_segment_path(self, video, resolution, segment):
        return (
            Path(settings.MEDIA_ROOT)
            / "videos"
            / "hls"
            / str(video.pk)
            / resolution
            / segment
        )
