from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .models import UserData
from django.contrib.auth.decorators import login_required
import io
import difflib

from django.contrib import messages
from deep_translator import GoogleTranslator
from .plagiarism_api import detect_plagiarism

import re
import docx
import pdfplumber

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer


from docx import Document
from .services import paraphrase_text # New import reference




from django.utils.safestring import mark_safe

import nltk





try:
    from PyPDF2 import PdfReader
except Exception:
    PdfReader = None

def login_page(request):
    next_url = request.GET.get('next') or request.POST.get('next') or 'index'
    if request.method == 'POST':
        print("LOGIN POST:", dict(request.POST))   # debug - remove later
        email = (request.POST.get('email') or '').strip()
        password = request.POST.get('password') or ''
        if not email or not password:
            messages.error(request, "Please provide email and password.")
            return redirect('login')

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, "Email not found. Please register.")
            return redirect('register')

        if user.check_password(password):
            login(request, user)
            messages.success(request, "Login successful.")
            return redirect(next_url)
        messages.error(request, "Invalid credentials.")
        return redirect('login')

    return render(request, 'login_one.html', {'next': next_url})


def register_page(request):
    if request.method == 'POST':
        firstname = request.POST.get('firstname', '').strip()
        lastname = request.POST.get('lastname', '').strip()
        email = (request.POST.get('email') or '').strip()
        password1 = request.POST.get('password1') or ''
        password2 = request.POST.get('password2') or ''

        if not email or not password1:
            messages.error(request, "Email and password are required.")
            return redirect('register')

        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered. Please login.")
            return redirect('login')

        username = email.split('@')[0]
        # ensure unique username
        base = username
        i = 1
        while User.objects.filter(username=username).exists():
            username = f"{base}{i}"
            i += 1

        user = User.objects.create_user(username=username, email=email, password=password1)
        user.first_name = firstname
        user.last_name = lastname
        user.save()
        messages.success(request, "Registration successful! Please login now.")
        return redirect('login')

    return render(request, 'register.html')


@login_required(login_url='login')
def index(request):
    # show user details on the index page
    users = UserData.objects.all()
    return render(request, 'index.html', {'users': users})



def logout_user(request):
    logout(request)
    return redirect('login')




# simple admin section (optional)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin"
ADMIN_USER_ID = 1

def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('admin_username') or request.POST.get('username') or ''
        password = request.POST.get('admin_password') or request.POST.get('password') or ''
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            request.session['admin_logged_in'] = True
            request.session['admin_username'] = username
            request.session['admin_user_id'] = ADMIN_USER_ID
            return redirect('admin_home')
        messages.error(request, "Invalid admin credentials.")
    return render(request, 'admin/admin_login.html')


def admin_home(request):
    if not request.session.get('admin_logged_in'):
        return redirect('admin_login')
    users = UserData.objects.all()
    return render(request, 'admin/admin_home.html', {'users': users})


def admin_logout(request):
    request.session.pop('admin_logged_in', None)
    return redirect('admin_login')

from .models import Feedback

