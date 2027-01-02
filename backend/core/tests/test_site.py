"""One process serves the API, the admin and the React build, as in the production image."""

import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

INDEX = '<!doctype html><div id="root"></div>'


class SiteCase(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)


class ReactRoutesTests(SiteCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        (Path(folder.name) / "index.html").write_text(INDEX)
        self.build = folder.name

    def get(self, path):
        with override_settings(FRONTEND_DIR=self.build):
            return self.client.get(path)

    def test_client_routes_get_the_page(self):
        for path in ("/", "/rastreo", "/mis-envios", "/panel/guias/2190000000000013", "/no-existe"):
            with self.subTest(path=path):
                response = self.get(path)
                self.assertEqual((response.status_code, response.content.decode()), (200, INDEX))
                self.assertEqual(response["Cache-Control"], "no-cache")

    def test_the_paths_of_django_and_files_never_get_the_page(self):
        for path in (
            "/api",
            "/api/",
            "/api/nada/",
            "/api/v1/nada",
            "/static/nada.css",
            "/static/",
            "/estado/",
            "/estado/malo/",
            "/admin/nada/",
            "/.env",
            "/%2eenv",
            "/.git/config",
            "/panel/.env",
            "/assets/viejo-123.js",
            "/assets/nada",
            "/media/nada",
            "/media/nada.webp",
        ):
            with self.subTest(path=path):
                response = self.get(path)
                self.assertIn(response.status_code, (301, 302, 404))
                self.assertNotIn(b'id="root"', response.content)

    def test_an_unknown_api_path_is_a_json_404(self):
        for path in ("/api/nada/", "/api/v1/nada/", "/api/"):
            with self.subTest(path=path):
                response = self.get(path)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["code"], "not_found")
        # Without its last slash a real path is still completed, as before.
        self.assertRedirects(
            self.get("/api/v1/health"), "/api/v1/health/", 301, fetch_redirect_response=False
        )

    def test_only_reads_get_the_page(self):
        with override_settings(FRONTEND_DIR=self.build):
            self.assertEqual(self.client.post("/rastreo").status_code, 405)

    def test_without_a_build_nothing_changes(self):
        self.assertRedirects(self.client.get("/"), "/api/v1/health/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/rastreo").status_code, 404)


class HeadersTests(SiteCase):
    def test_every_answer_has_the_policy_and_the_status_page_keeps_its_own(self):
        for path in ("/api/v1/health/", "/admin/login/", "/nada", "/api/nada/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertIn("script-src 'self';", response["Content-Security-Policy"])
                self.assertEqual(response["X-Frame-Options"], "DENY")
                self.assertEqual(response["X-Content-Type-Options"], "nosniff")
                self.assertEqual(response["Referrer-Policy"], "strict-origin-when-cross-origin")
        page = self.client.get("/estado/2190000000000099/")
        self.assertIn("default-src 'none'", page["Content-Security-Policy"])

    def test_the_admin_writes_nothing_the_policy_blocks(self):
        admin = get_user_model().objects.create_superuser("root", password="x")
        self.client.force_login(admin)
        for path in (
            "/admin/",
            "/admin/tracking/guide/",
            "/admin/tracking/guide/add/",
            "/admin/accounts/user/add/",
            f"/admin/accounts/user/{admin.pk}/change/",
            "/admin/assistant/alert/",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertNotRegex(html, r"<style|<[^>]+\sstyle=|<[^>]+\son[a-z]+=|javascript:")
                # A script with no address may only hold data.
                self.assertNotRegex(html, r'<script(?![^>]*(?:\ssrc=|type="application/json"))')
