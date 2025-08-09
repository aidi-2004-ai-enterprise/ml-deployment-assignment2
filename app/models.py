"""
app/models.py

Pydantic models for penguin species prediction API.
"""

from enum import Enum
from pydantic import BaseModel, Field
from typing import Dict, Any


class Island(str, Enum):
    """Valid penguin islands."""
    Torgersen = "Torgersen"
    Biscoe = "Biscoe"
    Dream = "Dream"


class Sex(str, Enum):
    """Valid penguin sexes."""
    male = "male"
    female = "female"


class PenguinFeatures(BaseModel):
    """
    Input schema for /predict endpoint.
    
    All measurements should be positive values within realistic ranges.
    """
    bill_length_mm: float = Field(..., gt=0, description="Bill length in millimeters")
    bill_depth_mm: float = Field(..., gt=0, description="Bill depth in millimeters") 
    flipper_length_mm: float = Field(..., gt=0, description="Flipper length in millimeters")
    body_mass_g: float = Field(..., gt=0, description="Body mass in grams")
    year: int = Field(..., ge=2007, le=2010, description="Year of observation (2007-2010)")
    sex: Sex = Field(..., description="Sex of the penguin")
    island: Island = Field(..., description="Island where penguin was observed")


class PredictionResponse(BaseModel):
    """
    Response schema for prediction results.
    """
    species: str = Field(..., description="Predicted penguin species")
    probability: float = Field(..., ge=0, le=1, description="Prediction confidence (0-1)")


class HealthResponse(BaseModel):
    """
    Response schema for health check endpoint.
    """
    model_loaded: bool = Field(..., description="Whether the model is loaded and ready")
    status: str = Field(..., description="API status message")


class ErrorResponse(BaseModel):
    """
    Response schema for error cases.
    """
    detail: str = Field(..., description="Error message")
    error_type: str = Field(..., description="Type of error")