# TYT/AYT Deneme Analizi Platformu

## Klasör Yapısı
- `backend/`: Django REST Framework API
- `frontend/`: React + Vite UI
- `infra/`: Altyapı dosyaları (Docker vb. - hazırlanacak)

## Kurulum (Local Development)

### Backend
1. Python sanal ortamı oluşturun ve aktif edin:
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate  # Windows: venv\\Scripts\\activate
   ```
2. Bağımlılıkları yükleyin:
   ```bash
   pip install -r requirements.txt
   ```
3. .env dosyasını oluşturun:
   ```bash
   cp .env.example .env
   ```
4. Veritabanını hazırlayın (PostgreSQL kurulu varsayılır, yoksa şimdilik sqlite devam eder):
   ```bash
   python manage.py migrate
   ```
5. Sunucuyu başlatın:
   ```bash
   python manage.py runserver
   ```

### Frontend
1. Bağımlılıkları yükleyin:
   ```bash
   cd frontend
   npm install
   ```
2. .env dosyasını oluşturun:
   ```bash
   cp .env.example .env
   ```
3. Geliştirme sunucusunu başlatın:
   ```bash
   npm run dev
   ```

## Eş Zamanlı Çalıştırma
Ayrı terminallerde yukarıdaki `runserver` ve `npm run dev` komutlarını çalıştırın.
