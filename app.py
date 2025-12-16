from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from werkzeug.utils import secure_filename
from pathlib import Path
import os
import uuid

from config import Config
from database import db, Registration
from groq_extractor import extract_cin_data
from face_recognition_utils import (
    process_cin_photo, 
    find_matching_faces,
    extract_face_from_image,
    create_face_encoding
)

app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

# Initialize database
db.init_app(app)

with app.app_context():
    db.create_all()

def allowed_file(filename):
    """Check if file has allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

def save_uploaded_file(file, prefix=''):
    """Save uploaded file with unique name."""
    if file and allowed_file(file.filename):
        ext = Path(file.filename).suffix
        unique_filename = f"{prefix}{uuid.uuid4().hex}{ext}"
        filepath = Config.UPLOAD_FOLDER / unique_filename
        file.save(str(filepath))
        return str(filepath), f"uploads/{unique_filename}"
    return None, None

# ============================================
# ROUTES
# ============================================

@app.route('/')
def index():
    """Homepage."""
    # Get statistics
    total_registrations = Registration.query.count()
    return render_template('index.html', total_registrations=total_registrations)

@app.route('/extract', methods=['GET', 'POST'])
def extract():
    """CIN extraction page."""
    if request.method == 'POST':
        # Check if files were uploaded
        if 'front_image' not in request.files or 'back_image' not in request.files:
            flash('Veuillez télécharger les deux côtés de la CIN', 'error')
            return redirect(request.url)
        
        front_file = request.files['front_image']
        back_file = request.files['back_image']
        
        if front_file.filename == '' or back_file.filename == '':
            flash('Veuillez sélectionner les deux images', 'error')
            return redirect(request.url)
        
        # Save uploaded files
        front_path, front_url = save_uploaded_file(front_file, 'front_')
        back_path, back_url = save_uploaded_file(back_file, 'back_')
        
        if not front_path or not back_path:
            flash('Type de fichier non autorisé', 'error')
            return redirect(request.url)
        
        # Extract CIN data using Groq
        result = extract_cin_data(front_path, back_path)
        
        if result['success']:
            data = result['data']
            
            # Process face from front image
            face_success, photo_path, face_encoding = process_cin_photo(
                front_path, 
                str(Config.UPLOAD_FOLDER / 'faces')
            )
            
            photo_url = None
            if face_success and photo_path:
                photo_url = 'uploads/faces/' + Path(photo_path).name
            
            return render_template('extract.html', 
                extracted_data=data,
                front_url=front_url,
                back_url=back_url,
                front_path=front_path,
                back_path=back_path,
                photo_url=photo_url,
                photo_path=photo_path,
                face_encoding=face_encoding.tolist() if face_encoding is not None else None
            )
        else:
            flash(f"Erreur d'extraction: {result.get('error', 'Erreur inconnue')}", 'error')
            return redirect(request.url)
    
    return render_template('extract.html')

@app.route('/save-registration', methods=['POST'])
def save_registration():
    """Save extracted CIN data to database."""
    try:
        data = request.form.to_dict()
        
        # Check if CIN already exists
        existing = Registration.query.filter_by(cin_number=data.get('cin_number')).first()
        if existing:
            flash('Cette CIN existe déjà dans la base de données', 'warning')
            return redirect(url_for('registrations'))
        
        # Create new registration
        registration = Registration(
            cin_number=data.get('cin_number', ''),
            name=data.get('name', ''),
            first_name=data.get('first_name', ''),
            birth_date=data.get('birth_date', ''),
            birth_place=data.get('birth_place', ''),
            address=data.get('address', ''),
            district=data.get('district', ''),
            profession=data.get('profession', ''),
            father_name=data.get('father_name', ''),
            mother_name=data.get('mother_name', ''),
            issue_date=data.get('issue_date', ''),
            issue_place=data.get('issue_place', ''),
            card_number=data.get('card_number', ''),
            duplication_date=data.get('duplication_date', ''),
            duplication_place=data.get('duplication_place', ''),
            photo_path=data.get('photo_path', ''),
            front_image_path=data.get('front_path', ''),
            back_image_path=data.get('back_path', '')
        )
        
        # Handle face encoding
        face_encoding_str = data.get('face_encoding', '')
        if face_encoding_str:
            import json
            import numpy as np
            try:
                encoding = np.array(json.loads(face_encoding_str))
                registration.set_face_encoding(encoding)
            except:
                pass
        
        db.session.add(registration)
        db.session.commit()
        
        flash('Enregistrement sauvegardé avec succès!', 'success')
        return redirect(url_for('registrations'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erreur lors de la sauvegarde: {str(e)}', 'error')
        return redirect(url_for('extract'))

@app.route('/registrations')
def registrations():
    """List all registrations."""
    all_registrations = Registration.query.order_by(Registration.created_at.desc()).all()
    return render_template('registrations.html', registrations=all_registrations)

@app.route('/api/registrations')
def api_registrations():
    """API endpoint for searching registrations."""
    query = request.args.get('q', '').strip().lower()
    
    registrations = Registration.query.all()
    
    if query:
        results = []
        for reg in registrations:
            # Search in multiple fields
            searchable = ' '.join([
                reg.cin_number or '',
                reg.name or '',
                reg.first_name or '',
                reg.profession or '',
                reg.address or '',
                reg.district or ''
            ]).lower()
            
            if query in searchable:
                results.append(reg.to_dict())
    else:
        results = [reg.to_dict() for reg in registrations]
    
    return jsonify(results)

@app.route('/api/registration/<int:id>')
def api_registration_detail(id):
    """Get single registration details."""
    registration = Registration.query.get_or_404(id)
    return jsonify(registration.to_dict())

@app.route('/api/delete/<int:id>', methods=['POST', 'DELETE'])
def delete_registration(id):
    """Delete a registration."""
    try:
        registration = Registration.query.get_or_404(id)
        db.session.delete(registration)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Enregistrement supprimé'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/face-search', methods=['GET', 'POST'])
def face_search():
    """Facial recognition search page."""
    if request.method == 'POST':
        if 'search_image' not in request.files:
            flash('Veuillez télécharger une image', 'error')
            return redirect(request.url)
        
        file = request.files['search_image']
        
        if file.filename == '':
            flash('Aucun fichier sélectionné', 'error')
            return redirect(request.url)
        
        # Save the search image
        search_path, search_url = save_uploaded_file(file, 'search_')
        
        if not search_path:
            flash('Type de fichier non autorisé', 'error')
            return redirect(request.url)
        
        # Get all registrations with face encodings
        registrations = Registration.query.filter(
            Registration.face_encoding.isnot(None)
        ).all()
        
        # Find matching faces
        matches = find_matching_faces(search_path, registrations, threshold=0.5)
        
        # Garder uniquement le meilleur résultat (plus grande similarité)
        best_match = None
        if matches:
            # Les résultats sont déjà triés par score décroissant
            reg, score = matches[0]
            result = reg.to_dict()
            result['similarity'] = round(score * 100, 1)
            best_match = result
        
        return render_template('face_search.html', 
            search_performed=True,
            search_url=search_url,
            best_match=best_match,
            total_checked=len(registrations)
        )
    
    return render_template('face_search.html')

@app.route('/view/<int:id>')
def view_registration(id):
    """View a specific registration."""
    registration = Registration.query.get_or_404(id)
    return render_template('view_registration.html', registration=registration)

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', error='Page non trouvée'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('error.html', error='Erreur interne du serveur'), 500

# ============================================
# RUN
# ============================================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
