import base64
import json
import logging
from app.models import Student, User, Classroom, School, Exam, Question, StudentAnswer, CurriculumNode, StudentNodeStat
from app.services.tagging_service import tagging_service # Assuming reusing client config

logger = logging.getLogger(__name__)

class KarneParser:
    def __init__(self):
        self.client = tagging_service.client # Reusing OpenAI client

    def parse_and_save(self, exam_id, image_file):
        """
        1. OCR with GPT-4o to extract JSON data.
        2. Create/Update Student.
        3. Save Answers.
        """
        if not self.client:
            raise ValueError("OpenAI Client not available")

        # Encode image
        image_content = image_file.read()
        base64_image = base64.b64encode(image_content).decode('utf-8')
        
        exam = Exam.objects.get(id=exam_id)

        prompt = """
        Analyze this exam result document (Karne). Extract the following information in strict JSON format:
        {
            "student_name": "Full Name",
            "student_number": "123",
            "class_name": "10-A",
            "sections": [
                {
                    "name": "Edebiyat Testi" (or Fizik, Kimya etc.),
                    "student_answers": "ABC...", (The string of choices the student marked. Use '-' or ' ' for blank if visible, usually small letters are wrong, Capital are correct in some formats, but just give me the raw string characters visible in the 'Cevap Anahtarı' vs 'Öğrenci Cevabı' comparison lines. Wait, the image usually shows separate lines. Look for the line 'Öğrenci' or 'Cevaplar' vs 'Cevap Anahtarı'. If the image shows 'e e c E ...' for student and 'A B E ...' for key, extract both.)
                    "answer_key": "ABC..." (The correct answer key string presented)
                }
            ]
        }
        
        Important:
        - The documents have sections like 'Edebiyat Testi', 'Tarih-1', 'Coğrafya-1', 'Felsefe', 'Din Kül.', 'Sosyal Testi' etc. Capture all visible sections.
        - 'student_answers' and 'answer_key' must be aligned strings. If a character is empty/blank in the visual grid, represent it as space or '-'.
        - If student answers are represented by upper/lower case (e.g. 'a' for wrong A, 'A' for correct A), preserve the case.
        """

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        },
                    ],
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=2000
        )

        result = json.loads(response.choices[0].message.content)
        
        # --- PROCESS DATA ---
        
        # 1. Student & Classroom
        student_no = result.get('student_number', '000')
        class_name = result.get('class_name', 'Unknown')
        full_name = result.get('student_name', 'Unknown Student')
        
        school = exam.school
        
        # Classroom
        classroom, _ = Classroom.objects.get_or_create(
            school=school,
            name=class_name,
            defaults={'grade_level': 12} # Default
        )
        
        # Student
        try:
            student = Student.objects.get(school=school, student_no=student_no)
        except Student.DoesNotExist:
            # Create user
            user = User.objects.create_user(
                username=f"{school.id}_{student_no}",
                password='123',
                first_name=full_name.split(' ')[0],
                last_name=' '.join(full_name.split(' ')[1:])
            )
            student = Student.objects.create(
                school=school,
                classroom=classroom,
                user=user,
                student_no=student_no
            )

        # 2. Answers
        total_q_counter = 0 # We assume a continuous flow of questions across sections IF the system uses 1-N numbering.
        # But usually 'Edebiyat' 1-25, 'Tarih' 1-10 etc.
        # OR the Questions in DB are ordered 1..100.
        # Let's assume the DB Questions are ordered 1..N and the sections on Karne follow the same order.
        # Logic: Iterate sections, for len(string), map to Next Question Number.
        
        # Fetch all questions for this exam ordered by number
        questions = list(Question.objects.filter(exam=exam).order_by('number'))
        q_idx = 0
        
        for section in result.get('sections', []):
            s_answ = section.get('student_answers', '')
            a_key = section.get('answer_key', '')
            
            # Use the length of the longer string to determine count
            count = max(len(s_answ), len(a_key))
            
            for i in range(count):
                if q_idx >= len(questions):
                    break
                    
                q = questions[q_idx]
                
                # Update Correct Choice from Key if present
                key_char = a_key[i] if i < len(a_key) else None
                if key_char and key_char.isalpha():
                    q.correct_choice = key_char.upper()
                    q.save()
                
                # Student Answer
                # Logic: In some Karnes, 'a' means marked A (wrong), 'A' means marked A (correct).
                # In others, 'a' might mean blank?
                # User provided image shows: 'e e c E b ...' vs 'B D E E ...'
                # Capital E matches E -> Correct. Small c vs D -> Wrong.
                # So we just take the letter (uppered) as 'marked_choice'.
                
                stud_char = s_answ[i] if i < len(s_answ) else ''
                marked_choice = None
                if stud_char and stud_char.isalpha():
                    marked_choice = stud_char.upper()
                
                # Determine correctness
                # If we updated q.correct_choice, use it.
                is_correct = False
                if marked_choice and q.correct_choice:
                    is_correct = (marked_choice == q.correct_choice)
                
                # Save StudentAnswer
                StudentAnswer.objects.update_or_create(
                    student=student,
                    question=q,
                    defaults={
                        'marked_choice': marked_choice or '',
                        'is_correct': is_correct
                    }
                )
                
                q_idx += 1

        return {
            'student': full_name,
            'processed_questions': q_idx
        }

karne_parser = KarneParser()
