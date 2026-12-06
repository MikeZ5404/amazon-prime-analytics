from typing import Literal
from pydantic import BaseModel, Field

class PredictionInput(BaseModel):
    type: Literal["Movie","TV Show"]
    release_year: int = Field(ge=1888,le=2026)
    listed_in: str = Field(min_length=2,max_length=500)
    description: str = Field(min_length=10,max_length=5000)
    model_config = {"extra":"forbid"}

