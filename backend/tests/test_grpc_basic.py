import unittest

try:
    from app.grpc_server import AuthService
    from app.pb.goodmeal.v1 import auth_pb2
except Exception:  # pragma: no cover
    AuthService = None
    auth_pb2 = None


class _FakeContext:
    def invocation_metadata(self):
        return []

    def abort(self, code, details):
        raise RuntimeError(f"{code.name}:{details}")


@unittest.skipIf(AuthService is None or auth_pb2 is None, "protobuf stubs not generated; run scripts/gen_protos.py")
class TestGrpcBasic(unittest.TestCase):
    def test_auth_get_code(self):
        service = AuthService()
        resp = service.GetCode(auth_pb2.GetCodeRequest(), _FakeContext())
        self.assertEqual(resp.message, "code_sent")

    def test_auth_logout(self):
        service = AuthService()
        resp = service.Logout(auth_pb2.LogoutRequest(), _FakeContext())
        self.assertEqual(resp.message, "ok")


if __name__ == "__main__":
    unittest.main()
