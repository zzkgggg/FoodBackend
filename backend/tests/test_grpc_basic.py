import threading
import time
import unittest

import grpc

# Try to import generated stubs; skip tests if not generated
try:
    from app.grpc_server import (
        AuthService, UsersService, FriendsService, PostsService, PointsService,
    )
    from app.pb.goodmeal.v1 import (
        auth_pb2, auth_pb2_grpc,
        users_pb2, users_pb2_grpc,
        friends_pb2, friends_pb2_grpc,
        posts_pb2, posts_pb2_grpc,
        points_pb2, points_pb2_grpc,
    )
except Exception:  # pragma: no cover
    AuthService = None
    auth_pb2 = None


def _start_test_server():
    """Start a gRPC server with all services on an ephemeral port.
    Returns (server, port)."""
    server = grpc.server(thread_pool=None)
    auth_pb2_grpc.add_AuthServiceServicer_to_server(AuthService(), server)
    users_pb2_grpc.add_UsersServiceServicer_to_server(UsersService(), server)
    friends_pb2_grpc.add_FriendsServiceServicer_to_server(FriendsService(), server)
    posts_pb2_grpc.add_PostsServiceServicer_to_server(PostsService(), server)
    points_pb2_grpc.add_PointsServiceServicer_to_server(PointsService(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    return server, port


@unittest.skipIf(AuthService is None or auth_pb2 is None, "protobuf stubs not generated; run scripts/gen_protos.py")
class TestGrpcBasic(unittest.TestCase):
    def setUp(self):
        self.server, self.port = _start_test_server()
        # small wait to ensure listening
        time.sleep(0.05)
        self.channel = grpc.insecure_channel(f"127.0.0.1:{self.port}")

    def tearDown(self):
        self.channel.close()
        self.server.stop(grace=None)

    def test_auth_get_code(self):
        stub = auth_pb2_grpc.AuthServiceStub(self.channel)
        resp = stub.GetCode(auth_pb2.GetCodeRequest())
        self.assertEqual(resp.message, "code_sent")

    def test_auth_logout(self):
        stub = auth_pb2_grpc.AuthServiceStub(self.channel)
        resp = stub.Logout(auth_pb2.LogoutRequest())
        self.assertEqual(resp.message, "ok")


if __name__ == "__main__":
    unittest.main()
