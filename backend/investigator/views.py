from pypdf import PdfReader
from docx import Document as DocxReader
from .calculator import calculate
from .web_search import search_web
from .investigator_service import execute_tools
from rest_framework.decorators import api_view, parser_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from .models import Document
from .serializers import DocumentSerializer
# Health check API
@api_view(['GET'])
def home(request):
    return Response({
        "message": "AI Smart Investigator Backend is running!",
        "status": "success"
    })
def extract_text_from_file(file):
    file_extension = file.name.split('.')[-1].lower()
    file.seek(0)
    if file_extension == 'pdf':
        pdf = PdfReader(file)
        text = ""

        for page in pdf.pages:
            text += page.extract_text() or ""

        return text
    elif file_extension == 'docx':
        doc = DocxReader(file)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"

        return text
    elif file_extension == 'txt':
        return file.read().decode('utf-8', errors='ignore')


    return ""
# Document upload API
@api_view(['POST'])
@parser_classes([MultiPartParser, FormParser])
def upload_document(request):
    serializer = DocumentSerializer(data=request.data)
    if serializer.is_valid():
        document=serializer.save()
        extracted_text = extract_text_from_file(document.file)
        document.extracted_text = extracted_text
        document.save()
        return Response({
            "message": "Document uploaded successfully!",
            "document": serializer.data,
             "extracted_text": extracted_text
        }, status=status.HTTP_201_CREATED)
    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
# Document list API
@api_view(['GET'])
def document_list(request):
    documents = Document.objects.all().order_by('-uploaded_at')
    serializer = DocumentSerializer(documents, many=True)
    return Response(serializer.data)

# Delete Document API
@api_view(['DELETE'])
def delete_document(request, document_id):

    try:
        document = Document.objects.get(id=document_id)

        # Delete the physical file from media storage
        if document.file:
            document.file.delete(save=False)

        # Delete the database record
        document.delete()

        return Response({
            "message": "Document deleted successfully!"
        }, status=status.HTTP_200_OK)

    except Document.DoesNotExist:
        return Response({
            "error": "Document not found."
        }, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def search_documents(request):

    query = request.query_params.get('q', '').strip()

    if not query:
        return Response(
            {"error": "Please provide a search query."},
            status=status.HTTP_400_BAD_REQUEST
        )

    documents = Document.objects.filter(
        extracted_text__icontains=query
    )

    results = []

    for document in documents:
        results.append({
            "document_id": document.id,
            "title": document.title,
            "matched_content": document.extracted_text
        })

    return Response({
        "query": query,
        "results": results
    })
@api_view(['GET'])
def calculator_api(request):

    expression = request.query_params.get('expression', '').strip()

    if not expression:
        return Response(
            {"error": "Please provide a mathematical expression."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        result = calculate(expression)

        return Response({
            "expression": expression,
            "result": result
        })

    except ValueError as error:
        return Response(
            {"error": str(error)},
            status=status.HTTP_400_BAD_REQUEST
        )
@api_view(['GET'])
def web_search_api(request):

    query = request.query_params.get('q', '').strip()

    if not query:
        return Response(
            {"error": "Please provide a search query."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        results = search_web(query)

        return Response({
            "query": query,
            "results": results
        })

    except RuntimeError as error:
        return Response(
            {"error": str(error)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
@api_view(['POST'])
def investigate(request):

    question = request.data.get('question', '').strip()

    if not question:
        return Response(
            {"error": "Please enter a question."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        result = execute_tools(question)

        return Response(result, status=status.HTTP_200_OK)

    except Exception as error:
        return Response(
            {"error": str(error)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )