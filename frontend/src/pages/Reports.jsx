import { useState, useEffect } from 'react';
import { ReportsService, StudentsService, ClassroomsService, ExamsService } from '../services/api';

export default function Reports() {
    const [reportType, setReportType] = useState('student');
    const [students, setStudents] = useState([]);
    const [classrooms, setClassrooms] = useState([]);
    const [exams, setExams] = useState([]);
    
    // Selections
    const [selectedStudent, setSelectedStudent] = useState('');
    const [selectedExam, setSelectedExam] = useState('');
    const [selectedClassroom, setSelectedClassroom] = useState('');
    const [selectedExamForAnalysis, setSelectedExamForAnalysis] = useState('');

    const [reportData, setReportData] = useState(null);

    useEffect(() => {
        StudentsService.getAll().then(setStudents);
        ClassroomsService.getAll().then(setClassrooms);
        ExamsService.getAll().then(setExams);
    }, []);

    const fetchReport = async () => {
        setReportData(null);
        try {
            if (reportType === 'student' && selectedStudent) {
                const data = await ReportsService.getStudentReport(selectedStudent, selectedExam); // Exam optional
                setReportData(data);
            } else if (reportType === 'classroom' && selectedClassroom) {
                 const data = await ReportsService.getClassroomReport(selectedClassroom, selectedExam);
                 setReportData(data);
            } else if (reportType === 'exam' && selectedExamForAnalysis) {
                const data = await ReportsService.getExamReport(selectedExamForAnalysis);
                setReportData(data);
            }
        } catch (e) {
            console.error(e);
            alert("Rapor alınamadı");
        }
    };

    return (
        <div>
            <h1>Raporlar</h1>
            
            <div style={{ background: 'white', padding: '20px', marginBottom: '20px' }}>
                <div style={{ display: 'flex', gap: '20px', marginBottom: '20px' }}>
                    <button onClick={() => setReportType('student')} style={{ fontWeight: reportType === 'student' ? 'bold' : 'normal' }}>Öğrenci Analizi</button>
                    <button onClick={() => setReportType('classroom')} style={{ fontWeight: reportType === 'classroom' ? 'bold' : 'normal' }}>Sınıf Analizi</button>
                    <button onClick={() => setReportType('exam')} style={{ fontWeight: reportType === 'exam' ? 'bold' : 'normal' }}>Deneme İstatistikleri</button>
                </div>

                {/* Filters */}
                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                    {reportType === 'student' && (
                        <>
                            <select value={selectedStudent} onChange={e => setSelectedStudent(e.target.value)}>
                                <option value="">Öğrenci Seçin...</option>
                                {students.map(s => <option key={s.id} value={s.id}>{s.user_details.first_name} {s.user_details.last_name}</option>)}
                            </select>
                            <select value={selectedExam} onChange={e => setSelectedExam(e.target.value)}>
                                <option value="">(Opsiyonel) Deneme Filtresi</option>
                                {exams.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
                            </select>
                        </>
                    )}

                    {reportType === 'classroom' && (
                         <select value={selectedClassroom} onChange={e => setSelectedClassroom(e.target.value)}>
                            <option value="">Sınıf Seçin...</option>
                            {classrooms.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                        </select>
                    )}

                    {reportType === 'exam' && (
                        <select value={selectedExamForAnalysis} onChange={e => setSelectedExamForAnalysis(e.target.value)}>
                             <option value="">İncelenecek Deneme...</option>
                             {exams.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
                        </select>
                    )}

                    <button onClick={fetchReport} style={{ background: '#27ae60', color: 'white', padding: '8px 16px', border: 'none' }}>Getir</button>
                    
                    {/* Utility Tool: Calculate Reports Button */}
                    {reportType === 'exam' && selectedExamForAnalysis && (
                         <button 
                            onClick={async () => {
                                if(confirm("Hesaplamayı başlat?")) {
                                    await ExamsService.calculateReports(selectedExamForAnalysis);
                                    alert("İşlem başlatıldı. Bir süre sonra raporu tekrar çekin.");
                                }
                            }} 
                            style={{ background: '#e67e22', color: 'white', padding: '8px 16px', border: 'none', marginLeft: 'auto' }}
                        >
                            İstatistikleri Hesapla/Güncelle
                        </button>
                    )}
                </div>
            </div>

            {/* Visualizations */}
            {reportData && (
                <div style={{ background: 'white', padding: '20px' }}>
                    
                    {reportType === 'student' && (
                        <>
                            <h2>{reportData.student} - Gelişim Raporu</h2>
                            
                            <div style={{ display: 'flex', gap: '20px' }}>
                                <div style={{ flex: 1 }}>
                                    <h3>Top 5 Odaklanması Gereken Konular (Priority)</h3>
                                    <ul>
                                        {reportData.priority_topics.map((t, i) => (
                                            <li key={i} style={{ color: '#c0392b', fontWeight: 'bold' }}>
                                                {t.topic} (Skor: {t.score.toFixed(1)})
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                                <div style={{ flex: 1 }}>
                                    <h3>Konu Hakimiyeti (Mastery)</h3>
                                    <table style={{ width: '100%' }}>
                                        <thead><tr><th>Konu</th><th>Başarı %</th><th>Soru Adedi</th></tr></thead>
                                        <tbody>
                                            {reportData.topics.map((t, i) => (
                                                <tr key={i}>
                                                    <td>{t.topic}</td>
                                                    <td>{(t.mastery * 100).toFixed(0)}%</td>
                                                    <td>{t.attempts}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </>
                    )}
                    
                    {reportType === 'exam' && (
                        <>
                            <h2>{reportData.exam} - Soru Analizi</h2>
                            <table style={{ width: '100%' }}>
                                <thead>
                                    <tr>
                                        <th>Soru No</th>
                                        <th>Konu</th>
                                        <th>Zorluk (0-1)</th>
                                        <th>Ayırt Edicilik (SDO)</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {reportData.questions.map((q, i) => (
                                        <tr key={i} style={{ background: q.difficulty < 0.3 ? '#ffcccc' : 'transparent' }}>
                                            <td>{q.number}</td>
                                            <td>{q.topic || '-'}</td>
                                            <td>{q.difficulty.toFixed(2)}</td>
                                            <td>{q.sdo.toFixed(2)}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </>
                    )}

                    {reportType === 'classroom' && (
                         <>
                            <h2>{reportData.classroom} - Sınıf Başarısı</h2>
                            <ul>
                                {reportData.distribution.map((d, i) => (
                                    <li key={i}>{d.topic}: {(d.avg_mastery * 100).toFixed(1)}%</li>
                                ))}
                            </ul>
                         </>
                    )}

                </div>
            )}
        </div>
    );
}
