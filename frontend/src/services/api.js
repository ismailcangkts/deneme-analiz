import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({
    baseURL: API_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

api.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

export const login = async (username, password) => {
    const response = await api.post('/token/', { username, password });
    localStorage.setItem('access_token', response.data.access);
    localStorage.setItem('refresh_token', response.data.refresh);
    return response.data;
};

export const getHealth = async () => {
    const response = await api.get('/health');
    return response.data;
};

// Generic CRUD helper
const createCrudService = (resource) => ({
    getAll: async () => {
        const response = await api.get(`/${resource}/`);
        return response.data;
    },
    get: async (id) => {
        const response = await api.get(`/${resource}/${id}/`);
        return response.data;
    },
    create: async (data) => {
        const response = await api.post(`/${resource}/`, data);
        return response.data;
    },
    remove: async (id) => {
        await api.delete(`/${resource}/${id}/`);
    },
});

export const ExamsService = {
    ...createCrudService('exams'),
    uploadQuestions: async (examId, formData, onProgress) => {
        const response = await api.post(`/exams/${examId}/questions/upload/`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
            onUploadProgress: (progressEvent) => {
                if (onProgress) {
                    const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
                    onProgress(percentCompleted);
                }
            }
        });
        return response.data;
    },
    calculateReports: async (examId) => {
        const response = await api.post(`/exams/${examId}/calculate-reports/`);
        return response.data;
    },
    setAnswerKey: async (examId, answerData) => {
        // answerData: { "1": "A", ... }
        const response = await api.post(`/exams/${examId}/answer-key/`, answerData);
        return response.data;
    },
    uploadStudentAnswers: async (examId, file) => {
        const formData = new FormData();
        formData.append('file', file);
        const response = await api.post(`/exams/${examId}/answers/upload-csv/`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
        });
        return response.data;
    },
    uploadResultDoc: async (examId, file) => {
        const formData = new FormData();
        formData.append('file', file);
        const response = await api.post(`/exams/${examId}/result-docs/upload/`, formData, {
             headers: { 'Content-Type': 'multipart/form-data' }
        });
        return response.data;
    }
};

export const ClassroomsService = createCrudService('classrooms');
export const StudentsService = createCrudService('students');

export const ReportsService = {
    getStudentReport: async (studentId, examId) => {
        const query = examId ? `?exam_id=${examId}` : '';
        const response = await api.get(`/reports/student/${studentId}/${query}`);
        return response.data;
    },
    getClassroomReport: async (classroomId, examId) => {
        const query = examId ? `?exam_id=${examId}` : '';
        const response = await api.get(`/reports/classroom/${classroomId}/${query}`);
        return response.data;
    },
    getExamReport: async (examId) => {
        const response = await api.get(`/reports/exam/${examId}/`);
        return response.data;
    }
};

export default api;