def feedback_view(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        message = request.POST.get("message")

        Feedback.objects.create(
            name=name,
            email=email,
            message=message
        )
        messages.success(request, "Thank you! Your feedback has been submitted.")
        return redirect('feedback')

    return render(request, "feedback.html")

def admin_feedback1(request):
    if not request.session.get('admin_logged_in'):
        return redirect('admin_login')

    feedbacks = Feedback.objects.all().order_by('-created_at')
    return render(request, 'admin/admin_feedback1.html', {'feedbacks': feedbacks})

def admin_userdetails(request):
    users = UserData.objects.all()  # OR User.objects.all() if using Django auth
    return render(request, 'admin/admin_userdetails.html', {'users': users})
    


def extract_pdf_text(file):
    """Extract text from a PDF file."""
    if not PdfReader:
        return ""

    try:
        reader = PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.strip()

    except Exception as e:
        print("PDF ERROR:", e)
        return ""


def extract_docx_text(file):
    """Extract text from a DOCX file."""
    if not docx:
        return ""

    try:
        document = docx.Document(file)
        text = "\n".join([p.text for p in document.paragraphs])
        return text.strip()

    except Exception as e:
        print("DOCX ERROR:", e)
        return ""


def extract_text_file(file):
    """Extract text from a plain TXT file."""
    try:
        return file.read().decode("utf-8", errors="ignore").strip()
    except:
        return ""




from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
import json

@ensure_csrf_cookie
def translate_view(request):
    print("DEBUG: translate_view called", request.method)
    if request.method == 'POST':
        # Handle AJAX request
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
                source_text = data.get('source_text', '').strip()
                src_lang = data.get('src_lang') or 'auto'
                dest_lang = data.get('dest_lang') or 'en'
            except json.JSONDecodeError:
                 # Fallback for form data if needed, though js will send json
                source_text = request.POST.get('source_text', '').strip()
                src_lang = request.POST.get('src_lang') or 'auto'
                dest_lang = request.POST.get('dest_lang') or 'en'

            if not source_text:
                 return JsonResponse({'status': 'error', 'message': 'No text provided'}, status=400)

            try:
                translated_text = GoogleTranslator(source=src_lang, target=dest_lang).translate(source_text)
                return JsonResponse({'status': 'success', 'translated_text': translated_text})
            except Exception as e:
                return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

        # Handle standard form POST (fallback/legacy)
        source_text = request.POST.get('source_text', '').strip()
        src_lang = request.POST.get('src_lang') or 'auto'
        dest_lang = request.POST.get('dest_lang') or 'en'

        try:
            translated_text = GoogleTranslator(source=src_lang, target=dest_lang).translate(source_text)
        except Exception as e:
            translated_text = f"Error: {e}"

        context = {
            'source_text': source_text,
            'translated_text': translated_text,
            'src_lang': src_lang,
            'dest_lang': dest_lang,
        }
        return render(request, 'translate.html', context)

    # GET request
    return render(request, 'translate.html')

  # Optional: if you plan to use AI summarization

def summarize_view(request):
    """
    Renders the summarizer page and processes the POST request for summarization.
    """
    summary = ''
    text = ''
    summary_type = ''
    language = ''

    if request.method == 'POST':
        text = request.POST.get('source_text', '').strip()
        summary_type = request.POST.get('summary_type', 'short')
        language = request.POST.get('language', 'auto')

        if not text:
            messages.error(request, "Please enter text to summarize.")
        else:
            try:
                # 🔹 Option 1: Dummy text summarization (basic)
                if summary_type == 'short':
                    summary = text[:200] + "..." if len(text) > 200 else text
                elif summary_type == 'medium':
                    summary = text[:400] + "..." if len(text) > 400 else text
                else:
                    summary = text

                # 🔹 (Optional) If you installed HuggingFace:
                # summarizer = pipeline("summarization")
                # summary = summarizer(text, max_length=130, min_length=30, do_sample=False)[0]['summary_text']

            except Exception as e:
                summary = f"Error: {e}"

    return render(request, 'summarizer.html', {
        'summary': summary,
        'text': text,
        'summary_type': summary_type,
        'language': language,
    })


# Optional imports (install if needed)
try:
    from PyPDF2 import PdfReader
except Exception:
    PdfReader = None

try:
    import docx
except ImportError:
    docx = None

def summarize_view(request):
    """
    Renders the summarizer page and processes the POST request for text/doc/audio summarization.
    """
    summary = ''
    text = ''
    summary_type = ''
    language = ''

    if request.method == 'POST':
        # Get data from form
        text = request.POST.get('source_text', '').strip()
        summary_type = request.POST.get('summary_type', 'short')
        language = request.POST.get('language', 'auto')

        # Handle file upload
        uploaded = request.FILES.get('fileInput')
        if uploaded:
            file_name = uploaded.name.lower()

            # 🔹 Handle text files
            if file_name.endswith('.txt'):
                text = uploaded.read().decode('utf-8', errors='ignore')

            # 🔹 Handle PDF files
            elif file_name.endswith('.pdf') and PdfReader is not None:
                try:
                    reader = PdfReader(uploaded)
                    pages = [p.extract_text() or '' for p in reader.pages]
                    text = "\n".join(pages).strip()
                except Exception as e:
                    messages.error(request, f"Failed to read PDF: {e}")

            # 🔹 Handle Word documents
            elif file_name.endswith('.docx') and docx is not None:
                try:
                    doc = docx.Document(uploaded)
                    text = "\n".join([p.text for p in doc.paragraphs])
                except Exception as e:
                    messages.error(request, f"Failed to read DOCX: {e}")

            # 🔹 Handle audio (placeholder)
            elif file_name.endswith(('.mp3', '.wav')):
                messages.info(request, "Audio upload received — speech-to-text not implemented yet.")
            
            else:
                messages.warning(request, "Unsupported file format. Please upload .txt, .pdf, .docx, .mp3, or .wav")

        # Now summarize if text is available
        if not text:
            messages.error(request, "Please provide text or upload a valid file.")
        else:
            try:
                # 🔹 Simple dummy summarization
                if summary_type == 'short':
                    summary = text[:200] + "..." if len(text) > 200 else text
                elif summary_type == 'medium':
                    summary = text[:400] + "..." if len(text) > 400 else text
                else:
                    summary = text
            except Exception as e:
                summary = f"Error during summarization: {e}"

    # Return page
    return render(request, 'summarizer.html', {
        'summary': summary,
        'text': text,
        'summary_type': summary_type,
        'language': language,
    })

# Optional: for advanced NLP paraphrasing
# from transformers import pipeline








# Download sentence tokenizer


nltk.download('punkt')
nltk.download('punkt_tab')


# Load SBERT model once (fast & accurate)
model = SentenceTransformer('all-MiniLM-L6-v2')


# -------------------------------------------------------
# CLEAN TEXT
# -------------------------------------------------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# -------------------------------------------------------
# FILE TEXT EXTRACTION
# -------------------------------------------------------
def extract_text_from_file(file):
    filename = file.name.lower()

    # PDF
    if filename.endswith(".pdf"):
        try:
            text = ""
            with pdfplumber.open(file) as pdf:
                for page in pdf.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            return text
        except:
            return ""

    # DOCX
    elif filename.endswith(".docx"):
        try:
            doc = docx.Document(file)
            return "\n".join(p.text for p in doc.paragraphs)
        except:
            return ""

    # TXT
    else:
        try:
            return file.read().decode("utf-8")
        except:
            return ""


# -------------------------------------------------------
# HIGH ACCURACY PLAGIARISM CALCULATOR
# -------------------------------------------------------
def calculate_plagiarism(reference_texts, input_text):

    if not input_text.strip():
        return 0.0

    # Clean text
    input_text = clean_text(input_text)
    reference_texts = [clean_text(t) for t in reference_texts]

    # Sentence tokenization
    sentences = nltk.sent_tokenize(input_text)
    if not sentences:
        sentences = [input_text]

    sbert_scores = []
    tfidf_scores = []

    # Pre-calc embeddings for references
    ref_embeddings = model.encode(reference_texts)

    # Sentence-wise analysis
    for sentence in sentences:

        # ---- SBERT semantic similarity ----
        sent_emb = model.encode([sentence])[0]
        sem_scores = [
            cosine_similarity([sent_emb], [ref_emb])[0][0]
            for ref_emb in ref_embeddings
        ]
        sbert_scores.append(max(sem_scores))

        # ---- TF-IDF exact/near copy detection ----
        tfidf = TfidfVectorizer(ngram_range=(1, 3)).fit_transform(
            [sentence] + reference_texts
        )
        tfidf_matrix = tfidf.toarray()

        exact_scores = []
        for i in range(1, len(reference_texts) + 1):
            score = cosine_similarity(
                [tfidf_matrix[0]], [tfidf_matrix[i]]
            )[0][0]
            exact_scores.append(score)

        tfidf_scores.append(max(exact_scores))

    # Weighted final score: 70% semantic + 30% n-gram
    final_score = (
        (max(sbert_scores) * 0.7) +
        (max(tfidf_scores) * 0.3)
    ) * 100

    return round(final_score, 2)


# -------------------------------------------------------
# DJANGO VIEW
# -------------------------------------------------------
def plagiarism_checker(request):
    input_text = ""
    result = None
    word_count = 0

    if request.method == "POST":

        # Get text from textarea
        input_text = request.POST.get("user_text", "")

        # File uploaded?
        uploaded_file = request.FILES.get("file_upload")
        if uploaded_file:
            input_text = extract_text_from_file(uploaded_file)

        # Reference texts (replace with DB later)
        reference_texts = [
            "This is sample content for plagiarism checking.",
            "Machine learning is transforming the modern world.",
            "Django is a high-level Python web framework.",
            "Artificial intelligence systems can analyze text efficiently.",
            "Neural networks learn patterns from large datasets."
        ]

        # Run final plagiarism engine
        result = calculate_plagiarism(reference_texts, input_text)

        # Word count
        word_count = len(input_text.split())

    return render(request, "plagiarism.html", {
        "input_text": input_text,
        "result": result,
        "word_count": word_count,
    })




    # ---------------------------
    # ORIGINAL PARAPHRASER REPLACEMENT
    # ---------------------------

def paraphraser_view(request):
    result = None
    input_text = ""
    selected_tone = "standard"
    
    if request.method == "POST":
        input_text = request.POST.get("text", "")
        selected_tone = request.POST.get("tone", "standard")
        uploaded_file = request.FILES.get('file')

        if uploaded_file:
            try:
                if uploaded_file.name.endswith('.txt'):
                    input_text = uploaded_file.read().decode('utf-8')
                elif uploaded_file.name.endswith('.docx'):
                    doc = docx.Document(uploaded_file)
                    input_text = "\n".join([para.text for para in doc.paragraphs])
                elif uploaded_file.name.endswith('.pdf'):
                    if PdfReader:
                        reader = PdfReader(uploaded_file)
                        input_text = ""
                        for page in reader.pages:
                            input_text += page.extract_text() + "\n"
                    else:
                         input_text = "PDF reading not supported (library missing)."

            except Exception as e:
                input_text = f"Error reading file: {e}"

        if input_text:
            result = paraphrase_text(input_text, selected_tone)
            
    return render(request, "paraphraser.html", {
        "result": result,
        "input_text": input_text,
        "selected_tone": selected_tone,
        "tones": [
            "Standard", "Academic", "Fluency", "Formal", 
            "Simple", "Creative", "Short", "Expanded"
        ]
    })


    # Load paraphrasing model
# --- paste after your other imports ---


# Lazy model cache
#_PARA = {"tokenizer": None, "model": None, "name": "Vamsi/T5_Paraphrase_Paws"}


    """
    Renders paraphrase UI and handles POST from the front-end.
    Expects: input_text, mode, synonyms_level
    """
    context = {
        "modes": list(MODE_PROMPTS.keys()),
    }

    if request.method == "POST":
        input_text = request.POST.get("input_text", "").strip()
        mode = request.POST.get("mode", "standard")
        try:
            synonyms_level = int(request.POST.get("synonyms_level", 5))
        except:
            synonyms_level = 5

        if not input_text:
            messages.warning(request, "Please enter text to paraphrase.")
            context.update({"input_text": "", "paraphrased_text": "", "paraphrased_html": ""})
            return render(request, "paraphraser.html", context)

        try:
            paraphrased = generate_paraphrase(input_text, mode=mode, synonyms_level=synonyms_level)
        except Exception as e:
            messages.error(request, f"Paraphrasing failed: {e}")
            return render(request, "paraphraser.html", {"input_text": input_text})

        paraphrased_html = diff_highlight(input_text, paraphrased)

        context.update({
            "input_text": input_text,
            "paraphrased_text": paraphrased,
            "paraphrased_html": paraphrased_html,
            "selected_mode": mode,
            "synonyms_level": synonyms_level,
        })
        return render(request, "paraphraser.html", context)

    # GET
    return render(request, "paraphraser.html", context)



