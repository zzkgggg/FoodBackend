import unittest
from pathlib import Path


class TestFrontendBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo_root = Path(__file__).resolve().parents[2]
        cls.frontend_root = cls.repo_root / "frontend" / "FoodDiscovery"

    def _iter_runtime_swift_files(self):
        for path in self.frontend_root.rglob("*.swift"):
            if "Generated" in path.parts:
                continue
            yield path

    def test_frontend_runtime_code_does_not_access_sqlite(self):
        forbidden_markers = ("import SQLite3", "sqlite3_")

        for path in self._iter_runtime_swift_files():
            content = path.read_text(encoding="utf-8")
            for marker in forbidden_markers:
                self.assertNotIn(
                    marker,
                    content,
                    f"{path} 仍然包含直接数据库访问标记：{marker}",
                )

    def test_view_model_no_longer_falls_back_to_runtime_mock_data(self):
        view_model = (
            self.frontend_root
            / "ViewModels"
            / "FoodSharingAppViewModel.swift"
        ).read_text(encoding="utf-8")

        forbidden_markers = (
            "AppUser.mock",
            "FeedPost.mockPosts",
            "Friend.mockFriends",
            "enterPrototypeMode",
            'code == "000000"',
        )

        for marker in forbidden_markers:
            self.assertNotIn(
                marker,
                view_model,
                f"ViewModel 仍然保留运行时 mock 回退逻辑：{marker}",
            )

    def test_frontend_generated_stubs_are_synced_with_latest_proto(self):
        generated_dir = self.frontend_root / "Generated" / "goodmeal" / "v1"
        users_pb = (generated_dir / "users.pb.swift").read_text(encoding="utf-8")
        common_pb = (generated_dir / "common.pb.swift").read_text(encoding="utf-8")
        media_pb = (generated_dir / "media.pb.swift").read_text(encoding="utf-8")

        self.assertIn("GetMyProfileRequest", users_pb)
        self.assertIn("GetMyProfileResponse", users_pb)
        self.assertIn("Goodmeal_V1_UserProfile", common_pb)
        self.assertIn("var totalPoints: Int32 = 0", common_pb)
        self.assertIn("var postsCount: Int32 = 0", common_pb)
        self.assertIn("var repliesCount: Int32 = 0", common_pb)
        self.assertIn("UploadImageRequest", media_pb)


if __name__ == "__main__":
    unittest.main()
