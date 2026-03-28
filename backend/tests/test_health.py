import unittest
import grpc

try:
    from app.pb.goodmeal.v1 import health_pb2, health_pb2_grpc
    from app.grpc_server import HealthService
except Exception:
    health_pb2 = None
    HealthService = None


def _start_server():
    server = grpc.server(thread_pool=None)
    health_pb2_grpc.add_HealthServiceServicer_to_server(HealthService(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    return server, port


@unittest.skipIf(health_pb2 is None or HealthService is None, "protobuf not generated; run scripts/gen_protos.py")
class TestHealth(unittest.TestCase):
    def setUp(self):
        self.server, self.port = _start_server()
        self.channel = grpc.insecure_channel(f"127.0.0.1:{self.port}")

    def tearDown(self):
        self.channel.close()
        self.server.stop(grace=None)

    def test_check(self):
        stub = health_pb2_grpc.HealthServiceStub(self.channel)
        resp = stub.Check(health_pb2.HealthCheckRequest())
        self.assertEqual(resp.status, "SERVING")


if __name__ == '__main__':
    unittest.main()
