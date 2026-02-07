import os
import django
from django.conf import settings

# Django ortamını yükle
import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from app.services.question_slicer import RoboflowQuestionSlicer

def test_connection():
    print("Testing Roboflow Connection...")
    
    try:
        # Ortam değişkenlerinden okuyacak
        slicer = RoboflowQuestionSlicer()
        print(f"Successfully initialized Roboflow client.")
        print(f"Project: {slicer.project_id}")
        print(f"Version: {slicer.version_number}")
        print(f"Model ID: {slicer.model.id}")
        
        print("\n✅ API Connection Successful!")
        
    except Exception as e:
        print(f"\n❌ Connection Failed: {e}")

if __name__ == "__main__":
    test_connection()
