import { useEffect, useState } from 'react';
import { getHealth } from '../services/api';
import { useNavigate } from 'react-router-dom';

export default function Dashboard() {
    const [health, setHealth] = useState(null);
    const navigate = useNavigate();

    useEffect(() => {
        getHealth()
            .then(setHealth)
            .catch((err) => console.error("Health check failed", err));
    }, []);

    const handleLogout = () => {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        navigate('/login');
    };

    return (
        <div style={{ padding: '20px' }}>
            <h1>Dashboard</h1>
            <div style={{ margin: '20px 0', padding: '15px', backgroundColor: '#f0f0f0', borderRadius: '5px' }}>
                <h3>Backend Bağlantı Durumu:</h3>
                <pre>{health ? JSON.stringify(health, null, 2) : 'Yükleniyor...'}</pre>
            </div>
            
            <button onClick={handleLogout} style={{ padding: '10px', backgroundColor: '#dc3545', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>
                Çıkış Yap
            </button>
        </div>
    );
}
