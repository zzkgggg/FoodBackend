from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from ...db.session import get_db
from ...models.user import User
from ...schemas.points import PointsMeResponse
from ...services.security import get_current_user
from ...utils.proto_http import wants_proto, resp_proto, try_import

pb_points = try_import("app.pb.goodmeal.v1.points_pb2")


router = APIRouter()


@router.get("/me", response_model=PointsMeResponse)
def points_me(request: Request, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    if wants_proto(request) and pb_points:
        return resp_proto(pb_points.GetMyPointsResponse(total_points=current.total_points, donations_count=current.donations_count))
    return PointsMeResponse(total_points=current.total_points, donations_count=current.donations_count)
