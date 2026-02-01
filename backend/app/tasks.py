import io
import os
from celery import shared_task
from PIL import Image, ImageOps
import pytesseract
from django.conf import settings
from django.db.models import Avg
from app.models import (
    Question, StudentAnswer, QuestionStat, 
    StudentNodeStat, ClassroomNodeStat, CurriculumNode, Student
)
from app.services.minio_client import minio_client

# Ensure we can find tesseract if it's in a standard path, otherwise assume it's in PATH
# pytesseract.pytesseract.tesseract_cmd = r'/usr/local/bin/tesseract' 

import pdf2image

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def preprocess_image(self, question_id):
    try:
        question = Question.objects.get(id=question_id)
        
        # 1. Download image
        raw_url = question.image_raw_url
        bucket_name = minio_client.bucket_name
        
        parts = raw_url.split(f"/{bucket_name}/")
        if len(parts) < 2:
            raise ValueError(f"Invalid URL format: {raw_url}")
        
        object_name = parts[1]
        
        response = minio_client.s3.get_object(Bucket=bucket_name, Key=object_name)
        file_content = response['Body'].read()
        
        # 2. Process File
        # Check if PDF
        if object_name.lower().endswith('.pdf'):
            # Convert first page to image
            images = pdf2image.convert_from_bytes(file_content, first_page=1, last_page=1)
            if not images:
                raise ValueError("Could not convert PDF to image")
            image = images[0]
        else:
            # Standard Image
            image = Image.open(io.BytesIO(file_content))
        
        # Convert to Grayscale
        gray_image = ImageOps.grayscale(image)
        
        # Save to buffer (Always as JPEG for processed)
        output_buffer = io.BytesIO()
        gray_image.save(output_buffer, format='JPEG')
        output_buffer.seek(0)
        
        # 3. Upload processed image
        # Change extension to .jpg if it was pdf
        base_name = object_name.rsplit('.', 1)[0]
        processed_object_name = f"{base_name}_processed.jpg"
        
        processed_url = minio_client.upload_file(output_buffer, processed_object_name)
        
        # 4. Update Question
        question.image_processed_url = processed_url
        question.status = Question.Status.PROCESSED
        question.save()
        
        return question.id
        
    except Exception as e:
        if 'question' in locals():
            question.status = Question.Status.FAILED
            question.error_message = f"Preprocess error: {str(e)}"
            question.save()
        raise e

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def extract_text(self, question_id):
    try:
        question = Question.objects.get(id=question_id)
        
        # Download processed image (or raw if processed missing)
        target_url = question.image_processed_url or question.image_raw_url
        parts = target_url.split(f"/{minio_client.bucket_name}/")
        object_name = parts[1]
        
        response = minio_client.s3.get_object(Bucket=minio_client.bucket_name, Key=object_name)
        file_content = response['Body'].read()
        
        image = Image.open(io.BytesIO(file_content))
        
        # OCR
        text = pytesseract.image_to_string(image, lang='eng+tur') # Assuming Turkish/English
        
        question.extracted_text = text
        # question.status = Question.Status.TAGGED # Or keep as PROCESSED? Let's verify requirement. 
        # Requirement said: "extracted_text (nullable), choices_json (nullable)"
        # Status list: uploaded/processed/tagged/failed. 
        # Typically OCR is part of processing. Tagging is classification. 
        # I'll leave status as PROCESSED, tagging comes later.
        question.save()
        
        return question.id

    except Exception as e:
        question.status = Question.Status.FAILED
        question.error_message = f"OCR error: {str(e)}"
        question.save()
        raise e

from app.services.tagging_service import tagging_service

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def tag_question(self, question_id):
    try:
        question = Question.objects.get(id=question_id)
        
        # Use service to predict
        tag, confidence = tagging_service.predict_tag(question.extracted_text)
        
        question.tag_node_id = tag
        question.tag_confidence = confidence
        question.status = Question.Status.TAGGED
        question.save()
        
        return question.id

    except Exception as e:
        question.status = Question.Status.FAILED
        question.error_message = f"Tagging error: {str(e)}"
        question.save()
        raise e

