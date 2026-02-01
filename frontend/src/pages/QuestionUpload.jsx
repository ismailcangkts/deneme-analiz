import { useEffect, useState } from 'react';
import { ExamsService } from '../services/api';

export default function QuestionUpload() {
    const [exams, setExams] = useState([]);
    const [selectedExamId, setSelectedExamId] = useState('');
    const [files, setFiles] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [uploadStatus, setUploadStatus] = useState(null);
    const [uploadProgress, setUploadProgress] = useState(0);



    useEffect(() => {
        ExamsService.getAll().then(setExams).catch(console.error);
    }, []);

    const handleFileChange = (e) => {
        setFiles(e.target.files);
    };

    const handleUpload = async () => {
        if (!selectedExamId || !files || files.length === 0) {
            alert("Lütfen sınav ve dosya seçin.");
            return;
        }

        const formData = new FormData();
        Array.from(files).forEach(file => {
            formData.append('images', file);
        });

        setUploading(true);
        setUploadProgress(0);
        setUploadStatus(null); // Clear previous status


        try {
            const response = await ExamsService.uploadQuestions(selectedExamId, formData, (percent) => {
                setUploadProgress(percent);
            });
            setUploadStatus({ success: true, count: response.length });
            // Ideally reload questions list here
            setFiles(null);
            document.querySelector('input[type="file"]').value = '';
        } catch (err) {
            console.error(err);
            const msg = err.response?.data?.error || "Yükleme başarısız.";
            setUploadStatus({ success: false, error: msg });
        } finally {
            setUploading(false);
            setUploadProgress(0);
        }
    };

    return (
        <div style={{ maxWidth: '800px', margin: '0 auto' }}>
            <h1>Soru Yükleme</h1>

            <div style={{ background: 'white', padding: '20px', borderRadius: '8px', marginBottom: '20px' }}>
                <div style={{ marginBottom: '15px' }}>
                    <label style={{ display: 'block', marginBottom: '5px' }}>Deneme Seç:</label>
                    <select 
                        value={selectedExamId} 
                        onChange={e => setSelectedExamId(e.target.value)}
                        style={{ width: '100%', padding: '8px' }}
                    >
                        <option value="">Seçiniz...</option>
                        {exams.map(e => <option key={e.id} value={e.id}>{e.name} ({e.exam_type})</option>)}
                    </select>
                </div>

                <div style={{ marginBottom: '15px' }}>


                    <label style={{ display: 'block', marginBottom: '5px' }}>Fotoğraflar (Çoklu seçim):</label>
                    <input 
                        type="file" 
                        multiple 
                        accept="image/*,.pdf"
                        onChange={handleFileChange}
                        style={{ width: '100%', padding: '8px' }}
                    />
                </div>

                <button 
                    onClick={handleUpload} 
                    disabled={uploading || !selectedExamId}
                    style={{ 
                        padding: '10px 20px', 
                        backgroundColor: '#007BFF', 
                        color: 'white', 
                        border: 'none', 
                        borderRadius: '4px',
                        cursor: uploading ? 'not-allowed' : 'pointer'
                    }}
                >
                    {uploading ? 'Yükleniyor...' : 'Yükle'}
                </button>

                {uploading && (
                    <div style={{ marginTop: '15px' }}>
                        <div style={{ width: '100%', backgroundColor: '#e9ecef', borderRadius: '4px', height: '20px' }}>
                            <div style={{ 
                                width: `${uploadProgress}%`, 
                                backgroundColor: '#28a745', 
                                height: '100%', 
                                borderRadius: '4px',
                                transition: 'width 0.3s ease'
                            }}></div>
                        </div>
                        <div style={{ textAlign: 'center', marginTop: '5px', fontSize: '14px', color: '#666' }}>
                            {uploadProgress < 100 ? `%${uploadProgress} Yüklendi` : 'Sunucuda İşleniyor (OCR/Kesme)... Lütfen Bekleyiniz.'}
                        </div>
                    </div>
                )}

                {uploadStatus && (
                    <div style={{ marginTop: '15px', padding: '10px', borderRadius: '4px', backgroundColor: uploadStatus.success ? '#d4edda' : '#f8d7da', color: uploadStatus.success ? '#155724' : '#721c24' }}>
                        {uploadStatus.success ? `${uploadStatus.count} soru başarıyla yüklendi.` : uploadStatus.error}
                    </div>
                )}
            </div>
        </div>
    );
}
