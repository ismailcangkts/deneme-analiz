from rest_framework import viewsets, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import action, api_view, permission_classes, authentication_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from app.services.minio_client import minio_client
from app.models import School, User, Classroom, Student, Exam, Question
from app.api.serializers import (
    SchoolSerializer, UserSerializer, ClassroomSerializer, 
    StudentSerializer, ExamSerializer, QuestionSerializer
)
from app.api.permissions import IsSchoolAdmin, IsSchoolStaff, IsSystemAdmin
from django.db.models import Max
from celery import chain
from app.tasks import preprocess_image, extract_text, tag_question

@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    """
    Health check endpoint to verify backend status.
    """
    return Response({"ok": True})

# ... UserViewSet, SchoolViewSet, ClassroomViewSet, StudentViewSet ...

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'system_admin':
            return User.objects.all()
        # Users see only other users in their school
        return User.objects.filter(school=user.school)

class SchoolViewSet(viewsets.ModelViewSet):
    queryset = School.objects.all()
    serializer_class = SchoolSerializer
    permission_classes = [IsSystemAdmin]

class ClassroomViewSet(viewsets.ModelViewSet):
    queryset = Classroom.objects.all()
    serializer_class = ClassroomSerializer
    permission_classes = [IsSchoolStaff]

    def get_queryset(self):
        user = self.request.user
        if not user.school:
            return Classroom.objects.none()
        return Classroom.objects.filter(school=user.school)
    
    def perform_create(self, serializer):
        serializer.save(school=self.request.user.school)

class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsSchoolStaff]

    def get_queryset(self):
        user = self.request.user
        if not user.school:
            return Student.objects.none()
        return Student.objects.filter(school=user.school)
    
    def perform_create(self, serializer):
        serializer.save(school=self.request.user.school)

