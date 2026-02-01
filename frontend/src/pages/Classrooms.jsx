import { useEffect, useState } from 'react';
import { ClassroomsService } from '../services/api';

export default function Classrooms() {
    const [items, setItems] = useState([]);
    const [newItem, setNewItem] = useState({ name: '', grade_level: 12 });

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        const data = await ClassroomsService.getAll();
        setItems(data);
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        await ClassroomsService.create(newItem);
        setNewItem({ name: '', grade_level: 12 });
        loadData();
    };

    const handleDelete = async (id) => {
        if(!confirm('Emin misin?')) return;
        await ClassroomsService.remove(id);
        loadData();
    };

    return (
        <div>
            <h1>Sınıflar</h1>
            
            <form onSubmit={handleCreate} style={{ marginBottom: '20px', display: 'flex', gap: '10px' }}>
                <input 
                    placeholder="Sınıf Adı (Örn: 12-A)" 
                    value={newItem.name} 
                    onChange={e => setNewItem({...newItem, name: e.target.value})}
                    required 
                />
                <input 
                    type="number" 
                    placeholder="Seviye"
                    value={newItem.grade_level} 
                    onChange={e => setNewItem({...newItem, grade_level: Number(e.target.value)})}
                    required 
                />
                <button type="submit">Ekle</button>
            </form>

            <ul>
                {items.map(item => (
                    <li key={item.id} style={{ marginBottom: '5px' }}>
                        {item.grade_level}. Sınıf - <b>{item.name}</b>
                        <button onClick={() => handleDelete(item.id)} style={{ marginLeft: '10px', color: 'red' }}>X</button>
                    </li>
                ))}
            </ul>
        </div>
    );
}
