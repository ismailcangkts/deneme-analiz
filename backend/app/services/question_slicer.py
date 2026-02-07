from roboflow import Roboflow
import os
from PIL import Image

class RoboflowQuestionSlicer:
    def __init__(self, api_key: str = None, project_id: str = None, version_number: int = None):
        self.api_key = api_key or os.environ.get("ROBOFLOW_API_KEY")
        self.project_id = project_id or os.environ.get("ROBOFLOW_PROJECT_ID")
        self.version_number = version_number or int(os.environ.get("ROBOFLOW_VERSION", 1))
        
        if not self.api_key:
            raise ValueError("Roboflow API Key is missing. Set ROBOFLOW_API_KEY env var or pass it to __init__.")

        print(f"DEBUG: Initializing Roboflow with Project: {self.project_id}, Version: {self.version_number}")
        self.rf = Roboflow(api_key=self.api_key)
        self.project = self.rf.workspace().project(self.project_id)
        self.model = self.project.version(self.version_number).model

    def slice_image(self, image_path: str, output_dir: str, confidence: int = 50    , overlap: int = 50):
        """
        Sends image to Roboflow API, gets predictions, crops questions, and saves them.
        Returns list of saved file paths.
        
        Logic:
        - Ignores 'instruction' class.
        - Merges 'question' with the preceding 'paragraph' in the same column (if present).
        - Handles 2-column layout (Left/Right).
        """
        prediction_result = self.model.predict(image_path, confidence=confidence, overlap=overlap).json()
        
        sliced_files = []
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        original_img = Image.open(image_path)
        img_w, img_h = original_img.size
        
        predictions = prediction_result.get('predictions', [])

        # 1. Parse Predictions & Identify Types
        items = []
        for p in predictions:
            label = p.get('class', '').lower()
            
            # Ignore Instructions
            if label in ['instruction', 'yönerge']:
                continue
                
            # Determine Type
            item_type = None
            if label in ['paragraph', 'paragraf']:
                item_type = 'paragraph'
            elif label in ['question', 'soru']:
                item_type = 'question'
            
            if item_type:
                # Calculate coords
                x, y, w, h = p['x'], p['y'], p['width'], p['height']
                items.append({
                    'x1': x - (w / 2),
                    'y1': y - (h / 2),
                    'x2': x + (w / 2),
                    'y2': y + (h / 2),
                    'cx': x, # center x for column splitting
                    'cy': y, # center y for sorting
                    'type': item_type
                })

        # 2. Split into Columns (Left / Right)
        mid_x = img_w / 2
        left_col = [i for i in items if i['cx'] < mid_x]
        right_col = [i for i in items if i['cx'] >= mid_x]
        
        # 3. Sort by Y coordinate (Top to Bottom)
        left_col.sort(key=lambda k: k['cy'])
        right_col.sort(key=lambda k: k['cy'])
        
        final_crop_boxes = []

        def process_column(col_items):
            """
            Walks through column items. 
            Keep track of the 'current active paragraph'.
            If a question comes, merge it with the active paragraph.
            """
            current_paragraph_box = None
            col_boxes = []
            
            for item in col_items:
                if item['type'] == 'paragraph':
                    # Update active paragraph context
                    # Note: We do NOT crop the paragraph itself, we just use it for context.
                    current_paragraph_box = item
                
                elif item['type'] == 'question':
                    # Determine crop area
                    if current_paragraph_box:
                        # Union of Paragraph + Question
                        # Take min X/Y and max X/Y
                        u_x1 = min(item['x1'], current_paragraph_box['x1'])
                        u_y1 = min(item['y1'], current_paragraph_box['y1'])
                        u_x2 = max(item['x2'], current_paragraph_box['x2'])
                        u_y2 = max(item['y2'], current_paragraph_box['y2'])
                        col_boxes.append((u_x1, u_y1, u_x2, u_y2))
                    else:
                        # No paragraph context, just crop the question
                        col_boxes.append((item['x1'], item['y1'], item['x2'], item['y2']))
            
            return col_boxes

        # Process Both Columns
        final_crop_boxes.extend(process_column(left_col))
        final_crop_boxes.extend(process_column(right_col))

        # 4. Execute Crops & Save
        for i, box in enumerate(final_crop_boxes):
            bx1, by1, bx2, by2 = box
            
            # Clamp to image boundaries
            bx1 = max(0, bx1)
            by1 = max(0, by1)
            bx2 = min(img_w, bx2)
            by2 = min(img_h, by2)
            
            # Crop
            crop = original_img.crop((bx1, by1, bx2, by2))
            
            # Save
            filename = f"{base_name}_q{i+1}.jpg"
            save_path = os.path.join(output_dir, filename)
            crop.save(save_path)
            sliced_files.append(save_path)
            
        return sliced_files