class ExamViewSet(viewsets.ModelViewSet):
    queryset = Exam.objects.all()
    serializer_class = ExamSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if not user.school:
            return Exam.objects.none()
        # Students can see exams, staff can edit
        return Exam.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.user.school)

    @action(detail=True, methods=['post'], url_path='result-docs/upload')
    def upload_result_doc(self, request, pk=None):
        """
        Uploads a Karne (Result Document) image/pdf.
        """
        exam = self.get_object()
        files = request.FILES.getlist('file')
        
        if not files:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)

        results = []
        for file_obj in files:
            try:
                # Upload to MinIO (temp location or organized)
                file_ext = file_obj.name.split('.')[-1]
                object_name = f"school_{exam.school.id}/exam_{exam.id}/results/{file_obj.name}"
                
                minio_client.upload_file(file_obj, object_name)
                
                # Trigger Task
                from app.tasks import process_karne
                process_karne.delay(exam.id, object_name)
                results.append(f"Queued: {file_obj.name}")
                
            except Exception as e:
                return Response({'error': str(e)}, status=500)

        return Response({'status': 'Files uploaded and processing started', 'files': results})

    # Deprecated/Removed manual actions set_answer_key etc... 
    # (Keeping them in code for now or removing? User said "komple kaldır". 
    # I will replace them with this method to be clean, or just append.)
    # I will overwite the manual methods with this new one to clean up.

    @action(detail=True, methods=['post'], url_path='result-docs/upload')
    def upload_result_doc(self, request, pk=None):
        """
        Uploads a Karne (Result Document) image/pdf.
        """
        exam = self.get_object()
        files = request.FILES.getlist('file')
        
        if not files:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)

        results = []
        for file_obj in files:
            try:
                # Upload to MinIO
                file_ext = file_obj.name.split('.')[-1]
                object_name = f"school_{exam.school.id}/exam_{exam.id}/results/{file_obj.name}"
                
                minio_client.upload_file(file_obj, object_name)
                
                # Trigger Task
                from app.tasks import process_karne
                process_karne.delay(exam.id, object_name)
                results.append(f"Queued: {file_obj.name}")
                
            except Exception as e:
                return Response({'error': str(e)}, status=500)

        return Response({'status': 'Files uploaded and processing started', 'files': results})

    @action(detail=True, methods=['post'], url_path='questions/upload', parser_classes=[MultiPartParser, FormParser], permission_classes=[AllowAny])
    def upload_questions(self, request, pk=None):
        import io
        import pdf2image
        from app.services.question_slicer import RoboflowQuestionSlicer
        import os
        
        exam = self.get_object()
        files = request.FILES.getlist('images')
        
        if not files:
            return Response({'error': 'No images provided'}, status=status.HTTP_400_BAD_REQUEST)

        # Always start from 1 as per user request
        # current_max = exam.questions.aggregate(Max('number'))['number__max'] or 0
        next_number = 1
        
        created_questions = []
        
        # Helper for Subject Mapping and Relative Numbering
        def get_subject_info(q_num, exam_type='TYT'):
            if exam_type == 'TYT':
                if 1 <= q_num <= 40: return '01_turkce', 'turkce', q_num
                if 41 <= q_num <= 45: return '02_tarih', 'tarih', q_num - 40
                if 46 <= q_num <= 50: return '03_cografya', 'cografya', q_num - 45
                if 51 <= q_num <= 55: return '04_felsefe', 'felsefe', q_num - 50
                if 56 <= q_num <= 60: return '05_din', 'din', q_num - 55
                if 61 <= q_num <= 90: return '06_matematik', 'matematik', q_num - 60
                if 91 <= q_num <= 100: return '07_geometri', 'geometri', q_num - 90
                if 101 <= q_num <= 107: return '08_fizik', 'fizik', q_num - 100
                if 108 <= q_num <= 114: return '09_kimya', 'kimya', q_num - 107
                if 115 <= q_num <= 120: return '10_biyoloji', 'biyoloji', q_num - 114
            return 'genel', 'soru', q_num

        def save_question_slice(image_bytes, page_name_hint):
            nonlocal next_number
            nonlocal created_questions
            
            # Use current next_number
            q_num = next_number
            next_number += 1
            
            folder_name, file_prefix, rel_num = get_subject_info(q_num, exam.exam_type)
            
            # Format: school_X/exam_Y/02_tarih/tarih-01.jpg
            # Added zero-padding (:02) to ensure correct sorting (01 before 10)
            filename = f"{file_prefix}-{rel_num:02}.jpg"
            object_name = f"school_{exam.school.id}/exam_{exam.id}/{folder_name}/{filename}"
            
            # Create a file-like object
            file_obj = io.BytesIO(image_bytes)
            file_obj.name = filename # For minio client mime guess
            
            # Upload to MinIO
            file_url = minio_client.upload_file(file_obj, object_name)
            
            # Create Question (Update if exists to match "Start from 1" logic)
            question, created = Question.objects.update_or_create(
                exam=exam,
                number=q_num,
                defaults={
                    'image_raw_url': file_url,
                    'status': Question.Status.UPLOADED,
                    'error_message': None
                }
            )
            created_questions.append(question)
            
            # Pipeline
            chain(preprocess_image.s(question.id) | extract_text.s() | tag_question.s()).apply_async()


        # Counter to track raw slices (1-based) to handle skipping specific ranges
        raw_slice_counter = 0

        for file_obj in files:
            try:
                # Check if PDF
                if file_obj.name.lower().endswith('.pdf'):
                    # Read PDF content
                    pdf_content = file_obj.read()
                    
                    # Convert ALL pages to images
                    try:
                        images = pdf2image.convert_from_bytes(pdf_content)
                    except Exception as e:
                        return Response({'error': f'PDF conversion failed for {file_obj.name}: {str(e)}'}, status=500)
                    
                    for page_idx, image in enumerate(images):
                        # Convert PIL Image to Bytes
                        img_byte_arr = io.BytesIO()
                        image.save(img_byte_arr, format='JPEG')
                        page_bytes = img_byte_arr.getvalue()
                        
                        # Roboflow PDF Processing
                        import tempfile
                        
                        # Save page image to temp file
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_page:
                            image.save(tmp_page, format='JPEG')
                            tmp_page_path = tmp_page.name
                        
                        try:
                            # Slice with Roboflow
                            slicer = RoboflowQuestionSlicer()
                            
                            with tempfile.TemporaryDirectory() as temp_output_dir:
                                sliced_paths = slicer.slice_image(tmp_page_path, temp_output_dir)
                                
                                for slice_path in sliced_paths:
                                    with open(slice_path, 'rb') as f:
                                        slice_bytes = f.read()
                                        
                                        # TODO: Roboflow returns pure image, no text yet.
                                        # We need to trust the order or OCR later.
                                        # For 'is_extra' logic, we might need a quick OCR check or just disable it for now.
                                        
                                        # Disabling 'is_extra' logic for now as Roboflow doesn't return text immediately without extra call.
                                        # Focusing on pure visual slicing.
                                        
                                        save_question_slice(slice_bytes, f"{file_obj.name}_p{page_idx}_{os.path.basename(slice_path)}")
                                        
                        finally:
                            if os.path.exists(tmp_page_path):
                                os.remove(tmp_page_path)

                else:
                    # Standard Image Upload
                    # Write to temp file for Roboflow
                    import tempfile
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_obj.name.split('.')[-1]}") as tmp:
                        for chunk in file_obj.chunks():
                            tmp.write(chunk)
                        tmp_path = tmp.name
                    
                    try:
                        # Slice with Roboflow
                        slicer = RoboflowQuestionSlicer()
                        
                        # Create a temp dir for slices
                        with tempfile.TemporaryDirectory() as temp_output_dir:
                            sliced_paths = slicer.slice_image(tmp_path, temp_output_dir)
                            
                            for slice_path in sliced_paths:
                                with open(slice_path, 'rb') as f:
                                    slice_bytes = f.read()
                                    save_question_slice(slice_bytes, os.path.basename(slice_path))
                    finally:
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)
                
            except Exception as e:
                # Log error but maybe continue? Or fail hard?
                # For now fail hard to let user know
                return Response({'error': f'Upload failed for file {file_obj.name}: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({'status': f'{len(created_questions)} questions uploaded/processing'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='calculate-reports')
    def calculate_reports(self, request, pk=None):
        from app.tasks import compute_reports
        exam = self.get_object()
        compute_reports.delay(exam.id)
        
        # Audit Log
        from app.models import AuditLog
        AuditLog.objects.create(
            user=request.user, 
            action="CALCULATE_REPORTS", 
            details={'exam_id': exam.id}
        )
        
        return Response({'status': 'Report calculation queued'})

class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        # Only show questions related to user's school
        user = self.request.user
        if not user.school:
            return Question.objects.none()
        return Question.objects.filter(exam__school=user.school)

    @action(detail=False, methods=['get'])
    def failed(self, request):
        """List all failed questions"""
        failed_questions = self.get_queryset().filter(status=Question.Status.FAILED)
        serializer = self.get_serializer(failed_questions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def reprocess(self, request, pk=None):
        question = self.get_object()
        
        # Reset status
        question.status = Question.Status.UPLOADED
        question.error_message = None
        question.save()
        
        # Trigger chain
        chain(preprocess_image.s(question.id) | extract_text.s() | tag_question.s()).apply_async()
        
        # Audit
        from app.models import AuditLog
        AuditLog.objects.create(
            user=request.user, 
            action="REPROCESS_QUESTION", 
            details={'question_id': question.id}
        )
        
        return Response({'status': 'Reprocessing started'})
