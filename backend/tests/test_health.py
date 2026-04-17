import unittest

try:
    from app.grpc_server import HealthService
    from app.pb.goodmeal.v1 import health_pb2
except Exception:
    health_pb2 = None
    HealthService = None


class _FakeContext:
    def invocation_metadata(self):
        return []

    def abort(self, code, details):
        raise RuntimeError(f"{code.name}:{details}")


@unittest.skipIf(health_pb2 is None or HealthService is None, "protobuf not generated; run scripts/gen_protos.py")
class TestHealth(unittest.TestCase):
    def test_check(self):
        service = HealthService()
        resp = service.Check(health_pb2.HealthCheckRequest(), _FakeContext())
        self.assertEqual(resp.status, "SERVING")


if __name__ == '__main__':
    unittest.main()
