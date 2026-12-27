from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import BlogPost


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.author = User.objects.create_user("alice")
        cls.other = User.objects.create_user("bob")
        cls.post = BlogPost.objects.create(title="原文", text="测试正文", owner=cls.author)
        cls.edit_url = reverse("edit_post", args=[cls.post.pk])
        cls.detail_url = reverse("detail", args=[cls.post.pk])

    def test_public_read(self):
        self.assertContains(self.client.get("/"), "原文")
        self.assertContains(self.client.get(self.detail_url), "测试正文")

    def test_guests_must_login(self):
        for path in [reverse("new_post"), self.edit_url]:
            for response in [self.client.get(path), self.client.post(path)]:
                self.assertRedirects(response, "/login/?next=" + path)

    def test_create_uses_signed_in_user(self):
        self.client.force_login(self.author)
        self.client.post(reverse("new_post"), {"title": "新文", "text": "正文", "category": "travel", "owner": self.other.pk})
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertEqual(BlogPost.objects.first().owner, self.author)
        self.assertEqual(BlogPost.objects.first().category, "travel")

    def test_edit_updates_same_record(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.edit_url), "原文")
        self.client.post(self.edit_url, {"title": "新标题", "text": "修改后的正文", "category": "note"})
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "新标题")
        self.assertEqual(self.post.category, "note")
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_other_user_cannot_edit(self):
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(self.detail_url), "编辑文章")
        self.assertEqual(self.client.get(self.edit_url).status_code, 403)
        response = self.client.post(self.edit_url, {"title": "改名", "text": "试图修改", "category": "travel"})
        self.assertEqual(response.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "原文")

    def test_empty_site(self):
        self.post.delete()
        self.assertContains(self.client.get("/"), "写下第一篇手记")
        self.assertRedirects(self.client.get(reverse("random")), "/")

    def test_random_avoids_current_article(self):
        second = BlogPost.objects.create(title="第二篇", text="测试", owner=self.other)
        response = self.client.get(reverse("random"), {"skip": self.post.pk})
        self.assertRedirects(response, reverse("detail", args=[second.pk]))

    def test_archive_keeps_every_post(self):
        for i in range(7):
            BlogPost.objects.create(title=f"测试 {i}", text="归档", owner=self.author)
        response = self.client.get("/")
        self.assertEqual(len(response.context["featured"]), 6)
        self.assertEqual(len(response.context["posts"]), 8)
        self.assertEqual(response.context["posts"][0].title, "测试 6")
        self.assertContains(response, self.detail_url)

    def test_categories_and_invalid_category(self):
        travel = BlogPost.objects.create(
            title="旅途手记", text="正文", owner=self.author, category="travel"
        )
        response = self.client.get("/")
        self.assertContains(response, 'data-filter="learning"')
        self.assertContains(response, 'data-filter="travel"')
        self.assertContains(response, 'data-filter="note"')
        self.assertContains(response, 'data-category="travel"')
        self.assertContains(self.client.get(reverse("detail", args=[travel.pk])), "旅行")
        self.client.force_login(self.author)
        response = self.client.post(reverse("new_post"), {
            "title": "未知类别", "text": "正文", "category": "invalid",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("category"))
        self.assertFalse(BlogPost.objects.filter(title="未知类别").exists())


class RealAccountWorkflowTests(TestCase):
    """Exercise the actual admin and login forms, with independent sessions and CSRF."""

    @classmethod
    def setUpTestData(cls):
        from secrets import token_urlsafe

        cls.admin_password = token_urlsafe(18)
        cls.password = token_urlsafe(18)
        get_user_model().objects.create_superuser(
            username="workflow_admin", password=cls.admin_password
        )

    def setUp(self):
        from django.test import Client

        self.admin = Client(enforce_csrf_checks=True)
        self.a = Client(enforce_csrf_checks=True)
        self.b = Client(enforce_csrf_checks=True)
        self.guest = Client(enforce_csrf_checks=True)

    def submit(self, client, url, fields, *, token=None):
        if token is None:
            token = client.cookies["csrftoken"].value
        return client.post(url, {**fields, "csrfmiddlewaretoken": token})

    def sign_in(self, client, username, password, url="/login/"):
        self.assertEqual(client.get(url).status_code, 200)
        self.assertEqual(self.submit(client, url, {
            "username": username, "password": password
        }).status_code, 302)
        self.assertIn("_auth_user_id", client.session)

    def test_admin_creates_users_then_authors_publish_and_edit(self):
        self.sign_in(self.admin, "workflow_admin", self.admin_password, "/admin/login/")
        # Use Django's actual add-user form, rather than programmatically granting access.
        user_add = reverse("admin:auth_user_add")
        for username in ["workflow_a", "workflow_b"]:
            self.assertEqual(self.admin.get(user_add).status_code, 200)
            response = self.submit(self.admin, user_add, {
                "username": username, "usable_password": "true",
                "password1": self.password, "password2": self.password, "_save": "保存",
            })
            self.assertEqual(response.status_code, 302, response.content.decode()[:500])
        User = get_user_model()
        a_user = User.objects.get(username="workflow_a")
        b_user = User.objects.get(username="workflow_b")
        for user in [a_user, b_user]:
            self.assertFalse(user.is_staff)
            self.assertFalse(user.is_superuser)
            self.assertTrue(user.check_password(self.password))

        # The required two articles are first added through the management site.
        admin_add = reverse("admin:blogs_blogpost_add")
        for title in ["后台文章一", "后台文章二"]:
            self.assertEqual(self.admin.get(admin_add).status_code, 200)
            self.assertEqual(self.submit(self.admin, admin_add, {
                "title": title, "text": "后台发文验证", "category": "learning", "_save": "保存",
            }).status_code, 302)
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertContains(self.guest.get("/"), "后台文章一")

        new_url = reverse("new_post")
        guest_response = self.guest.get(new_url)
        self.assertEqual(guest_response.status_code, 302)
        self.assertIn("/login/", guest_response.url)
        self.sign_in(self.a, a_user.username, self.password)
        self.assertEqual(self.a.get(new_url).status_code, 200)
        created = self.submit(self.a, new_url, {
            "title": "A 的新文章", "text": "A 的正文", "category": "travel", "owner": b_user.pk,
        })
        self.assertEqual(created.status_code, 302)
        a_post = BlogPost.objects.get(title="A 的新文章")
        self.assertEqual(a_post.owner_id, a_user.pk)
        self.assertEqual(BlogPost.objects.count(), 3)
        detail_url = reverse("detail", args=[a_post.pk])
        edit_url = reverse("edit_post", args=[a_post.pk])
        self.assertEqual(created.url, detail_url)
        self.assertContains(self.guest.get(detail_url), "A 的正文")
        self.assertRedirects(self.guest.get(edit_url), "/login/?next="+edit_url)
        self.assertContains(self.a.get(edit_url), "A 的新文章")
        self.assertContains(self.a.get(edit_url), "A 的正文")
        updated = self.submit(self.a, edit_url, {
            "title": "A 修改后的标题", "text": "A 修改后的正文", "category": "note",
        })
        self.assertRedirects(updated, detail_url)
        a_post.refresh_from_db()
        self.assertEqual(a_post.title, "A 修改后的标题")
        self.assertEqual(a_post.text, "A 修改后的正文")
        self.assertEqual(BlogPost.objects.count(), 3)

        self.sign_in(self.b, b_user.username, self.password)
        self.assertContains(self.b.get(detail_url), "A 修改后的标题")
        self.assertNotContains(self.b.get(detail_url), "编辑文章")
        self.assertContains(self.b.get(edit_url), "没有编辑权限", status_code=403)
        # CSRF token is valid in B's own session. Even a direct form POST is rejected.
        token = self.b.cookies["csrftoken"].value
        self.assertEqual(self.submit(self.b, edit_url, {
            "title": "B 越权修改", "text": "不可写入", "category": "travel",
        }, token=token).status_code, 403)
        a_post.refresh_from_db()
        self.assertEqual(a_post.title, "A 修改后的标题")
        self.assertEqual(a_post.owner_id, a_user.pk)
        self.assertEqual(a_post.category, "note")

        self.assertEqual(self.b.get(new_url).status_code, 200)
        self.assertEqual(self.submit(self.b, new_url, {
            "title": "B 的新文章", "text": "B 的正文", "category": "learning",
        }).status_code, 302)
        b_post = BlogPost.objects.get(title="B 的新文章")
        self.assertEqual(b_post.owner_id, b_user.pk)
        self.assertEqual(BlogPost.objects.count(), 4)
        self.assertEqual(self.b.get(reverse("edit_post", args=[b_post.pk])).status_code, 200)
        self.assertEqual(self.a.get(reverse("edit_post", args=[b_post.pk])).status_code, 403)

        self.assertRedirects(self.submit(self.a, reverse("logout"), {}), "/")
        self.assertNotIn("_auth_user_id", self.a.session)
        self.assertRedirects(self.a.get(new_url), "/login/?next="+new_url)
        self.assertContains(self.a.get(detail_url), "A 修改后的正文")


class RegistrationTests(TestCase):
    """Users register through the public web form, then sign in with saved credentials."""

    def setUp(self):
        from django.test import Client
        from secrets import token_urlsafe

        self.browser = Client(enforce_csrf_checks=True)
        self.password = token_urlsafe(20)
        self.register_url = reverse("register")
        self.data = {
            "username": "new_reader",
            "password1": self.password,
            "password2": self.password,
        }

    def submit(self, browser, url, data):
        self.assertEqual(browser.get(url).status_code, 200)
        return browser.post(url, {
            **data, "csrfmiddlewaretoken": browser.cookies["csrftoken"].value,
        })

    def test_register_save_hash_login_and_write(self):
        from django.test import Client

        self.assertContains(self.browser.get("/"), 'href="/register/"')
        self.assertContains(self.browser.get("/login/"), "创建账号")
        self.assertEqual(self.submit(self.browser, self.register_url, {
            **self.data, "is_staff": "true", "is_superuser": "true",
        }).url, "/login/")
        user = get_user_model().objects.get(username=self.data["username"])
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(user.check_password(self.password))
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        # A different browser session verifies saved credentials.
        browser = Client(enforce_csrf_checks=True)
        login = self.submit(browser, reverse("login"), {
            "username": user.username, "password": self.password,
        })
        self.assertRedirects(login, "/")
        self.assertEqual(browser.session["_auth_user_id"], str(user.pk))
        posted = self.submit(browser, reverse("new_post"), {
            "title": "注册后的第一篇", "text": "正文", "category": "travel",
        })
        self.assertEqual(posted.status_code, 302)
        post = BlogPost.objects.get(title="注册后的第一篇")
        self.assertEqual(post.owner_id, user.pk)
        edit_url = reverse("edit_post", args=[post.pk])
        self.assertEqual(self.submit(browser, edit_url, {
            "title": "修改后的第一篇", "text": "正文修改", "category": "note",
        }).status_code, 302)
        self.assertContains(self.browser.get(posted.url), "修改后的第一篇")
        post.refresh_from_db()
        self.assertEqual(post.title, "修改后的第一篇")

    def test_duplicate_username_is_rejected(self):
        self.assertEqual(self.submit(self.browser, self.register_url, self.data).status_code, 302)
        response = self.submit(self.browser, self.register_url, self.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("username", response.context["form"].errors)
        self.assertEqual(get_user_model().objects.filter(username=self.data["username"]).count(), 1)

    def test_mismatched_or_weak_password_is_rejected(self):
        for data in [
            {**self.data, "password2": self.password + "X"},
            {**self.data, "password1": "12345678", "password2": "12345678"},
        ]:
            response = self.submit(self.browser, self.register_url, data)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
        self.assertFalse(get_user_model().objects.filter(username=self.data["username"]).exists())

    def test_registration_respects_owner_setting_and_csrf(self):
        from django.test import override_settings

        self.assertEqual(self.browser.post(self.register_url, self.data).status_code, 403)
        self.assertEqual(self.browser.get(self.register_url).status_code, 200)
        with override_settings(FLOW_ALLOW_REGISTRATION=False):
            self.assertNotContains(self.browser.get("/"), 'href="/register/"')
            self.assertContains(self.browser.get(self.register_url), "暂未开放注册", status_code=403)
            response = self.browser.post(self.register_url, {
                **self.data, "csrfmiddlewaretoken": self.browser.cookies["csrftoken"].value,
            })
            self.assertEqual(response.status_code, 403)
        self.assertFalse(get_user_model().objects.filter(username=self.data["username"]).exists())

    def test_wrong_password_cannot_sign_in(self):
        self.assertEqual(self.submit(self.browser, self.register_url, self.data).status_code, 302)
        response = self.submit(self.browser, reverse("login"), {
            "username": self.data["username"], "password": self.password + "wrong",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertNotIn("_auth_user_id", self.browser.session)
