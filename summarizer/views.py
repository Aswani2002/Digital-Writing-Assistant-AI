from django.shortcuts import render
from .forms import SummarizeForm
from .utils import extract_text_from_pdf, extract_text_from_docx, summarize_text, extract_text_from_youtube, extract_text_from_video
import os
import tempfile
import shutil

def index(request):
    summary = None
    original_text = None
    
    if request.method == 'POST':
        form = SummarizeForm(request.POST, request.FILES)
        if form.is_valid():
            text = form.cleaned_data.get('text')
            file = form.cleaned_data.get('file')
            youtube_url = form.cleaned_data.get('youtube_url')

            if file:
                ext = os.path.splitext(file.name)[1].lower()
                if ext == '.pdf':
                    extracted = extract_text_from_pdf(file)
                elif ext == '.docx':
                    extracted = extract_text_from_docx(file)
                elif ext == '.txt':
                    extracted = file.read().decode('utf-8')
                elif ext in ['.mp4', '.mpeg', '.mov', '.avi', '.mp3', '.wav']:
                    # Save to temp file for Gemini upload
                    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as temp_file:
                        for chunk in file.chunks():
                            temp_file.write(chunk)
                        temp_file_path = temp_file.name
                    
                    try:
                        extracted = extract_text_from_video(temp_file_path)
                    finally:
                         # Ensure cleanup
                         if os.path.exists(temp_file_path):
                             os.remove(temp_file_path)
                else:
                    extracted = "Unsupported file type."
                
                # If we have text input AND file, user might want to prioritize one, 
                # but let's assume file overrides text or we just use extracted.
                # Logic: if file is present, use file content.
                original_text = extracted
            elif youtube_url:
                original_text = extract_text_from_youtube(youtube_url)
            elif text:
                original_text = text
            
            if original_text:
                length = form.cleaned_data.get('summary_length')
                format = form.cleaned_data.get('summary_format')
                tone = form.cleaned_data.get('summary_tone')
                summary = summarize_text(original_text, length=length, format=format, tone=tone)
                
    else:
        form = SummarizeForm()

    error = None
    if summary and summary.startswith("Error"):
        error = summary
        summary = None

    return render(request, 'summarizer/index.html', {
        'form': form,
        'summary': summary,
        'original_text': original_text,
        'error': error
    })

