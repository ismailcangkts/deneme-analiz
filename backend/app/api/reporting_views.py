from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from app.models import Student, Classroom, Exam, StudentNodeStat, ClassroomNodeStat, QuestionStat, StudentAnswer
from app.api.serializers import StudentSerializer, ClassroomSerializer, ExamSerializer
from django.db.models import Avg

class ReportViewSet(viewsets.ViewSet):
    
    @action(detail=False, url_path='student/(?P<student_id>\d+)')
    def student_report(self, request, student_id=None):
        try:
            student = Student.objects.get(id=student_id)
            exam_id = request.query_params.get('exam_id')
            
            # Fetch stats
            stats = StudentNodeStat.objects.filter(student=student)
            
            # Top 5 Priority Topics
            priority_topics = stats.order_by('-priority')[:5]
            
            # Format data
            topic_data = []
            for s in stats:
                topic_data.append({
                    'code': s.node.code,
                    'topic': s.node.topic,
                    'mastery': s.mastery,
                    'priority': s.priority,
                    'attempts': s.attempts
                })
                
            priority_data = []
            for s in priority_topics:
                # Find example questions for this topic if exam_id provided? 
                # For now just return topic info
                priority_data.append({
                    'topic': f"{s.node.topic} - {s.node.subtopic or ''}", 
                    'score': s.priority
                })

            return Response({
                'student': f"{student.user.first_name} {student.user.last_name}",
                'topics': topic_data,
                'priority_topics': priority_data
            })
            
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

    @action(detail=False, url_path='classroom/(?P<classroom_id>\d+)')
    def classroom_report(self, request, classroom_id=None):
        try:
            classroom = Classroom.objects.get(id=classroom_id)
            stats = ClassroomNodeStat.objects.filter(classroom=classroom).order_by('avg_mastery')
            
            data = []
            for s in stats:
                data.append({
                    'topic': s.node.topic,
                    'avg_mastery': s.avg_mastery
                })
                
            return Response({
                'classroom': classroom.name,
                'distribution': data
            })
        except Classroom.DoesNotExist:
            return Response({'error': 'Classroom not found'}, status=404)

    @action(detail=False, url_path='exam/(?P<exam_id>\d+)')
    def exam_report(self, request, exam_id=None):
        try:
            exam = Exam.objects.get(id=exam_id)
            q_stats = QuestionStat.objects.filter(question__exam=exam).select_related('question')
            
            questions = []
            for qs in q_stats:
                questions.append({
                    'number': qs.question.number,
                    'difficulty': qs.difficulty,
                    'sdo': qs.sdo,
                    'topic': qs.question.tag_node_id
                })
                
            return Response({
                'exam': exam.name,
                'questions': questions
            })
        except Exam.DoesNotExist:
            return Response({'error': 'Exam not found'}, status=404)
