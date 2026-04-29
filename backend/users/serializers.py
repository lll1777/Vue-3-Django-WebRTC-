from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import StudentProfile, TeacherProfile

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'role', 'password', 'password_confirm']

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError("密码不匹配")
        return data

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        
        if user.is_student:
            StudentProfile.objects.create(user=user)
        elif user.is_teacher:
            TeacherProfile.objects.create(user=user)
        
        return user


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'phone', 'avatar', 'bio', 'created_at']
        read_only_fields = ['id', 'email', 'role', 'created_at']


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = StudentProfile
        fields = ['user', 'student_id', 'grade', 'school', 'major', 'enrollment_date', 
                  'total_study_hours', 'completed_courses']
        read_only_fields = ['total_study_hours', 'completed_courses']


class TeacherProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    title_display = serializers.CharField(source='get_title_display', read_only=True)

    class Meta:
        model = TeacherProfile
        fields = ['user', 'teacher_id', 'title', 'title_display', 'department', 
                  'specialization', 'total_teaching_hours', 'total_students', 'rating']
        read_only_fields = ['total_teaching_hours', 'total_students', 'rating']


class UserDetailSerializer(serializers.ModelSerializer):
    student_profile = StudentProfileSerializer(read_only=True)
    teacher_profile = TeacherProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'phone', 
                  'avatar', 'bio', 'created_at', 'student_profile', 'teacher_profile']
        read_only_fields = ['id', 'email', 'role', 'created_at']
