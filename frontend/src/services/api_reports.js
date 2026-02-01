// ... existing methods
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

// Add calculateReports to ExamsService if not already there (used in previous step)
ExamsService.calculateReports = async (examId) => {
    const response = await api.post(`/exams/${examId}/calculate-reports/`);
    return response.data;
};
