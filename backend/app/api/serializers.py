from rest_framework import serializers
from app.models import School, User, Classroom, Student, Exam, Question, StudentAnswer

class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name', 'email', 'role', 'school', 'password')
    
    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

class ClassroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classroom
        fields = '__all__'
        read_only_fields = ['school']

class StudentSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source='user', read_only=True)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)
    
    class Meta:
        model = Student
        fields = ['id', 'student_no', 'classroom', 'first_name', 'last_name', 'user_details', 'school']
        read_only_fields = ['school']

    def create(self, validated_data):
        first_name = validated_data.pop('first_name')
        last_name = validated_data.pop('last_name')
        student_no = validated_data.get('student_no')
        
        # Create User
        user = User.objects.create_user(
            username=student_no,  # Use student_no as username
            password='123',       # Default password
            first_name=first_name,
            last_name=last_name,
            role=User.Role.STUDENT,
            school=validated_data.get('school') # School is added in perform_create of ViewSet, but here we might rely on the context or explicit passing if not careful. 
            # Actually ViewSet calls serializer.save(school=...). validated_data will have school if passed to save()
        )
        
        student = Student.objects.create(user=user, **validated_data)
        return student

class ExamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exam
        fields = '__all__'
        read_only_fields = ['school', 'created_at']

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = '__all__'
