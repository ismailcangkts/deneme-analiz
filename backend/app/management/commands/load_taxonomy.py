import json
import random
import numpy as np
from django.core.management.base import BaseCommand
from app.models import CurriculumNode

class Command(BaseCommand):
    help = 'Load taxonomy from JSON file and generate embeddings'

    def add_arguments(self, parser):
        parser.add_argument('file_path', type=str, help='Path to taxonomy JSON file')

    def handle(self, *args, **options):
        file_path = options['file_path']
        
        self.stdout.write(f"Loading taxonomy from {file_path}...")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            count = 0
            for item in data:
                # Expected format: {"code": "...", "exam_type": "...", "subject": "...", "topic": "...", "subtopic": "..."}
                
                # Mock Embedding (1536 dim random vector) - REPLACE WITH REAL AI CALL LATER
                embedding = np.random.rand(1536).tolist()
                
                node, created = CurriculumNode.objects.update_or_create(
                    code=item['code'],
                    defaults={
                        'exam_type': item.get('exam_type', 'TYT'),
                        'subject': item.get('subject', ''),
                        'topic': item.get('topic', ''),
                        'subtopic': item.get('subtopic', ''),
                        'embedding': embedding
                    }
                )
                
                action = "Created" if created else "Updated"
                self.stdout.write(f"{action}: {node.code}")
                count += 1
                
            self.stdout.write(self.style.SUCCESS(f'Successfully loaded {count} curriculum nodes'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
