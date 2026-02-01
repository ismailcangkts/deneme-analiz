from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _

class School(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class User(AbstractUser):
    class Role(models.TextChoices):
        SCHOOL_ADMIN = 'school_admin', _('School Admin')
        OPERATOR = 'operator', _('Operator')
        STUDENT = 'student', _('Student')
        SYSTEM_ADMIN = 'system_admin', _('System Admin')

    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, related_name='users')
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.SYSTEM_ADMIN
        super().save(*args, **kwargs)

class Classroom(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='classrooms')
    name = models.CharField(max_length=50) # e.g. "12-A"
    grade_level = models.IntegerField(default=12)

    class Meta:
        unique_together = ('school', 'name')

    def __str__(self):
        return f"{self.school.name} - {self.name}"

class Student(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='students')
    classroom = models.ForeignKey(Classroom, on_delete=models.SET_NULL, null=True, related_name='students')
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_no = models.CharField(max_length=20)
    
    class Meta:
        unique_together = ('school', 'student_no')

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.student_no})"

class Exam(models.Model):
    class ExamType(models.TextChoices):
        TYT = 'TYT', 'TYT'
        AYT = 'AYT', 'AYT'

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='exams')
    name = models.CharField(max_length=255)
    exam_type = models.CharField(max_length=10, choices=ExamType.choices)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.exam_type})"

class Question(models.Model):
    class Status(models.TextChoices):
        UPLOADED = 'uploaded', 'Uploaded'
        PROCESSED = 'processed', 'Processed'
        TAGGED = 'tagged', 'Tagged'
        FAILED = 'failed', 'Failed'

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    number = models.IntegerField()
    image_raw_url = models.CharField(max_length=500)
    image_processed_url = models.CharField(max_length=500, blank=True, null=True)
    correct_choice = models.CharField(max_length=5, blank=True, null=True) # A, B, C, D, E
    extracted_text = models.TextField(blank=True, null=True)
    choices_json = models.JSONField(blank=True, null=True)
    tag_node_id = models.CharField(max_length=50, blank=True, null=True)
    tag_confidence = models.FloatField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPLOADED)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['number']
        unique_together = ('exam', 'number')

    def __str__(self):
        return f"{self.exam.name} - Q{self.number}"

from pgvector.django import VectorField

class CurriculumNode(models.Model):
    class ExamType(models.TextChoices):
        TYT = 'TYT', 'TYT'
        AYT = 'AYT', 'AYT'

    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    exam_type = models.CharField(max_length=10, choices=ExamType.choices)
    subject = models.CharField(max_length=100) # e.g. Matematik
    topic = models.CharField(max_length=255) # e.g. Fonksiyonlar
    subtopic = models.CharField(max_length=255, blank=True, null=True) # e.g. Fonksiyon Grafikleri
    code = models.CharField(max_length=50, unique=True) # e.g. MAT-TYT-001
    embedding = VectorField(dimensions=1536, null=True, blank=True) # 1536 for OpenAI Ada-002 compatibility

    def __str__(self):
        return f"[{self.code}] {self.topic} - {self.subtopic or ''}"

class StudentAnswer(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='student_answers')
    marked_choice = models.CharField(max_length=5, blank=True, null=True) # A, B, C... or empty
    is_correct = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('student', 'question')

    def __str__(self):
        return f"{self.student} - {self.question}: {self.marked_choice}"

class QuestionStat(models.Model):
    question = models.OneToOneField(Question, on_delete=models.CASCADE, related_name='stats')
    difficulty = models.FloatField(default=0.0)
    sdo = models.FloatField(default=0.0) # Discrimination Index
    
    def __str__(self):
        return f"{self.question} (Diff: {self.difficulty}, SDO: {self.sdo})"

class StudentNodeStat(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='node_stats')
    node = models.ForeignKey(CurriculumNode, on_delete=models.CASCADE)
    attempts = models.IntegerField(default=0)
    correct = models.IntegerField(default=0)
    wrong = models.IntegerField(default=0)
    blank = models.IntegerField(default=0)
    mastery = models.FloatField(default=0.0) # 0.0 to 1.0
    priority = models.FloatField(default=0.0) # Calculated priority score
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'node')

class ClassroomNodeStat(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='node_stats')
    node = models.ForeignKey(CurriculumNode, on_delete=models.CASCADE)
    avg_mastery = models.FloatField(default=0.0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('classroom', 'node')

class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=255)
    details = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} ({self.timestamp})"
