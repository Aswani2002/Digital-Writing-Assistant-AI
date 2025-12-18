# Plagiarism Detection Setup Guide

## Overview
This project supports two plagiarism detection methods:

1. **Copyleaks API** (Real plagiarism detection against internet sources)
2. **Local Difflib** (Local file-to-text comparison fallback)

## Setup Instructions

### Option 1: Using Copyleaks API (Recommended)

Copyleaks is a real plagiarism detection service with a free tier.

#### Step 1: Create a Copyleaks Account
1. Go to [https://copyleaks.com](https://copyleaks.com)
2. Sign up for a free account
3. Go to your dashboard and find your **API credentials**:
   - API Key
   - Email address

#### Step 2: Set Environment Variables

On **Windows PowerShell** (from project root):

```powershell
$env:COPYLEAKS_API_KEY = "your_api_key_here"
$env:COPYLEAKS_EMAIL = "your_email@example.com"
python manage.py runserver
```

Or create a `.env` file in the project root:

```
COPYLEAKS_API_KEY=your_api_key_here
COPYLEAKS_EMAIL=your_email@example.com
```

Then install `python-dotenv` and load it in `settings.py`:

```bash
pip install python-dotenv
```

Add to `mysite/settings.py`:

```python
import os
from dotenv import load_dotenv

load_dotenv()
```

#### Step 3: Test the Integration

1. Start the server: `python manage.py runserver`
2. Go to http://127.0.0.1:8000/plagiarism/
3. Enter text and click "Scan for plagiarism"
4. Results should show plagiarism % detected by Copyleaks

### Option 2: Local Difflib (No API Required)

If you don't want to use Copyleaks, the app falls back to local file-to-text comparison:

1. Upload a file (PDF, DOCX, TXT)
2. Enter text to compare
3. Results show similarity % between text and file (local calculation)

**Limitation:** Only compares against the uploaded file, not internet sources.

## How It Works

1. **User Action:** User enters text and/or uploads file, clicks "Scan"
2. **Backend:** `plagiarism_view` calls `detect_plagiarism(text, file_text)`
3. **API Check:**
   - If **Copyleaks configured:** Submit text to Copyleaks API for internet-wide plagiarism check
   - Otherwise: Use local `difflib` for file-to-text comparison
4. **Results:** Display similarity %, matched passages, and sources

## Code Files

- `myapp/plagiarism_api.py` — API wrapper (Copyleaks + local fallback)
- `myapp/views.py` — Flask view that uses the API
- `myapp/templates/plagiarism.html` — Frontend form

## Troubleshooting

**"Copyleaks API not configured" message:**
- Set `COPYLEAKS_API_KEY` and `COPYLEAKS_EMAIL` environment variables
- Or use local fallback (no env vars needed)

**"API request timed out":**
- Check internet connection
- Verify API credentials are correct
- Copyleaks may be temporarily unavailable

**Results show 0% similarity:**
- Copyleaks processes asynchronously; results may not be instant
- Check back in a few seconds
- Or submit longer text (minimum ~50 words recommended)

## API Limits (Free Tier)

Copyleaks free tier typically allows:
- 100 submissions/month
- Results within 5-30 seconds
- Basic plagiarism detection (no advanced features)

Upgrade to paid plan for higher limits.
