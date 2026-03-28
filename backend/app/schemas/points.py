from pydantic import BaseModel


class PointsMeResponse(BaseModel):
    total_points: int
    donations_count: int
