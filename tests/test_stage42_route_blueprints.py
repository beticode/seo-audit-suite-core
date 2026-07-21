import unittest


class Stage42RouteBlueprintTests(unittest.TestCase):
    def test_route_modules_are_registered(self):
        import web_app

        registered = {bp.name for bp in web_app.app.blueprints.values()}
        self.assertIn("core_routes", registered)
        self.assertIn("frontend_feature_routes", registered)
        self.assertIn("export_routes", registered)

    def test_frontend_feature_endpoints_still_respond(self):
        import web_app

        client = web_app.app.test_client()
        for path in [
            "/api/frontend-assets/status",
            "/api/offline-assets/status",
            "/api/ui-performance/status",
            "/api/table-presets/status",
            "/api/team-preset-library/status",
            "/api/lazy-modules/status",
        ]:
            response = client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIsNotNone(response.get_json(), path)

    def test_export_route_lives_in_blueprint_and_keeps_404_contract(self):
        import web_app

        client = web_app.app.test_client()
        response = client.get("/api/export/not-a-real-job")
        self.assertEqual(response.status_code, 404)
        self.assertEqual((response.get_json() or {}).get("error"), "Sonuç bulunamadı.")


if __name__ == "__main__":
    unittest.main()
