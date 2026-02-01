from rest_framework import permissions

class IsSystemAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'system_admin'

class IsSchoolAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'school_admin'

class IsSchoolStaff(permissions.BasePermission):
    """
    Allocates permission to School Admin and Operators
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['school_admin', 'operator']

class IsStudent(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'
