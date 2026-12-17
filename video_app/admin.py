
from django.contrib import admin
from django.utils.html import format_html
from django_rq import get_queue

from .models import Video
from .tasks import process_video


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'thumbnail_preview',
        'created_at',
        'processing',
    )
    search_fields = ('title', 'description', 'category')
    list_filter = ('category', 'processing', 'created_at')
    readonly_fields = ('created_at', 'thumbnail_preview')
    ordering = ('-created_at',)

    @admin.display(description='Thumbnail')
    def thumbnail_preview(self, obj):
        if not obj.thumbnail:
            return 'Kein Bild vorhanden'
        return format_html(
            '<img src="{}" width="120" height="68" '
            'style="object-fit: cover; border-radius: 4px;" />',
            obj.thumbnail.url,
        )

    def save_model(self, request, obj, form, change):
        should_process = not change or 'video_file' in form.changed_data
        super().save_model(request, obj, form, change)
        if should_process:
            obj.processing = True
            obj.save(update_fields=['processing'])
            try:
                get_queue('default').enqueue(process_video, obj.pk)
            except Exception:
                obj.processing = False
                obj.save(update_fields=['processing'])
                raise
