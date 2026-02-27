"""
Utility functions for SmartOps ticket triage system
"""
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

# Valid enum values
VALID_CATEGORIES = [
    "order_issue", "payment_issue", "product_quality",
    "delivery_delay", "refund_request", "account_issue", "other"
]

VALID_SEVERITIES = ["Critical", "High", "Medium", "Low"]

VALID_PRODUCT_AREAS = [
    "orders", "payments", "logistics", "catalog", "customer_account", "general"
]

VALID_TEAMS = [
    "order_ops", "payment_ops", "logistics", "product_quality", "customer_care"
]

VALID_SENTIMENTS = ["Positive", "Neutral", "Negative"]

REQUIRED_FIELDS = [
    "category", "severity", "product_area", "recommended_team",
    "summary", "sentiment", "action_suggestion"
]


def validate_structured_output(output: Dict) -> Tuple[bool, List[str]]:
    """
    Validate structured output from Bedrock
    
    Args:
        output: Parsed JSON output from Bedrock
    
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    # Check required fields
    for field in REQUIRED_FIELDS:
        if field not in output or output[field] is None or output[field] == "":
            errors.append(f"Missing required field: {field}")
    
    # Validate enum values
    if "category" in output and output["category"] not in VALID_CATEGORIES:
        errors.append(f"Invalid category: {output['category']}")
    
    if "severity" in output and output["severity"] not in VALID_SEVERITIES:
        errors.append(f"Invalid severity: {output['severity']}")
    
    if "product_area" in output and output["product_area"] not in VALID_PRODUCT_AREAS:
        errors.append(f"Invalid product_area: {output['product_area']}")
    
    if "recommended_team" in output and output["recommended_team"] not in VALID_TEAMS:
        errors.append(f"Invalid recommended_team: {output['recommended_team']}")
    
    if "sentiment" in output and output["sentiment"] not in VALID_SENTIMENTS:
        errors.append(f"Invalid sentiment: {output['sentiment']}")
    
    # Validate summary length
    if "summary" in output:
        word_count = len(output["summary"].split())
        if word_count > 20:
            errors.append(f"Summary exceeds 20 words: {word_count} words")
    
    is_valid = len(errors) == 0
    return is_valid, errors


def assign_default_values(ticket_id: str, raw_content: str, s3_key: str, 
                         raw_output: str, errors: List[str]) -> Dict:
    """
    Assign default values when validation fails
    
    Args:
        ticket_id: Unique ticket identifier
        raw_content: Original ticket text
        s3_key: S3 object key
        raw_output: Raw AI response
        errors: List of validation errors
    
    Returns:
        Dictionary with default values and human review flag
    """
    from datetime import datetime
    
    return {
        "ticket_id": ticket_id,
        "category": "other",
        "severity": "Medium",
        "product_area": "general",
        "recommended_team": "customer_care",
        "summary": "Ticket requires human review",
        "sentiment": "Neutral",
        "action_suggestion": "Manual review required due to validation errors",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "raw_content": raw_content,
        "s3_key": s3_key,
        "requires_human_review": True,
        "validation_errors": errors,
        "raw_ai_output": raw_output
    }

