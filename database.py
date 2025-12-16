from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Registration(db.Model):
    """Model for storing CIN registration data."""
    
    __tablename__ = 'registrations'
    
    id = db.Column(db.Integer, primary_key=True)
    cin_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    
    # Front side information
    name = db.Column(db.String(100), nullable=False)  # ANARANA
    first_name = db.Column(db.String(100))  # FANAMPIN' ANARANA
    birth_date = db.Column(db.String(50))  # TERAKA TAMIN'NY
    birth_place = db.Column(db.String(200))  # TAO
    
    # Back side information
    address = db.Column(db.String(200))  # FONENANA
    district = db.Column(db.String(100))  # BORIBORITANY
    profession = db.Column(db.String(100))  # ASA ATAO
    father_name = db.Column(db.String(150))  # RAY NITERAKA
    mother_name = db.Column(db.String(150))  # RENY NITERAKA
    issue_date = db.Column(db.String(50))  # TAMIN'NY
    issue_place = db.Column(db.String(100))  # NATAO TAO
    card_number = db.Column(db.String(20))  # N° on back
    
    # Optional duplication fields
    duplication_date = db.Column(db.String(50), nullable=True)
    duplication_place = db.Column(db.String(100), nullable=True)
    
    # Image paths
    photo_path = db.Column(db.String(255))  # Extracted face photo
    front_image_path = db.Column(db.String(255))
    back_image_path = db.Column(db.String(255))
    
    # Face encoding for recognition (stored as JSON string)
    face_encoding = db.Column(db.Text, nullable=True)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert registration to dictionary."""
        return {
            'id': self.id,
            'cin_number': self.cin_number,
            'name': self.name,
            'first_name': self.first_name,
            'birth_date': self.birth_date,
            'birth_place': self.birth_place,
            'address': self.address,
            'district': self.district,
            'profession': self.profession,
            'father_name': self.father_name,
            'mother_name': self.mother_name,
            'issue_date': self.issue_date,
            'issue_place': self.issue_place,
            'card_number': self.card_number,
            'duplication_date': self.duplication_date,
            'duplication_place': self.duplication_place,
            'photo_path': self.photo_path,
            'front_image_path': self.front_image_path,
            'back_image_path': self.back_image_path,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
    
    def set_face_encoding(self, encoding):
        """Store face encoding as JSON."""
        if encoding is not None:
            self.face_encoding = json.dumps(encoding.tolist() if hasattr(encoding, 'tolist') else encoding)
    
    def get_face_encoding(self):
        """Retrieve face encoding from JSON."""
        if self.face_encoding:
            import numpy as np
            return np.array(json.loads(self.face_encoding))
        return None
    
    def __repr__(self):
        return f'<Registration {self.cin_number}: {self.name} {self.first_name}>'
