import tempfile
from pathlib import Path
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .logic import extract_text, score_resume

@csrf_exempt
def upload_resume(request):
    """POST a single resume file → returns score JSON"""
    if request.method != "POST":
        return JsonResponse({"error":"Use POST with form-data 'resume'"}, status=400)

    f = request.FILES.get("resume")
    if not f:
        return JsonResponse({"error":"No file uploaded"}, status=400)

    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.name).suffix) as tmp:
        tmp.write(f.read())
        tmp_path = Path(tmp.name)

    text = extract_text(tmp_path)
    result = score_resume(text)
    tmp_path.unlink(missing_ok=True)

    return JsonResponse(result)

@csrf_exempt
def result_score(request):
    """POST multiple resumes (form-data 'resumes') → returns list"""
    if request.method != "POST":
        return JsonResponse({"error":"Use POST with form-data 'resumes'"}, status=400)

    files = request.FILES.getlist("resumes")
    results = []
    for f in files:
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.name).suffix) as tmp:
            tmp.write(f.read())
            tmp_path = Path(tmp.name)
        text = extract_text(tmp_path)
        results.append({"filename":f.name, **score_resume(text)})
        tmp_path.unlink(missing_ok=True)

    return JsonResponse({"results":results})