@shared_task(bind=True)
def compute_reports(self, exam_id):
    """
    Calculates statistics for an Exam.
    1. Question Difficulty & SDO
    2. Student Topic Performance (Node Mastery)
    3. Classroom Topic Performance
    """
    questions = Question.objects.filter(exam_id=exam_id)
    
    # 1. Calculate Question Stats
    for q in questions:
        answers = StudentAnswer.objects.filter(question=q)
        total = answers.count()
        if total == 0:
            continue
            
        correct_count = answers.filter(is_correct=True).count()
        difficulty = correct_count / total
        
        # SDO (Simplified): (Upper Group Correct - Lower Group Correct) / Group Size
        # Getting upper 27% and lower 27% by total exam score is expensive here. 
        # Using simplified Point Biserial or just skipping complex SDO for MVP.
        # Let's use a very simple proxy: variance-like
        sdo = 0.5 # Placeholder for complex calculation
        
        QuestionStat.objects.update_or_create(
            question=q,
            defaults={'difficulty': difficulty, 'sdo': sdo}
        )

    # 2. Update Student Node Stats (Aggregation)
    # Get all students who participated
    student_ids = StudentAnswer.objects.filter(question__exam_id=exam_id).values_list('student_id', flat=True).distinct()
    
    for student_id in student_ids:
        # Get answers for this exam grouped by node (via question tag)
        # Assuming question.tag_node_id maps to CurriculumNode.code
        
        # We need to process all answers for this student, potentially across exams if we want cumulative stats.
        # Sprint says 'compute reports(exam_id)', implying stats for this exam or cumulative update triggered by exam.
        # Let's update cumulative stats based on new data.
        
        answers = StudentAnswer.objects.filter(student_id=student_id, question__exam_id=exam_id)
        
        node_cache = {} # code -> {correct, wrong, blank, total}

        for ans in answers:
            code = ans.question.tag_node_id
            if not code or code == 'UNKNOWN':
                continue
                
            if code not in node_cache:
                node_cache[code] = {'correct': 0, 'wrong': 0, 'blank': 0}
            
            if ans.is_correct:
                node_cache[code]['correct'] += 1
            elif not ans.marked_choice:
                node_cache[code]['blank'] += 1
            else:
                node_cache[code]['wrong'] += 1

        for code, stats in node_cache.items():
            try:
                node = CurriculumNode.objects.get(code=code)
            except CurriculumNode.DoesNotExist:
                continue

            # Update StudentNodeStat (Incremental or Recalculate?)
            # Valid approach: Fetch existing, add new stats.
            
            obj, created = StudentNodeStat.objects.get_or_create(
                student_id=student_id,
                node=node
            )
            
            obj.attempts += (stats['correct'] + stats['wrong'] + stats['blank'])
            obj.correct += stats['correct']
            obj.wrong += stats['wrong']
            obj.blank += stats['blank']
            
            if obj.attempts > 0:
                obj.mastery = obj.correct / obj.attempts
            
            # Priority: (1 - mastery) * importance (weight)
            # Assuming weight=1 for now.
            obj.priority = (1.0 - obj.mastery) * 10
            
            obj.save()

    # 3. Update Classroom Node Stats
    # Aggregate from StudentNodeStat
    # Filter students in this exam's school/classroom? 
    # Usually we do this per classroom. 
    # Let's iterate classrooms affected by this exam.
    
    classroom_ids = Student.objects.filter(id__in=student_ids).values_list('classroom_id', flat=True).distinct()
    
    for cls_id in classroom_ids:
        if not cls_id: continue
        
        # Taking all nodes that have stats for students in this class
        nodes = CurriculumNode.objects.filter(studentnodestat__student__classroom_id=cls_id).distinct()
        
        for node in nodes:
            stats = StudentNodeStat.objects.filter(student__classroom_id=cls_id, node=node)
            avg_mastery = stats.aggregate(Avg('mastery'))['mastery__avg'] or 0.0
            
            ClassroomNodeStat.objects.update_or_create(
                classroom_id=cls_id,
                node=node,
                defaults={'avg_mastery': avg_mastery}
            )

    # 3. Update Classroom Node Stats
    # ... existing code ...
    # (Rest of compute_reports)
    
    return f"Report computed for Exam {exam_id}"

from app.services.karne_parser import karne_parser

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def process_karne(self, exam_id, object_name):
    """
    Downloads karne image from MinIO and processes it.
    """
    try:
        bucket_name = minio_client.bucket_name
        response = minio_client.s3.get_object(Bucket=bucket_name, Key=object_name)
        # response['Body'] is a StreamingBody, works like a file
        
        result = karne_parser.parse_and_save(exam_id, response['Body'])
        
        # Trigger report re-calc for this exam?
        # compute_reports.delay(exam_id) 
        
        return result
    except Exception as e:
        print(f"Karne processing failed: {e}")
        raise e
