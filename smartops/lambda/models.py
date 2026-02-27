"""
Data models for SmartOps ticket triage system
"""
from datetime import datetime
from typing import Literal, Optional, List
from pydantic import BaseModel, Field, validator


class TicketInput(BaseModel):
    """Raw ticket input from user"""
    content: str = Field(..., min_length=1, description="Normalized ticket text")
    format: Literal["text", "json", "csv"] = Field(default="text")
    source: Optional[str] = Field(None, description="Source channel (email, chat, form)")
    metadata: Optional[dict] = Field(None, description="Additional metadata")
    
    @validator("content")
    def validate_content_not_empty(cls, v):
        if not v or v.strip() == "":
            raise ValueError("Content cannot be empty or whitespace only")
        return v.strip()



class StructuredTicketOutput(BaseModel):
    """AI-generated structured ticket analysis"""
    ticket_id: str = Field(..., description="Unique ticket identifier (UUID)")
    category: Literal[
        "order_issue",
        "payment_issue",
        "product_quality",
        "delivery_delay",
        "refund_request",
        "account_issue",
        "other"
    ]
    severity: Literal["Critical", "High", "Medium", "Low"]
    product_area: Literal[
        "orders",
        "payments",
        "logistics",
        "catalog",
        "customer_account",
        "general"
    ]
    recommended_team: Literal[
        "order_ops",
        "payment_ops",
        "logistics",
        "product_quality",
        "customer_care"
    ]
    summary: str = Field(..., max_length=200, description="Max 20 words")
    sentiment: Literal["Positive", "Neutral", "Negative"]
    action_suggestion: str
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    raw_content: str = Field(..., description="Original ticket text")
    s3_key: str = Field(..., description="S3 object key for raw ticket")
    requires_human_review: bool = Field(default=False, description="Flag indicating validation failure")
    validation_errors: Optional[List[str]] = Field(None, description="Validation errors if any")
    raw_ai_output: Optional[str] = Field(None, description="Raw AI output for debugging")
    
    @validator("summary")
    def validate_summary_length(cls, v):
        word_count = len(v.split())
        if word_count > 20:
            raise ValueError(f"Summary must be max 20 words, got {word_count}")
        return v
    
    @validator("timestamp")
    def validate_iso8601(cls, v):
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Timestamp must be valid ISO 8601 format")
        return v



class ErrorResponse(BaseModel):
    """Error response for failed operations"""
    error_code: str
    error_message: str
    ticket_id: Optional[str] = None
    timestamp: str
    retry_possible: bool = Field(default=False)
