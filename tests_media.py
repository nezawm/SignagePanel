"""آزمون‌های کاهش مصرف اینترنت: کش مرورگر و کمپرس ویدیو."""
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from Library import compress
from Library.models import Media
from Screens.models import Screen

TMP = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP)
class MediaBandwidthTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        User.objects.create_superuser("boss", password="test-pass-123")
        self.client.login(username="boss", password="test-pass-123")
        self.screen = Screen.objects.get(number=1)
        (Path(TMP) / "uploads").mkdir(exist_ok=True)

    def make_media(self, name, data, **kw):
        (Path(TMP) / "uploads" / name).write_bytes(data)
        return Media.objects.create(screen=self.screen, title=name, file=f"uploads/{name}", kind="video", **kw)

    def test_media_is_cacheable_and_revalidates_with_304(self):
        m = self.make_media("a.mp4", b"0123456789")
        r = self.client.get(m.file.url)
        self.assertIn("immutable", r["Cache-Control"])
        self.assertTrue(r["ETag"])
        again = self.client.get(m.file.url, HTTP_IF_NONE_MATCH=r["ETag"])
        self.assertEqual(again.status_code, 304)
        self.assertEqual(b"".join(self.client.get(m.file.url, HTTP_RANGE="bytes=2-4").streaming_content), b"234")

    def test_processing_videos_are_hidden_from_tv(self):
        self.make_media("a.mp4", b"x", processing=True)
        ready = self.make_media("b.mp4", b"x")
        items = self.client.get("/screen/1/playlist.json").json()["items"]
        self.assertEqual([i["id"] for i in items], [ready.pk])

    def test_stale_processing_flag_is_recovered(self):
        m = self.make_media("a.mp4", b"x", processing=True)
        Media.objects.filter(pk=m.pk).update(created_at="2020-01-01T00:00:00Z")
        compress.recover_stale()
        m.refresh_from_db()
        self.assertFalse(m.processing)

    @override_settings(COMPRESS_VIDEOS=True)
    def test_compress_replaces_big_video_and_failure_keeps_original(self):
        if not compress._ffmpeg():
            self.skipTest("ffmpeg نصب نیست")
        src = Path(TMP) / "uploads" / "big.mov"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "testsrc2=size=1280x720:rate=25:duration=3", "-c:v", "mpeg4", "-q:v", "1", str(src)], check=True)
        before = src.stat().st_size
        m = Media.objects.create(screen=self.screen, title="big", file="uploads/big.mov", kind="video", processing=True)
        compress._run(m.pk)
        m.refresh_from_db()
        self.assertFalse(m.processing)
        self.assertTrue(m.file.name.endswith(".mp4"))
        self.assertLess(Path(m.file.path).stat().st_size, before)
        self.assertFalse(src.exists())  # فایل قدیمی پاک شده

        bad = self.make_media("bad.mp4", b"not a video", processing=True)
        compress._run(bad.pk)
        bad.refresh_from_db()
        self.assertFalse(bad.processing)
        self.assertEqual(bad.file.name, "uploads/bad.mp4")
