import io
import os
import logging
import urllib.parse
import time
import docx
import re
import google.generativeai as genai
from google.api_core import exceptions
from dotenv import load_dotenv
from pdfminer.high_level import extract_text as extract_text_pdfminer
from youtube_transcript_api import YouTubeTranscriptApi

# Configure logging
logging.basicConfig(filename='debug.log', level=logging.INFO, format='%(asctime)s - %(message)s')

load_dotenv()

def retry_api_call(func, *args, **kwargs):
    max_retries = 3
    base_delay = 5
    
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except exceptions.ResourceExhausted as e:
            logging.warning(f"Quota exceeded (Attempt {attempt + 1}/{max_retries}): {e}")
            
            # Try to extract wait time from error message
            wait_time = base_delay * (2 ** attempt) # Default exponential backoff
            
            # Patterns like "Please retry in 58.527946038s"
            match = re.search(r"Please retry in (\d+(\.\d+)?)s", str(e))
            if match:
                try:
                    wait_time = float(match.group(1)) + 1 # Add 1s buffer
                except ValueError:
                    pass
            
            if attempt < max_retries - 1:
                logging.info(f"Retrying in {wait_time:.2f} seconds...")
                time.sleep(wait_time)
            else:
                raise e
        except Exception as e:
            # Check for 429 in string if not raised as ResourceExhausted
            if "429" in str(e) or "Quota exceeded" in str(e):
                 logging.warning(f"Quota exceeded (generic 429 detection) (Attempt {attempt + 1}/{max_retries}): {e}")
                 wait_time = base_delay * (2 ** attempt)
                 
                 match = re.search(r"Please retry in (\d+(\.\d+)?)s", str(e))
                 if match:
                    try:
                        wait_time = float(match.group(1)) + 1
                    except ValueError:
                        pass
                 
                 if attempt < max_retries - 1:
                    logging.info(f"Retrying in {wait_time:.2f} seconds...")
                    time.sleep(wait_time)
                    continue
            
            raise e

load_dotenv()

api_key = os.environ.get("GOOGLE_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
else:
    logging.warning("GOOGLE_API_KEY not found in environment variables.")

def extract_text_from_pdf(file_obj):
    try:
        file_obj.seek(0)
        file_content = file_obj.read()
        file_stream = io.BytesIO(file_content)
        
        text = extract_text_pdfminer(file_stream)
        logging.info(f"PDF Extraction: Extracted {len(text)} characters.")
        if not text:
             return "Empty PDF text extracted. Maybe it's a scanned image?"
        return text
    except Exception as e:
        logging.error(f"PDF Extraction Error: {e}")
        return f"Error extracting PDF: {str(e)}"

def extract_text_from_docx(file_obj):
    try:
        doc = docx.Document(file_obj)
        text = ""
        for para in doc.paragraphs:
            text += para.text + "\n"
        return text
    except Exception as e:
        return f"Error extracting Docx: {str(e)}"

def extract_text_from_youtube(video_url):
    try:
        video_id = None
        parsed_url = urllib.parse.urlparse(video_url)
        
        if parsed_url.hostname == 'youtu.be':
            video_id = parsed_url.path[1:]
        elif parsed_url.hostname in ('www.youtube.com', 'youtube.com'):
            if parsed_url.path == '/watch':
                p = urllib.parse.parse_qs(parsed_url.query)
                if 'v' in p:
                    video_id = p['v'][0]
        
        if not video_id:
             return "Error: Could not extract Video ID. Please check the URL format."

        # Detected library requires instantiation and uses .fetch() returning objects
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)
        
        # Check if transcript is list of objects with .text attribute
        text_content = " ".join([entry.text for entry in transcript])
        
        logging.info(f"YouTube Extraction: Extracted {len(text_content)} characters.")
        return text_content
    except Exception as e:
        logging.error(f"YouTube Extraction Error: {e}")
        return f"Error extracting YouTube transcript: {str(e)}"

