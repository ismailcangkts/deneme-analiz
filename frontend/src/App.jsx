import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Layout from './components/Layout';
import Exams from './pages/Exams';
import Classrooms from './pages/Classrooms';
import Students from './pages/Students';
import QuestionUpload from './pages/QuestionUpload';
import Reports from './pages/Reports';

function PrivateRoute({ children }) {
    const token = localStorage.getItem('access_token');
    return token ? children : <Navigate to="/login" />;
}

function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/login" element={<Login />} />
                
                <Route element={
                    <PrivateRoute>
                        <Layout />
                    </PrivateRoute>
                }>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/exams" element={<Exams />} />
                    <Route path="/classrooms" element={<Classrooms />} />
                    <Route path="/students" element={<Students />} />
                    <Route path="/upload-questions" element={<QuestionUpload />} />
                    <Route path="/reports" element={<Reports />} />
                </Route>
            </Routes>
        </BrowserRouter>
    );
}

export default App;
