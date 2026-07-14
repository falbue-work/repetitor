from pydantic import BaseModel


class LikeResponse(BaseModel):
    media_id: int
    liked: bool
    likes_count: int


class RecommendResponse(BaseModel):
    tutor_id: int
    recommended: bool
    recommendations_count: int
