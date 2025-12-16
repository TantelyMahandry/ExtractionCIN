import cv2
import numpy as np
from pathlib import Path
import os

# Load Haar Cascade for face detection
CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

def extract_face_from_image(image_path, output_path=None):
    """
    Extract face from an image using OpenCV Haar Cascade.
    
    Args:
        image_path: Path to the input image
        output_path: Optional path to save the extracted face
    
    Returns:
        tuple: (success: bool, face_image: numpy array or None, face_location: tuple or None)
    """
    try:
        # Read the image
        img = cv2.imread(str(image_path))
        if img is None:
            return False, None, None
        
        # Convert to grayscale for face detection
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        if len(faces) == 0:
            return False, None, None
        
        # Get the largest face (most likely the main subject)
        largest_face = max(faces, key=lambda f: f[2] * f[3])
        x, y, w, h = largest_face
        
        # Add some padding around the face
        padding = int(0.2 * w)
        x1 = max(0, x - padding)
        y1 = max(0, y - padding)
        x2 = min(img.shape[1], x + w + padding)
        y2 = min(img.shape[0], y + h + padding)
        
        # Extract face region
        face_img = img[y1:y2, x1:x2]
        
        # Save if output path provided
        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            cv2.imwrite(str(output_path), face_img)
        
        return True, face_img, (x1, y1, x2, y2)
        
    except Exception as e:
        print(f"Error extracting face: {e}")
        return False, None, None

def create_face_encoding(face_image):
    """
    Create a simple face encoding using histogram features.
    This is a simplified approach using OpenCV without deep learning.
    
    Args:
        face_image: Face image as numpy array
    
    Returns:
        numpy array: Face encoding (histogram-based features)
    """
    try:
        if face_image is None:
            return None
        
        # Resize to standard size
        face_resized = cv2.resize(face_image, (128, 128))
        
        # Convert to grayscale
        if len(face_resized.shape) == 3:
            gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
        else:
            gray = face_resized
        
        # Apply histogram equalization
        gray = cv2.equalizeHist(gray)
        
        # Calculate LBP (Local Binary Pattern) histogram
        lbp = compute_lbp(gray)
        
        # Calculate histogram from LBP
        hist, _ = np.histogram(lbp.ravel(), bins=256, range=(0, 256))
        
        # Normalize histogram
        hist = hist.astype("float")
        hist /= (hist.sum() + 1e-7)
        
        return hist
        
    except Exception as e:
        print(f"Error creating face encoding: {e}")
        return None

def compute_lbp(image):
    """
    Compute Local Binary Pattern for face encoding.
    
    Args:
        image: Grayscale image
    
    Returns:
        numpy array: LBP image
    """
    rows, cols = image.shape
    lbp = np.zeros((rows - 2, cols - 2), dtype=np.uint8)
    
    for i in range(1, rows - 1):
        for j in range(1, cols - 1):
            center = image[i, j]
            code = 0
            
            # Compare with 8 neighbors
            code |= (image[i-1, j-1] >= center) << 7
            code |= (image[i-1, j] >= center) << 6
            code |= (image[i-1, j+1] >= center) << 5
            code |= (image[i, j+1] >= center) << 4
            code |= (image[i+1, j+1] >= center) << 3
            code |= (image[i+1, j] >= center) << 2
            code |= (image[i+1, j-1] >= center) << 1
            code |= (image[i, j-1] >= center) << 0
            
            lbp[i-1, j-1] = code
    
    return lbp

def compare_faces(encoding1, encoding2):
    """
    Compare two face encodings and return similarity score.
    
    Args:
        encoding1: First face encoding
        encoding2: Second face encoding
    
    Returns:
        float: Similarity score (0-1, higher is more similar)
    """
    if encoding1 is None or encoding2 is None:
        return 0.0
    
    # Use histogram comparison (correlation method)
    similarity = cv2.compareHist(
        encoding1.astype(np.float32),
        encoding2.astype(np.float32),
        cv2.HISTCMP_CORREL
    )
    
    # Normalize to 0-1 range (correlation can be -1 to 1)
    similarity = (similarity + 1) / 2
    
    return float(similarity)

def find_matching_faces(search_image_path, registrations, threshold=0.6):
    """
    Search for matching faces in the database.
    
    Args:
        search_image_path: Path to the image to search for
        registrations: List of Registration objects from database
        threshold: Minimum similarity score to consider a match
    
    Returns:
        list: List of (registration, similarity_score) tuples, sorted by score
    """
    # Extract and encode the search face
    success, search_face, _ = extract_face_from_image(search_image_path)
    
    if not success or search_face is None:
        return []
    
    search_encoding = create_face_encoding(search_face)
    
    if search_encoding is None:
        return []
    
    matches = []
    
    for registration in registrations:
        stored_encoding = registration.get_face_encoding()
        
        if stored_encoding is not None:
            similarity = compare_faces(search_encoding, stored_encoding)
            
            if similarity >= threshold:
                matches.append((registration, similarity))
    
    # Sort by similarity score (highest first)
    matches.sort(key=lambda x: x[1], reverse=True)
    
    return matches

def process_cin_photo(front_image_path, output_folder):
    """
    Process the front of a CIN to extract and save the face photo.
    
    Args:
        front_image_path: Path to the front image of the CIN
        output_folder: Folder to save the extracted face
    
    Returns:
        tuple: (success, photo_path, face_encoding)
    """
    # Generate output filename
    filename = Path(front_image_path).stem + '_face.jpg'
    output_path = Path(output_folder) / filename
    
    # Extract face
    success, face_image, location = extract_face_from_image(front_image_path, output_path)
    
    if not success:
        return False, None, None
    
    # Create encoding
    encoding = create_face_encoding(face_image)
    
    return True, str(output_path), encoding
