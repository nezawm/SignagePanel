import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from Library.models import Media
from Management.models import PanelProfile
from Screens.models import Screen

TMP = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP)
class SignageTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        User.objects.create_superuser("boss", password="test-pass-123")
        self.client.login(username="boss", password="test-pass-123")
        self.screen = Screen.objects.get(number=1)
        self.make_account(1, "tv-one")  # ساخت حساب، تلویزیون ۱ را هم باز می‌کند

    def upload(self, *names):
        files = [SimpleUploadedFile(n, b"0123456789") for n in names]
        return self.client.post("/panel/1/", {"files": files, "duration": 10})

    def feed(self, screen):
        return self.client.get(f"/screen/{screen.number}/playlist.json").json()["items"]

    def test_four_screens_exist(self):
        self.assertEqual(Screen.objects.count(), 4)

    def test_pages_render(self):
        self.upload("a.jpg", "b.mp4")
        for url in ["/panel/1/", "/screen/1/", "/panel/4/", "/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_login_required(self):
        self.client.logout()
        for url in ["/", "/panel/1/"]:
            self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(self.client.get("/accounts/login/").status_code, 200)
        self.assertEqual(self.upload("a.jpg").status_code, 302)
        self.assertEqual(Media.objects.count(), 0)

    def test_playlists_are_separate_and_ordered(self):
        self.upload("a.jpg", "b.mp4", "c.png")
        self.assertEqual([i["kind"] for i in self.feed(self.screen)], ["image", "video", "image"])
        self.assertEqual(self.feed(Screen.objects.get(number=2)), [])

    def test_move_toggle_delete(self):
        self.upload("a.jpg", "b.jpg")
        a, b = Media.objects.all()
        self.client.post(f"/media-action/{b.pk}/up/")
        self.assertEqual([i["id"] for i in self.feed(self.screen)], [b.pk, a.pk])
        self.client.post(f"/media-action/{b.pk}/toggle/")
        self.assertEqual([i["id"] for i in self.feed(self.screen)], [a.pk])
        path = a.file.path
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(f"/media-action/{a.pk}/delete/")
        self.assertEqual(self.feed(self.screen), [])
        with self.assertRaises(FileNotFoundError):
            open(path)

    def test_get_cannot_delete(self):
        self.upload("a.jpg")
        pk = Media.objects.get().pk
        self.assertEqual(self.client.get(f"/media-action/{pk}/delete/").status_code, 405)

    def test_bad_format_rejected(self):
        self.upload("a.exe")
        self.upload("good.jpg", "bad.html")
        self.assertEqual(Media.objects.count(), 0)

    def make_account(self, number, username, password="tv-pass-1"):
        return self.client.post(f"/accounts/screen/{number}/", {"username": username, "password": password})

    def tv_login(self, username, password="tv-pass-1", **extra):
        self.client.logout()
        return self.client.post("/accounts/login/", {"username": username, "password": password, **extra})

    def test_tv_login_opens_own_player(self):
        self.make_account(4, "tv4")
        response = self.tv_login("tv4", next="/")
        self.assertRedirects(response, "/screen/4/")
        self.assertGreater(self.client.session.get_expiry_age(), 300 * 24 * 3600)
        self.assertEqual(self.client.get("/screen/4/playlist.json").status_code, 200)
        self.assertTrue(Screen.objects.get(number=4).is_online)

    def test_tv_cannot_manage_or_see_others(self):
        self.upload("a.jpg")
        pk = Media.objects.get().pk
        self.make_account(2, "tv2")
        self.tv_login("tv2")
        for url in ["/", "/panel/1/", "/panel/2/", "/screen/1/"]:
            expected = "/screen/2/" if url.startswith("/screen/") else f"/accounts/login/?next={url}"
            self.assertRedirects(self.client.get(url), expected, fetch_redirect_response=False, msg_prefix=url)
        self.assertEqual(self.client.get("/screen/1/playlist.json").status_code, 403)
        self.client.post(f"/media-action/{pk}/delete/")
        self.upload("b.jpg")
        self.make_account(3, "hacker")
        self.assertEqual(Media.objects.count(), 1)
        self.assertIsNone(Screen.objects.get(number=3).user)

    def test_anonymous_has_no_playlist(self):
        self.client.logout()
        self.assertEqual(self.client.get("/screen/1/playlist.json").status_code, 401)
        self.assertEqual(self.client.get("/screen/1/").status_code, 302)

    def test_account_validation(self):
        self.make_account(2, "boss")          # نام مدیر
        self.make_account(2, "tv2", "123")    # رمز کوتاه
        self.assertIsNone(Screen.objects.get(number=2).user)
        self.make_account(2, "TV-ONE")        # تکراری
        self.assertIsNone(Screen.objects.get(number=2).user)
        self.assertTrue(User.objects.get(username="boss").is_staff)

    def test_password_change_logs_tv_out(self):
        self.make_account(1, "tv1")
        tv = self.client_class()
        self.assertTrue(tv.login(username="tv1", password="tv-pass-1"))
        self.make_account(1, "tv1", "new-pass-2")
        self.assertEqual(tv.get("/screen/1/playlist.json").status_code, 401)

    def lock_all(self):
        session = self.client.session
        session.pop("unlocked_screens", None)
        session.save()

    def unlock(self, number, username, password="tv-pass-1"):
        return self.client.post(f"/accounts/screen/{number}/unlock/",
                                {"username": username, "password": password})

    def test_locked_screen_blocks_everything(self):
        self.upload("a.jpg")
        pk = Media.objects.get().pk
        self.lock_all()
        page = self.client.get("/panel/1/")
        self.assertTemplateUsed(page, "Accounts/unlock.html")
        self.assertNotContains(page, "tv-one")
        self.assertNotContains(page, "a.jpg")
        self.upload("b.jpg")
        self.client.post(f"/media-action/{pk}/delete/")
        self.make_account(1, "stolen")  # بدون رمز مدیر
        self.assertEqual(Media.objects.count(), 1)
        self.assertEqual(Screen.objects.get(number=1).user.username, "tv-one")

    def test_only_correct_credentials_unlock_one_screen(self):
        self.make_account(2, "tv-two")
        self.lock_all()
        for name, password in [("tv-one", "wrong-pass"), ("tv-two", "tv-pass-1"), ("boss", "test-pass-123")]:
            self.unlock(1, name, password)
            self.assertTemplateUsed(self.client.get("/panel/1/"), "Accounts/unlock.html")
        self.unlock(1, "tv-one")
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Library/playlist.html")
        self.assertTemplateUsed(self.client.get("/panel/2/"), "Accounts/unlock.html")
        self.assertEqual(self.client.get("/").status_code, 200)  # مدیر هنوز وارد است

    def test_back_to_dashboard_keeps_tv_unlocked(self):
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Library/playlist.html")
        self.assertEqual(self.client.get("/").status_code, 200)  # دکمهٔ بازگشت
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Library/playlist.html")
        self.assertTemplateUsed(self.client.get("/panel/2/"), "Accounts/unlock.html")  # تلویزیون دیگر هنوز قفل است

    def test_logout_locks_again(self):
        self.client.post("/accounts/logout/")
        self.client.login(username="boss", password="test-pass-123")
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Accounts/unlock.html")

    def age_unlock(self, minutes):
        session = self.client.session
        session["unlocked_screens"][str(self.screen.pk)]["at"] -= minutes * 60
        session.modified = True
        session.save()

    def test_lifetime_20_minutes(self):
        self.age_unlock(19)
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Library/playlist.html")  # هنوز باز است و تمدید شد
        self.age_unlock(21)
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Accounts/unlock.html")

    def test_mov_upload_and_stream(self):
        self.upload("clip.mov", "clip2.m4v")
        self.assertEqual([i["kind"] for i in self.feed(self.screen)], ["video", "video"])
        url = self.feed(self.screen)[0]["url"]
        self.assertEqual(self.client.get(url)["Content-Type"], "video/mp4")

    def test_player_has_fullscreen_button_and_preview(self):
        self.assertContains(self.client.get("/screen/1/"), 'id="fs"')
        page = self.client.get("/panel/1/")
        self.assertContains(page, "<iframe")
        self.assertEqual(self.client.get("/screen/1/")["X-Frame-Options"], "SAMEORIGIN")

    def test_reset_with_manager_password(self):
        self.lock_all()
        url = "/accounts/screen/1/"
        new = {"username": "tv-new", "password": "new-pass-9"}
        self.client.post(url, {**new, "manager_password": "wrong"})
        self.assertEqual(Screen.objects.get(number=1).user.username, "tv-one")
        self.client.post(url, {**new, "manager_password": "test-pass-123"})
        self.assertEqual(Screen.objects.get(number=1).user.username, "tv-new")

    def test_tv_session_can_switch_to_manager(self):
        self.make_account(2, "tv2")
        self.tv_login("tv2")
        self.assertRedirects(self.client.get("/tv/"), "/screen/2/")
        self.assertContains(self.client.get("/", follow=True), 'name="password"')
        r = self.client.post("/accounts/login/", {"username": "boss", "password": "test-pass-123", "next": "/"})
        self.assertRedirects(r, "/")

    def test_tv_login_page(self):
        self.make_account(3, "tv3")
        self.client.logout()
        self.assertContains(self.client.get("/tv/"), "TV Login")
        self.assertRedirects(self.client.get("/screen/3/"), "/tv/?next=/screen/3/")
        bad = self.client.post("/tv/", {"username": "tv3", "password": "wrong-pass"})
        self.assertTemplateUsed(bad, "Accounts/tv_login.html")
        self.assertNotIn("_auth_user_id", self.client.session)
        ok = self.client.post("/tv/", {"username": "tv3", "password": "tv-pass-1"})
        self.assertRedirects(ok, "/screen/3/")
        self.assertGreater(self.client.session.get_expiry_age(), 300 * 24 * 3600)

    def test_manager_cannot_use_tv_login(self):
        self.client.logout()
        r = self.client.post("/tv/", {"username": "boss", "password": "test-pass-123"})
        self.assertContains(r, "فقط برای حساب تلویزیون")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_manager_preview_is_not_online(self):
        self.feed(self.screen)
        self.assertFalse(Screen.objects.get(number=1).is_online)

    def test_range_requests(self):
        self.upload("v.mp4")
        url = Media.objects.get().file.url
        r = self.client.get(url, HTTP_RANGE="bytes=2-5")
        self.assertEqual((r.status_code, b"".join(r.streaming_content)), (206, b"2345"))
        r = self.client.get(url, HTTP_RANGE="bytes=-3")
        self.assertEqual(b"".join(r.streaming_content), b"789")
        self.assertEqual(self.client.get(url, HTTP_RANGE="bytes=99-").status_code, 416)
        r = self.client.get(url)
        self.assertEqual(b"".join(r.streaming_content), b"0123456789")

    def test_path_traversal_blocked(self):
        self.assertEqual(self.client.get("/media/../secret.key").status_code, 404)
        self.assertEqual(self.client.get("/media/%2e%2e/secret.key").status_code, 404)

    # ---- داشبورد و سطوح دسترسی ----

    def panel_login(self, **flags):
        """ورود با کاربر پنلِ محدود و باز کردن تلویزیون ۱."""
        user = User.objects.create_user("ali", password="panel-pass-77", is_staff=True)
        PanelProfile.objects.create(user=user, **flags)
        self.client.logout()
        self.client.login(username="ali", password="panel-pass-77")
        self.unlock(1, "tv-one")
        return user

    def panel_data(self, **extra):
        return {"username": "sara", "password": "Strong-sara-91", "is_active": "on", **extra}

    def test_upload_only_user(self):
        self.upload("a.jpg", "b.jpg")
        a, b = Media.objects.all()
        self.panel_login(can_upload=True)
        self.upload("c.jpg")
        self.assertEqual(Media.objects.count(), 3)
        for action, pk in [("delete", a.pk), ("toggle", a.pk), ("down", a.pk), ("up", b.pk)]:
            self.assertEqual(self.client.post(f"/media-action/{pk}/{action}/").status_code, 403, action)
        self.assertEqual([i["id"] for i in self.feed(self.screen)][:2], [a.pk, b.pk])
        page = self.client.get("/panel/1/")
        self.assertContains(page, 'id="upload"')
        for text in [f"/media-action/{a.pk}/", "حساب ورود این تلویزیون", "/dashboard/", "/accounts/password/"]:
            self.assertNotContains(page, text)

    def test_each_flag_allows_only_its_action(self):
        self.upload("a.jpg", "b.jpg")
        a, b = Media.objects.all()
        self.panel_login(can_delete=True)
        self.assertEqual(self.upload("c.jpg").status_code, 403)
        self.assertEqual(self.client.post(f"/media-action/{a.pk}/toggle/").status_code, 403)
        self.assertEqual(self.client.post(f"/media-action/{a.pk}/delete/").status_code, 302)
        self.assertEqual(list(Media.objects.all()), [b])

    def test_view_only_cannot_change_tv_account_or_password(self):
        user = User.objects.create_user("ali", password="panel-pass-77", is_staff=True)
        self.client.login(username="ali", password="panel-pass-77")
        new = {"username": "stolen", "password": "new-pass-9", "manager_password": "panel-pass-77"}
        for number in (1, 2):
            self.assertEqual(self.client.post(f"/accounts/screen/{number}/", new).status_code, 403)
        self.assertEqual(Screen.objects.get(number=1).user.username, "tv-one")
        self.assertIsNone(Screen.objects.get(number=2).user)
        self.assertNotContains(self.client.get("/panel/1/?reset=1"), "manager_password")
        self.assertNotContains(self.client.get("/panel/1/"), "?reset=1")
        self.assertContains(self.client.get("/panel/2/"), "اجازهٔ ساخت")
        self.assertEqual(self.client.get("/accounts/password/").status_code, 403)
        self.assertEqual(self.client.post("/accounts/password/", {}).status_code, 403)
        user.refresh_from_db()
        self.assertTrue(user.check_password("panel-pass-77"))

    def test_change_own_password_with_permission(self):
        user = self.panel_login(can_change_password=True)
        r = self.client.post("/accounts/password/", {"old_password": "panel-pass-77",
                             "new_password1": "Fresh-pass-482", "new_password2": "Fresh-pass-482"})
        self.assertRedirects(r, "/")
        user.refresh_from_db()
        self.assertTrue(user.check_password("Fresh-pass-482"))

    def test_dashboard_is_superuser_only(self):
        target = Screen.objects.get(number=1).user
        urls = ["/dashboard/", "/dashboard/users/add/", "/dashboard/tv/add/", f"/dashboard/tv/{target.pk}/"]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get("/"), 'href="/dashboard/"')
        self.panel_login(**{f: True for f in ("can_upload", "can_delete", "can_manage_tv_accounts")})
        self.assertNotContains(self.client.get("/"), 'href="/dashboard/"')
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post("/dashboard/users/add/", self.panel_data(is_superuser="on")).status_code, 403)
        self.assertEqual(self.client.post(f"/dashboard/users/{target.pk}/delete/").status_code, 403)
        self.assertFalse(User.objects.filter(username="sara").exists())
        self.client.logout()
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)

    def test_dashboard_panel_user_crud(self):
        r = self.client.post("/dashboard/users/add/", self.panel_data(can_upload="on"))
        self.assertRedirects(r, "/dashboard/")
        sara = User.objects.get(username="sara")
        self.assertTrue(sara.is_staff and not sara.is_superuser and sara.check_password("Strong-sara-91"))
        self.assertTrue(sara.panel_profile.can_upload)
        self.assertFalse(sara.panel_profile.can_delete)
        url = f"/dashboard/users/{sara.pk}/"
        self.client.post(url, self.panel_data(password="", can_delete="on"))  # رمز بدون تغییر
        sara = User.objects.get(pk=sara.pk)
        self.assertTrue(sara.check_password("Strong-sara-91"))
        self.assertEqual((sara.panel_profile.can_upload, sara.panel_profile.can_delete), (False, True))
        self.assertEqual(self.client.get(f"/dashboard/users/{sara.pk}/delete/").status_code, 405)
        self.client.post(f"/dashboard/users/{sara.pk}/delete/")
        self.assertFalse(User.objects.filter(pk=sara.pk).exists())

    def test_dashboard_validation(self):
        for data in [self.panel_data(username="BOSS"), self.panel_data(username="tv-one"),
                     self.panel_data(password="12345678"), self.panel_data(password="")]:
            self.assertEqual(self.client.post("/dashboard/users/add/", data).status_code, 200)
        self.assertEqual(User.objects.count(), 2)

    def test_superuser_cannot_lock_self_out(self):
        boss = User.objects.get(username="boss")
        url = f"/dashboard/users/{boss.pk}/"
        for data in [{"username": "boss", "is_active": "on"}, {"username": "boss", "is_superuser": "on"}]:
            self.assertContains(self.client.post(url, data), "حساب خودتان")
        self.client.post(f"/dashboard/users/{boss.pk}/delete/")
        boss.refresh_from_db()
        self.assertTrue(boss.is_active and boss.is_superuser)
        # تغییر رمز خود از داشبورد باعث خروج نمی‌شود
        self.client.post(url, {"username": "boss", "password": "Brand-new-pass-5",
                               "is_active": "on", "is_superuser": "on"})
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

    def test_dashboard_tv_user_crud(self):
        two = Screen.objects.get(number=2)
        short = {"screen": two.pk, "username": "tv-b", "password": "123", "is_active": "on"}
        self.client.post("/dashboard/tv/add/", short)
        self.assertFalse(User.objects.filter(username="tv-b").exists())
        self.client.post("/dashboard/tv/add/", {**short, "password": "abc12345"})
        tv_user = Screen.objects.get(number=2).user
        self.assertEqual((tv_user.username, tv_user.is_staff), ("tv-b", False))
        tv = self.client_class()
        self.assertTrue(tv.login(username="tv-b", password="abc12345"))
        # غیرفعال کردن، تلویزیون را قطع می‌کند
        self.client.post(f"/dashboard/tv/{tv_user.pk}/", {"username": "tv-b2", "password": ""})
        self.assertEqual(tv.get("/screen/2/playlist.json").status_code, 401)
        tv_user.refresh_from_db()
        self.assertEqual((tv_user.username, tv_user.is_active), ("tv-b2", False))
        self.assertTrue(tv_user.check_password("abc12345"))
        self.client.post(f"/dashboard/users/{tv_user.pk}/delete/")
        self.assertIsNone(Screen.objects.get(number=2).user)
        self.assertEqual(Screen.objects.count(), 4)

    def test_new_tv_from_dashboard(self):
        self.assertContains(self.client.get("/dashboard/"), "تلویزیون جدید")
        r = self.client.post("/dashboard/tv/new/", {"name": "", "username": "tv-five", "password": "secret-5", "is_active": "on"})
        self.assertRedirects(r, "/dashboard/")
        five = Screen.objects.get(number=5)
        self.assertEqual(five.user.username, "tv-five")
        self.assertEqual(five.name, "تلویزیون 5")
        self.client.post("/dashboard/tv/new/", {"name": "ورودی", "username": "tv-six", "password": "secret-6", "is_active": "on"})
        self.assertEqual(Screen.objects.get(number=6).name, "ورودی")
        self.assertEqual(Screen.objects.count(), 6)
        # رمز کوتاه یا یوزر تکراری پذیرفته نمی‌شود
        self.client.post("/dashboard/tv/new/", {"username": "tv-five", "password": "abc"})
        self.assertEqual(Screen.objects.count(), 6)
        # کاربر غیرسوپریوزر دسترسی ندارد
        self.client.logout()
        self.assertEqual(self.client.post("/dashboard/tv/new/", {"username": "x1", "password": "secret-7"}).status_code, 302)
        self.assertEqual(Screen.objects.count(), 6)

    def test_disabled_tv_cannot_be_managed(self):
        tv_user = Screen.objects.get(number=1).user
        tv_user.is_active = False
        tv_user.save()
        self.assertTemplateUsed(self.client.get("/panel/1/"), "Accounts/unlock.html")

    def test_css_url_is_versioned(self):
        self.assertRegex(self.client.get("/").content.decode(), r"/static/css/theme\.css\?v=\d+")
        self.client.logout()
        self.assertRegex(self.client.get("/tv/").content.decode(), r"/static/css/tv-login\.css\?v=\d+")
