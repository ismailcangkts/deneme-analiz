import { useEffect, useState } from 'react';
import { StudentsService, ClassroomsService } from '../services/api';

export default function Students() {
    const [students, setStudents] = useState([]);
    const [classrooms, setClassrooms] = useState([]);
    const [selectedClassroom, setSelectedClassroom] = useState('');
    const [csvData, setCsvData] = useState('');
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        const [studentsData, classroomsData] = await Promise.all([
            StudentsService.getAll(),
            ClassroomsService.getAll()
        ]);
        setStudents(studentsData);
        setClassrooms(classroomsData);
        if(classroomsData.length > 0) setSelectedClassroom(classroomsData[0].id);
    };

    const handleBulkUpload = async () => {
        if (!selectedClassroom) {
            alert('Lütfen bir sınıf seçin');
            return;
        }

        const lines = csvData.trim().split('\n');
        setLoading(true);
        let successCount = 0;
        let errors = [];

        for (const line of lines) {
            try {
                // Format: 123,Ali Yılmaz
                const [no, ...nameParts] = line.split(',');
                const fullName = nameParts.join(',').trim(); // Handle commas in name if any (unlikely but safe)
                
                if(!no || !fullName) continue;

                // Split name into first and last
                const lastSpaceIndex = fullName.lastIndexOf(' ');
                let first_name = fullName;
                let last_name = '';

                if (lastSpaceIndex > 0) {
                    first_name = fullName.substring(0, lastSpaceIndex);
                    last_name = fullName.substring(lastSpaceIndex + 1);
                }

                await StudentsService.create({
                    student_no: no.trim(),
                    first_name: first_name,
                    last_name: last_name,
                    classroom: selectedClassroom
                });
                successCount++;
            } catch (err) {
                console.error(err);
                errors.push(line);
            }
        }

        setLoading(false);
        setCsvData('');
        alert(`${successCount} öğrenci eklendi.${errors.length > 0 ? '\nHatalı satırlar: ' + errors.length : ''}`);
        loadData();
    };

    return (
        <div>
            <h1>Öğrenciler</h1>
            
            <div style={{ background: 'white', padding: '20px', marginBottom: '20px' }}>
                <h3>Toplu Yükleme (CSV)</h3>
                <div style={{ marginBottom: '10px' }}>
                    <label>Sınıf Seç: </label>
                    <select value={selectedClassroom} onChange={e => setSelectedClassroom(e.target.value)}>
                        {classrooms.map(c => (
                            <option key={c.id} value={c.id}>{c.name}</option>
                        ))}
                    </select>
                </div>
                <textarea 
                    rows="5" 
                    style={{ width: '100%', marginBottom: '10px' }}
                    placeholder="ÖğrenciNo,Ad Soyad&#10;101,Ali Veli&#10;102,Ayşe Yılmaz"
                    value={csvData}
                    onChange={e => setCsvData(e.target.value)}
                />
                <button onClick={handleBulkUpload} disabled={loading}>
                    {loading ? 'Yükleniyor...' : 'Yükle'}
                </button>
            </div>

            <div style={{ background: 'white', padding: '20px' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                        <tr>
                            <th align="left">No</th>
                            <th align="left">Ad Soyad</th>
                            <th align="left">Sınıf</th>
                            <th>İşlem</th>
                        </tr>
                    </thead>
                    <tbody>
                        {students.map(student => (
                            <tr key={student.id} style={{ borderTop: '1px solid #eee' }}>
                                <td>{student.student_no}</td>
                                <td>{student.user_details?.first_name} {student.user_details?.last_name}</td>
                                <td>{classrooms.find(c => c.id === student.classroom)?.name || '-'}</td>
                                <td>
                                    <button onClick={async () => {
                                        if(confirm('Sil?')) {
                                            await StudentsService.remove(student.id);
                                            loadData();
                                        }
                                    }} style={{ color: 'red' }}>Sil</button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
