"""
Plagiarism detection API wrapper.
Supports multiple services: Copyleaks (recommended), Turnitin-like fallback, local difflib.
"""

import requests
import os
from typing import Dict, Optional

# Configuration
COPYLEAKS_API_KEY = os.getenv("COPYLEAKS_API_KEY", "")
COPYLEAKS_EMAIL = os.getenv("COPYLEAKS_EMAIL", "")
USE_COPYLEAKS = bool(COPYLEAKS_API_KEY and COPYLEAKS_EMAIL)


def detect_plagiarism_copyleaks(text: str, file_text: Optional[str] = None) -> Dict:
    """
    Check plagiarism using Copyleaks API (requires API key).
    
    Args:
        text: Text to check for plagiarism.
        file_text: Optional file content to compare against.
    
    Returns:
        Dict with keys: 'similarity_percent', 'matches' (list of sources), 'error' (if any).
    """
    if not USE_COPYLEAKS:
        return {
            "similarity_percent": 0,
            "matches": [],
            "error": "Copyleaks API not configured. Set COPYLEAKS_API_KEY and COPYLEAKS_EMAIL env vars.",
            "source": "error"
        }

    try:
        # Copyleaks API endpoint for text submission
        url = "https://api.copyleaks.com/v3/batch/submit/file"
        
        # Prepare headers
        headers = {
            "Authorization": f"Bearer {COPYLEAKS_API_KEY}",
            "User-Agent": "MyApp/1.0"
        }
        
        # Prepare payload
        files = {
            "file": ("document.txt", text, "text/plain")
        }
        data = {
            "submitSource": "API",
            "webhookUrl": "",  # Optional: receive results via webhook
        }
        
        # Submit for checking
        response = requests.post(url, headers=headers, files=files, data=data, timeout=10)
        
        if response.status_code not in (200, 201, 202):
            return {
                "similarity_percent": 0,
                "matches": [],
                "error": f"Copyleaks API error: {response.status_code} - {response.text}",
                "source": "copyleaks"
            }
        
        result_data = response.json()
        submission_id = result_data.get("submissionId")
        
        if not submission_id:
            return {
                "similarity_percent": 0,
                "matches": [],
                "error": "Failed to get submission ID from Copyleaks",
                "source": "copyleaks"
            }
        
        # Poll for results (Copyleaks processes async)
        # NOTE: In production, use webhooks or async polling
        # For now, return a message that results are being processed
        return {
            "similarity_percent": None,
            "matches": [],
            "error": f"Plagiarism check submitted (ID: {submission_id}). Results will be available shortly.",
            "source": "copyleaks",
            "submission_id": submission_id
        }
        
    except requests.exceptions.Timeout:
        return {
            "similarity_percent": 0,
            "matches": [],
            "error": "Copyleaks API request timed out.",
            "source": "copyleaks"
        }
    except Exception as e:
        return {
            "similarity_percent": 0,
            "matches": [],
            "error": f"Copyleaks error: {str(e)}",
            "source": "copyleaks"
        }


def detect_plagiarism_local(text: str, reference_text: str) -> Dict:
    """
    Local plagiarism detection using difflib (compares text vs file).
    Not a real plagiarism check, but useful for file-to-text comparison.
    
    Args:
        text: User's text
        reference_text: File content to compare against
    
    Returns:
        Dict with similarity percentage and basic stats.
    """
    import difflib
    
    if not text or not reference_text:
        return {
            "similarity_percent": 0,
            "matches": [],
            "source": "local"
        }
    
    try:
        # Compare texts using SequenceMatcher
        matcher = difflib.SequenceMatcher(None, text, reference_text)
        similarity = round(matcher.ratio() * 100, 2)
        
        # Find matching blocks for details
        matches = []
        for block in matcher.get_matching_blocks():
            if block.size > 20:  # Only include matches > 20 chars
                match_text = text[block.a:block.a+block.size]
                matches.append({
                    "text": match_text[:100],  # Truncate long matches
                    "length": block.size
                })
        
        return {
            "similarity_percent": similarity,
            "matches": matches[:5],  # Top 5 matches
            "source": "local"
        }
    except Exception as e:
        return {
            "similarity_percent": 0,
            "matches": [],
            "error": str(e),
            "source": "local"
        }


def detect_plagiarism(text: str, file_text: Optional[str] = None) -> Dict:
    """
    Main plagiarism detection function.
    Uses Copyleaks if configured, otherwise falls back to local comparison.
    
    Args:
        text: Text to check
        file_text: Optional reference text to compare against
    
    Returns:
        Dict with plagiarism results.
    """
    # If both text and file provided, use local comparison (fast)
    if text and file_text:
        return detect_plagiarism_local(text, file_text)
    
    # Otherwise use Copyleaks (online plagiarism check)
    # NOTE: Copyleaks checks against internet sources, not just provided file
    if USE_COPYLEAKS and text:
        return detect_plagiarism_copyleaks(text, file_text)
    
    # Fallback: return error message
    return {
        "similarity_percent": 0,
        "matches": [],
        "error": "Plagiarism API not configured. Please set environment variables.",
        "source": "none"
    }
