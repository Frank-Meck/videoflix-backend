
import shutil
import subprocess
from pathlib import Path

from django.conf import settings

from .models import Video


RESOLUTIONS = {
    '480p': 480,
    '720p': 720,
    '1080p': 1080,
}


def _set_processing(video, status):
    video.processing = status
    video.save(update_fields=['processing'])


def _prepare_output_directory(video_id):
    output_dir = Path(settings.MEDIA_ROOT) / 'videos' / 'hls' / str(video_id)
    shutil.rmtree(output_dir, ignore_errors=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def _build_ffmpeg_command(source, playlist, segments, height):
    return [
        'ffmpeg', '-y', '-i', str(source),
        '-map', '0:v:0', '-map', '0:a?',
        '-vf', f'scale=-2:{height}',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
        '-f', 'hls', '-hls_time', '6', '-hls_playlist_type', 'vod',
        '-hls_list_size', '0', '-hls_flags', 'independent_segments',
        '-hls_segment_filename', str(segments), str(playlist),
    ]


def _run_ffmpeg(command):
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(error.stderr[-4000:]) from error


def _create_variant(source, output_root, resolution, height):
    variant_dir = output_root / resolution
    variant_dir.mkdir(parents=True, exist_ok=True)
    playlist = variant_dir / 'index.m3u8'
    segments = variant_dir / 'segment_%03d.ts'
    command = _build_ffmpeg_command(source, playlist, segments, height)
    _run_ffmpeg(command)


def _convert_video(video):
    output_root = _prepare_output_directory(video.id)
    for resolution, height in RESOLUTIONS.items():
        _create_variant(video.video_file.path, output_root, resolution, height)


def process_video(video_id):
    video = Video.objects.get(pk=video_id)
    _set_processing(video, True)
    try:
        _convert_video(video)
    except Exception:
        _set_processing(video, False)
        raise
    _set_processing(video, False)
    return f'Video {video_id} successfully processed.'
