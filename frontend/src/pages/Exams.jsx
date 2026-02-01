import { useEffect, useState } from 'react';
import { ExamsService } from '../services/api';

export default function Exams() {
    const [exams, setExams] = useState([]);
    const [newItem, setNewItem] = useState({ name: '', exam_type: 'TYT', date: '' });

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        try {
            const data = await ExamsService.getAll();
            setExams(data);
        } catch (err) {
            console.error(err);
        }
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        try {
            await ExamsService.create(newItem);
            setNewItem({ name: '', exam_type: 'TYT', date: '' });
            loadData();
        } catch (err) {
            console.error(err);
            const msg = err.response?.data ? JSON.stringify(err.response.data) : 'Hata oluştu';
            alert(msg);
        }
    };

    const handleDelete = async (id) => {
        if(!confirm('Silmek istediğine emin misin?')) return;
        await ExamsService.remove(id);
        loadData();
    };

    const handleResultDocUpload = async (e) => {
        const file = e.target.files[0];
        if (!file || !selectedUploadExamId) return;
        
        if(!confirm(`${file.name} yüklenecek ve analiz edilecek. Onaylıyor musunuz?`)) {
            e.target.value = '';
            return;
        }

        try {
            const res = await ExamsService.uploadResultDoc(selectedUploadExamId, file);
            alert(`Yüklendi! Arka planda işleniyor. Dosyalar: ${res.files.join(', ')}`);
        } catch (err) {
            console.error(err);
            alert('Yükleme başarısız');
        }
        e.target.value = '';
        setSelectedUploadExamId(null);
    };

    const [selectedUploadExamId, setSelectedUploadExamId] = useState(null);

    return (
        <div>
            <h1>Deneme Sınavları</h1>
            
            {/* Hidden Input for Result Doc */}
            <input 
                type="file" 
                id="resultDocInput" 
                style={{ display: 'none' }} 
                accept="image/*,.pdf"
                onChange={handleResultDocUpload}
            />
            
            <div style={{ background: 'white', padding: '20px', borderRadius: '8px', marginBottom: '20px' }}>
                <h3>Yeni Deneme Ekle</h3>
                <form onSubmit={handleCreate} style={{ display: 'flex', gap: '10px' }}>
                    <input 
                        placeholder="Deneme Adı" 
                        value={newItem.name} 
                        onChange={e => setNewItem({...newItem, name: e.target.value})}
                        required
                    />
                    <select 
                        value={newItem.exam_type} 
                        onChange={e => setNewItem({...newItem, exam_type: e.target.value})}
                    >
                        <option value="TYT">TYT</option>
                        <option value="AYT">AYT</option>
                    </select>
                    <input 
                        type="date" 
                        value={newItem.date} 
                        onChange={e => setNewItem({...newItem, date: e.target.value})}
                        required
                    />
                    <button type="submit">Ekle</button>
                </form>
            </div>

            <div style={{ background: 'white', padding: '20px', borderRadius: '8px' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                        <tr style={{ textAlign: 'left' }}>
                            <th>Ad</th>
                            <th>Tür</th>
                            <th>Tarih</th>
                            <th>İşlem</th>
                        </tr>
                    </thead>
                    <tbody>
                        {exams.map(exam => (
                            <tr key={exam.id} style={{ borderTop: '1px solid #eee' }}>
                                <td style={{ padding: '10px' }}>{exam.name}</td>
                                <td>{exam.exam_type}</td>
                                <td>{exam.date}</td>
                                <td>
                                    <button onClick={() => {
                                        setSelectedUploadExamId(exam.id);
                                        document.getElementById('resultDocInput').click();
                                    }} style={{ marginRight: '10px', color: '#8e44ad' }}>Sonuç Belgesi Yükle</button>
                                    <button onClick={() => handleDelete(exam.id)} style={{ color: 'red' }}>Sil</button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
