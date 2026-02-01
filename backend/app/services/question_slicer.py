import base64
import json
import io
from PIL import Image
from app.services.tagging_service import tagging_service

import cv2
import numpy as np
import pytesseract
import re

class QuestionSlicer:
    def __init__(self):
        self.client = tagging_service.client

    def slice_page(self, image_bytes):
        """
        Detects questions on a page and returns a list of cropped image bytes (JPEG).
        If detection fails or returns 0 boxes, returns the original image as single item list.
        """
        # If API key is present, try GPT-4 (assuming it's better)
        # But for now, if it's missing, use CV2
        if self.client and False: # Disabled AI for now
             pass

        return self._slice_with_cv2(image_bytes)



    def _slice_with_cv2(self, image_bytes):
        """
        Improved Heuristic slicing:
        1. Aggressive thresholding to skip watermarks (keep only dark text).
        2. Detect Vertical Columns (left/right).
        3. Within columns, detect question blocks via Contours/Dilation.
        """
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                return [image_bytes]

            height, width = img.shape[:2]
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 1. Aggressive Threshold to remove gray watermarks
            # Text is usually very dark (0-50), Watermarks are usually lighter (150-200)
            # We invert so text becomes White (255) and background/watermark becomes Black (0)
            # Threshold 75: Stricter than 85 to clean noise/gray text, but higher than 60 to keep distinct text.
            _, thresh = cv2.threshold(gray, 75, 255, cv2.THRESH_BINARY_INV)
            
            # 2. Check for Columns (Vertical Projection)
            # Sum pixels vertically
            vertical_projection = np.sum(thresh, axis=0)
            
            # Find the center area (middle 20% of page) to look for a gap
            center_start = int(width * 0.4)
            center_end = int(width * 0.6)
            center_profile = vertical_projection[center_start:center_end]
            
            # If we find a continuously low values area in the center, it's a split
            # "Low" relative to the max projection usually implies whitespace or just a vertical line
            # Determine split point: minimum activity index in the center
            if len(center_profile) > 0:
                min_idx = np.argmin(center_profile)
                split_x = center_start + min_idx
                
                # Check if it's actually a gap (value should be significantly lower than average text density)
                # But sometimes there is a vertical line separator which is thin. 
                # If we detected text-only, the line might be gone or thin.
                
                # We simply force a column split if the page is wide enough (landscape-ish or standard A4 width)
                # But let's trust the gap.
                
                # Divide into sub-images
                col_regions = [
                    (0, 0, split_x, height),          # Left Column
                    (split_x, 0, width - split_x, height) # Right Column
                ]
            else:
                col_regions = [(0, 0, width, height)]

            final_slices = []
            
            # Helper to process a region
            def process_region(roi, offset_x, offset_y):
                roi_h, roi_w = roi.shape[:2]
                if roi_h == 0 or roi_w == 0: return []
                
                # 1. Minimal Dilation: Connect Words/Lines horizontally, but NOT vertically.
                # This ensures Headers, Questions, and Options remain separate initially.
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (50, 5)) 
                dilated = cv2.dilate(roi, kernel, iterations=2)
                
                contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                # Get all raw bounding boxes (lines/paragraphs)
                raw_boxes = []
                for c in contours:
                    x, y, w, h = cv2.boundingRect(c)
                    # Filter tiny noise immediately
                    # Relaxed to (>5, >5) to ensure small Roman numerals (I, II) are kept.
                    # If we discard them, the gap between lines becomes too large and splits the question.
                    if w > 5 and h > 5:
                        raw_boxes.append((x, y, w, h))
                
                # Sort top-to-bottom
                raw_boxes.sort(key=lambda b: b[1])
                
                if not raw_boxes:
                    return []

                # 2. Smart Merge: Group lines into Questions based on vertical gap
                merged_boxes = []
                
                # Initialize first block
                curr_x, curr_y, curr_w, curr_h = raw_boxes[0]
                
                # Heuristic: Gap Threshold
                # Reverting to 25px: 35 caused merging of Intro + Q1 (and subsequent deletion).
                # The Q27 over-splitting issue is now handled by the improved IsPassage logic (h > 0.05).
                GAP_THRESH = 32 
                
                for i in range(1, len(raw_boxes)):
                    next_x, next_y, next_w, next_h = raw_boxes[i]
                    
                    # Calculate vertical gap between current bottom and next top
                    gap = next_y - (curr_y + curr_h)
                    
                    # Check if they should be merged
                    if gap < GAP_THRESH:
                        # MergeLogic: Combine bounding box
                        new_x = min(curr_x, next_x)
                        new_y = min(curr_y, next_y)
                        new_w = max(curr_x + curr_w, next_x + next_w) - new_x
                        new_h = max(curr_y + curr_h, next_y + next_h) - new_y
                        
                        curr_x, curr_y, curr_w, curr_h = new_x, new_y, new_w, new_h
                    else:
                        # Gap is too big -> Finish current block
                        merged_boxes.append((curr_x + offset_x, curr_y + offset_y, curr_w, curr_h))
                        
                        # Start new block
                        curr_x, curr_y, curr_w, curr_h = next_x, next_y, next_w, next_h
                
                # Append last block
                merged_boxes.append((curr_x + offset_x, curr_y + offset_y, curr_w, curr_h))
                
                return merged_boxes

            # Process each column
            all_boxes = []
            for (rx, ry, rw, rh) in col_regions:
                # Get the thresholded region for analysis
                roi_thresh = thresh[ry:ry+rh, rx:rx+rw]
                
                # Get boxes in this column
                col_boxes = process_region(roi_thresh, rx, ry)
                
                # If we have multiple columns, we usually read Left Top->Bottom, then Right Top->Bottom
                # So we just extend the list
                all_boxes.extend(col_boxes)
            
            # Filter out headers/footers/noise
            valid_boxes = []
            min_valid_area = (width * height) * 0.015 # 1.5% of total page area
            
            for (x, y, w, h) in all_boxes:
                # 0. Area Check
                if (w * h) < min_valid_area:
                    continue

                # 1. Aspect Ratio Check (Filter out very thin horizontal lines)
                aspect_ratio = w / float(h)
                if aspect_ratio > 15.0: # Increased to 15 because a single long line of text might be 10:1.
                    continue
                
                # 2. Position Check 
                # Top header/Instructions: 
                # Reduced height threshold check to 8% (0.08).
                # Previous 20% was deleting short questions (like Q6) that appeared at the top.
                # Now we only delete very short blocks (headers). If it's >8% height, we keep it.
                if y < height * 0.12:
                    if h < height * 0.08: 
                        continue
                
                valid_boxes.append((x, y, w, h))

            # If no boxes found, return original
            if not valid_boxes:
                return [(image_bytes, "")]

            # Crop final images from the ACTUAL original color image
            original_pil = Image.open(io.BytesIO(image_bytes))
            
            # OCR imports
            from pytesseract import Output

            # ... processing loop ...
            # Convert to a processing queue to allow dynamic appending of split parts
            processing_queue = list(valid_boxes)
            processed_count = 0
            
            # Context Buffer (To store passages/instructions)
            passage_buffer = None
            passage_remaining_count = 0 # How many questions does this passage apply to?
            
            # Using a while loop so we can append new boxes (split parts) to the end
            i = 0
            while i < len(processing_queue):
                (x, y, w, h) = processing_queue[i]
                i += 1
                
                # Add padding
                pad = 30
                safe_x = max(0, x - pad)
                safe_y = max(0, y - pad)
                safe_w = min(width - safe_x, w + 2*pad)
                safe_h = min(height - safe_y, h + 2*pad)
                
                cropped = original_pil.crop((safe_x, safe_y, safe_x+safe_w, safe_y+safe_h))
                
                # --- OCR Analysis (Run on ALL blocks) ---
                is_passage = False
                text = ""
                ocr_data = None
                
                try:
                    # Config: psm 6 (Assume a single uniform block of text)
                    # Use image_to_data to get coordinates of words
                    ocr_data = pytesseract.image_to_data(cropped, config='--psm 6', output_type=Output.DICT)
                    
                    # Reconstruct full text for regex checks
                    # text = " ".join([w for w in ocr_data['text'] if w.strip() != '']) # This loses newlines
                    # Better: image_to_string is still useful for reliable text, image_to_data for coords.
                    # Running both is expensive (2x time).
                    # Let's trust image_to_data text reconstruction or run string for safety?
                    # image_to_string is safer for the "text" check.
                     
                    text = pytesseract.image_to_string(cropped, config='--psm 6')

                    # --- SMART SPLIT LOGIC (Sequence N -> N+1) ---
                    # 1. Find the first Question Number (e.g. "13.")
                    first_num_match = re.search(r'^\s*(\d+)\.', text)
                    if first_num_match:
                        current_q_num = int(first_num_match.group(1))
                        next_q_num = current_q_num + 1
                        
                        # 2. Look for "14." (Next Num) in the OCR Data
                        # Iterate through words to find the split point
                        n_boxes = len(ocr_data['text'])
                        detected_split_y = None
                        
                        for j in range(n_boxes):
                            word = ocr_data['text'][j].strip()
                            # Check if word matches "14." or "14"
                            if word == f"{next_q_num}." or word == str(next_q_num):
                                # Check if it's at the start of a line (heuristic: left is small relative to width? or prev word was empty?)
                                # Better: Check regex on the specific word + context?
                                # Simple check: If we found the number, assume it's the start of the next question
                                # Get its Top Y coordinate
                                word_top = ocr_data['top'][j]
                                word_height = ocr_data['height'][j]
                                
                                # Safety: Split shouldn't be at the very top (that would be the current question number)
                                if word_top > safe_h * 0.1: # At least 10% down
                                     detected_split_y = word_top
                                     break
                        
                        if detected_split_y is not None:
                            # Perform Split!
                            # Top Part: 0 to detected_split_y
                            # Bottom Part: detected_split_y to End
                            
                            # Adjust split point slightly up (lines pacing)
                            split_y = max(0, detected_split_y - 10)
                            
                            # Create Bottom Box (relative to original page info)
                            # We need to calculate absolute coords
                            # Original Box relative to Page: x, y, w, h
                            # Cropped Box relative to Original: safe_x, safe_y
                            
                            # Define New Box (Bottom)
                            # Absolute Y of split = safe_y + split_y
                            # Absolute H = (safe_y + safe_h) - (safe_y + split_y) = safe_h - split_y
                            
                            # But we need to be careful about padding.
                            # Just append the raw box coords for the next iteration?
                            # We already cropped/padded.
                            # Let's cheat: We can just crop the *current* PIL image and save as separate questions?
                            # But the loop expects to process *one* question at a time.
                            # Solution:
                            # 1. Update `cropped` to be just the TOP part.
                            # 2. Create a NEW "raw box" for the BOTTOM part and append to `processing_queue`.
                            
                            abs_split_y = safe_y + split_y
                            abs_split_h = (safe_y + safe_h) - abs_split_y
                            
                            # New Box: Same X, Width. New Y, Height.
                            # We strip padding for the queue item, loops adds it back.
                            # Queue item: (x, y, w, h) -> unpadded.
                            # Current item was (x, y, w, h). 
                            # Padded box was `safe_y` to `safe_y + safe_h`.
                            # Split is at `split_y` inside padded box.
                            
                            # Bottom Box "Unpadded" estimation:
                            # new_y = y + (split_y - pad_top_offset?) -> Complex.
                            # Simpler: Just crop `original_pil` directly for the next part?
                            # No, `processing_queue` expects (x,y,w,h).
                            
                            # Let's approximate:
                            # New Box Y = safe_y + split_y
                            # New Box H = safe_h - split_y
                            new_box = (safe_x, safe_y + split_y, w, safe_h - split_y) # Using safe_x/w to cover full width
                            
                            # Add to queue!
                            processing_queue.append(new_box)
                            
                            # Crop current image to Top
                            cropped = cropped.crop((0, 0, safe_w, split_y))
                            
                            # Update text for the TOP part (since we cut it)
                            # Actually, we can just proceed. The logical `text` var still has full text,
                            # but `cropped` image is now short.
                            # Ideally we should re-OCR the top part to be clean, but `text` var is used for validation.
                            # If we cut it, `text` (full) is technically "valid" for the Top part (contains Q num).
                            # So it's fine.
                    
                    # --- END SMART SPLIT ---
                    
                    # Strict Option Detection: Matches "A) ", "B. " at START of line AND followed by space.
                    # Filters out random "A)" characters or Roman numerals attached to words.
                    has_options = bool(re.search(r'^\s*[ABCDE][).]\s', text, re.MULTILINE))
                    
                    # Fuzzy text matching
                    text_lower = text.lower()
                    keywords = [
                        "göre cevaplayınız", "gore cevaplayiniz",
                        "parçaya göre", "parcaya gore",
                        "dikkate alarak"
                    ]
                    
                    # Garbage Detection (Intro text, headers that shouldn't be questions OR passages)
                    garbage_keywords = [
                         "bu testte sırasıyla", "bu testte sirasiyla",
                         "alanlarına ait toplam", "alanlarina ait toplam", "toplam 25 soru",
                         "cevaplarinizi,",
                         "tyt deneme", "ayt deneme"
                    ]
                    
                    is_instruction = any(k in text_lower for k in keywords)
                    is_garbage = any(k in text_lower for k in garbage_keywords)
                    
                    if is_garbage:
                         continue # SKIPPING INTRO: Do not buffer, do not save.

                    # Logic: If it looks like an instruction OR (No options AND Tall enough) -> Passage
                    # Lowered height check to 5% (was 12%) so shorter paragraphs are also caught and stitched.
                    if is_instruction or (not has_options and h > height * 0.05):
                        is_passage = True
                        
                    # STRICT OCR MODE:
                    # If it's NOT a passage, it MUST be a question.
                    # A valid question must have a Number ("1.") OR Options ("A)").
                    if not is_passage:
                         has_number = re.search(r'^\s*\d+', text)
                         if not has_number and not has_options:
                             # It's neither a passage nor a question (probably noise, header, or image artifact)
                             continue
                        
                except Exception:
                    # If OCR fails
                    is_passage = False
                    text = ""
                
                if is_passage:
                    # It's a passage/instruction. Buffer it.
                    passage_buffer = cropped
                    
                    # Detect Range (e.g., "39.-40. soruları", "11-15. soruları")
                    # Try to find a range pattern like "XX-YY" or "XX.-YY."
                    match = re.search(r'(\d+)\s*[.-]\s*(\d+)', text)
                    if match:
                         try:
                             start_q = int(match.group(1))
                             end_q = int(match.group(2))
                             if end_q > start_q:
                                  passage_remaining_count = (end_q - start_q) + 1
                             else:
                                  passage_remaining_count = 1
                         except:
                             passage_remaining_count = 1
                    else:
                        passage_remaining_count = 1
                        
                    continue # Do not save this slice yet
                
                # --- Stitching ---
                if passage_buffer:
                    # If we have a buffered passage, attach it to the TOP of this question
                    new_w = max(passage_buffer.width, cropped.width)
                    new_h = passage_buffer.height + cropped.height
                    
                    new_img = Image.new('RGB', (new_w, new_h), (255, 255, 255))
                    new_img.paste(passage_buffer, (0, 0))
                    new_img.paste(cropped, (0, passage_buffer.height))
                    
                    cropped = new_img
                    
                    # Decrement usage count
                    passage_remaining_count -= 1
                    
                    # Only clear buffer if we have used it for all intended questions
                    if passage_remaining_count <= 0:
                        passage_buffer = None
                
                out_buffer = io.BytesIO()
                cropped.save(out_buffer, format='JPEG')
                
                # Return tuple: (image_bytes, ocr_text)
                final_slices.append((out_buffer.getvalue(), text))
                
            return final_slices

        except Exception as e:
            print(f"CV2 Slicing error: {e}")
            return [(image_bytes, "")]

question_slicer = QuestionSlicer()