def extract_text_from_video(video_path):
    try:
        logging.info(f"Video Extraction: Uploading {video_path}...")
        video_file = genai.upload_file(path=video_path)
        logging.info(f"Video Extraction: Uploaded as {video_file.name}")

        # Wait for processing
        while video_file.state.name == "PROCESSING":
            logging.info("Video Extraction: Processing...")
            time.sleep(2)
            video_file = genai.get_file(video_file.name)

        if video_file.state.name == "FAILED":
            logging.error("Video Extraction: File processing failed.")
            return "Error: Video processing failed."

        logging.info("Video Extraction: Generation content...")
        # Using a model that supports multimodal input
        # Switching to gemini-2.0-flash to avoid potential quota limits on the latest alias (2.5)
        # Using a model that supports multimodal input
        # Switching to gemini-2.0-flash-lite to avoid potential quota limits
        model = genai.GenerativeModel('gemini-flash-latest')
        
        response = retry_api_call(
            model.generate_content,
            ["Transcribe the audio from this video file verbatim. Ignore visual descriptions unless text is displayed on screen.", video_file],
            request_options={"timeout": 600}
        )
        
        transcript = response.text
        logging.info(f"Video Extraction: Extracted {len(transcript)} characters.")
        
        # Cleanup
        genai.delete_file(video_file.name)
        logging.info("Video Extraction: Deleted remote file.")
        
        return transcript

    except Exception as e:
        logging.error(f"Video Extraction Error: {e}")
        return f"Error extracting video content: {str(e)}"

def summarize_text(text, length='medium', format='paragraph', tone='standard'):
    logging.info(f"Summarize Request: Length={length}, Format={format}, Tone={tone}, Input text length {len(text)} characters.")
    if not text or not text.strip():
        return "No text provided to summarize."
    
    # Check if the text is actually an error message from extraction
    if text.startswith("Error"):
        logging.warning(f"Aborting summarization due to extraction error: {text}")
        return text
    
    if not api_key:
        return "Google API Key not configured. Please set GOOGLE_API_KEY in .env file."

    try:
        # Switching to 'gemini-flash-latest' as it is a standard alias and likely available in free tier.
        # Switching to 'gemini-2.0-flash-lite' as it is a standard alias and likely available in free tier.
        model = genai.GenerativeModel('gemini-flash-latest')
        logging.info("Sending request to Gemini...")
        
        # Dynamic Prompt Construction based on User Preferences
        
        # Length Instruction
        length_instruction = "Provide a balanced summary, capturing main ideas without excessive detail."
        if length == 'short':
            length_instruction = "Keep the summary very concise and brief, focusing only on the absolute most critical core message."
        elif length == 'long':
            length_instruction = "Provide a detailed and extensive summary, covering all nuances, supporting arguments, and minor details."

        # Format Instruction
        format_instruction = "Format the output as coherent paragraphs with a narrative flow."
        if format == 'bullets':
            format_instruction = "Format the output primarily as a structured list of bullet points highlighting key information."

        # Tone Instruction
        tone_instruction = "Use a professional but accessible standard tone."
        if tone == 'academic':
            tone_instruction = "Use a formal, academic tone. Focus on research methodology, empirical evidence, theoretical frameworks, and critical analysis. Avoid colloquialisms."

        prompt = (
            f"You are an expert analyst. Your task is to provide a comprehensive summary of the provided text.\n"
            f"{length_instruction}\n"
            f"{format_instruction}\n"
            f"{tone_instruction}\n"
            "Format your response in Markdown/HTML friendly format with the following structure:\n\n"
            "## Title: [Create a relevant title]\n\n"
            "**Executive Summary**\n"
            "[Provide a concise opening summary]\n\n"
            "**Key Insights**\n"
            "[Provide the detailed insights based on the requested format (bullets or paragraphs)]\n\n"
            "**Conclusion**\n"
            "[Brief concluding thought]\n\n"
            f"TEXT TO SUMMARIZE:\n{text}"
        )
        
        response = retry_api_call(model.generate_content, prompt)
        summary = response.text
        
        logging.info(f"Gemini Summary Received: Length {len(summary)}")
        return summary

    except Exception as e:
        logging.error(f"Gemini Summarization failed: {e}")
        return f"Error summarizing with Gemini: {str(e)}"
