import { Link, Outlet, useNavigate } from 'react-router-dom';

export default function Layout() {
    const navigate = useNavigate();

    const handleLogout = () => {
        localStorage.removeItem('access_token');
        navigate('/login');
    };

    return (
        <div style={{ display: 'flex', minHeight: '100vh' }}>
            <nav style={{ width: '250px', background: '#2c3e50', color: 'white', padding: '20px' }}>
                <h2 style={{ marginBottom: '30px' }}>Deneme Analiz</h2>
                <ul style={{ listStyle: 'none', padding: 0 }}>
                    <li style={{ marginBottom: '15px' }}><Link to="/" style={{ color: 'white', textDecoration: 'none' }}>Dashboard</Link></li>
                    <li style={{ marginBottom: '15px' }}><Link to="/exams" style={{ color: 'white', textDecoration: 'none' }}>Denemeler</Link></li>
                    <li style={{ marginBottom: '15px' }}><Link to="/classrooms" style={{ color: 'white', textDecoration: 'none' }}>Sınıflar</Link></li>
                    <li style={{ marginBottom: '15px' }}><Link to="/students" style={{ color: 'white', textDecoration: 'none' }}>Öğrenciler</Link></li>
                    <li style={{ marginBottom: '15px' }}><Link to="/upload-questions" style={{ color: 'white', textDecoration: 'none' }}>Soru Yükle</Link></li>
                    <li style={{ marginBottom: '15px' }}><Link to="/reports" style={{ color: 'white', textDecoration: 'none' }}>Raporlar</Link></li>
                </ul>
                <button 
                    onClick={handleLogout}
                    style={{ marginTop: '50px', padding: '10px', width: '100%', background: '#c0392b', color: 'white', border: 'none', cursor: 'pointer' }}
                >
                    Çıkış
                </button>
            </nav>
            <main style={{ flex: 1, padding: '30px', background: '#ecf0f1', color: '#2c3e50', width: '100%' }}>
                <Outlet />
            </main>
        </div>
    );
}
