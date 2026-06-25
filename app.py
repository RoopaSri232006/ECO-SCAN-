import os
import uuid
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from database.db import init_db, log_scan, log_conversation, get_recent_scans, get_recent_conversations
from rag.create_db import create_vector_db
from rag.chatbot import generate_response, analyze_waste_image

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "ecoscan-secret-key-12345")

# Ensure upload folder exists inside static
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize DB on startup
init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json() or {}
    message = data.get('message', '').strip()
    if not message:
        return jsonify({'error': 'Message is empty'}), 400
        
    try:
        response, is_demo = generate_response(message)
        log_conversation(message, response)
        return jsonify({
            'response': response,
            'is_demo': is_demo
        })
    except Exception as e:
        print(f"Error in /api/chat: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan', methods=['POST'])
def scan():
    if 'image' not in request.files:
        return jsonify({'error': 'No image file uploaded'}), 400
        
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
        
    try:
        # Generate unique secure filename
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
            return jsonify({'error': 'Invalid image format. Use JPG, PNG, or WEBP.'}), 400
            
        filename = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Analyze waste item
        result, is_demo = analyze_waste_image(filepath)
        
        # Log to database
        log_scan(
            item_name=result['item_name'],
            category=result['category'],
            recyclable=result['recyclable'],
            instructions=result['instructions']
        )
        
        # Public image url
        image_url = f"/static/uploads/{filename}"
        
        return jsonify({
            'item_name': result['item_name'],
            'category': result['category'],
            'recyclable': result['recyclable'],
            'instructions': result['instructions'],
            'image_url': image_url,
            'is_demo': is_demo
        })
    except Exception as e:
        print(f"Error in /api/scan: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/history', methods=['GET'])
def history():
    try:
        scans = get_recent_scans(limit=10)
        chats = get_recent_conversations(limit=20)
        return jsonify({
            'scans': scans,
            'chats': chats
        })
    except Exception as e:
        print(f"Error in /api/history: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/setup_db', methods=['POST', 'GET'])
def setup_db():
    try:
        success = create_vector_db()
        if success:
            return jsonify({'status': 'success', 'message': 'Chroma vector database built successfully!'})
        else:
            return jsonify({'status': 'error', 'message': 'Failed to build database. Check server logs.'}), 500
    except Exception as e:
        print(f"Error in /api/setup_db: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    try:
        from rag.chatbot import reload_keys, GROQ_API_KEY, GEMINI_API_KEY
        reload_keys()
        
        has_groq = GROQ_API_KEY is not None and GROQ_API_KEY.strip() != ""
        has_gemini = GEMINI_API_KEY is not None and GEMINI_API_KEY.strip() != ""
        
        import database.db as db
        db_type = "MySQL" if db._use_mysql else "SQLite"
        
        return jsonify({
            'has_groq': has_groq,
            'has_gemini': has_gemini,
            'db_type': db_type
        })
    except Exception as e:
        print(f"Error in /api/status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/debug_env', methods=['GET'])
def debug_env():
    try:
        from rag.chatbot import reload_keys, GROQ_API_KEY, GEMINI_API_KEY
        reload_keys()
        
        groq_env = os.getenv("GROQ_API_KEY")
        gemini_env = os.getenv("GEMINI_API_KEY")
        db_env = os.getenv("DATABASE_URL")
        
        def mask_key(k):
            if not k: return "None"
            k = k.strip()
            if len(k) > 12:
                return f"{k[:6]}...{k[-4:]}"
            return "Too Short"
            
        env_file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '.env'))
        
        with open(env_file_path, 'rb') as f:
            raw_bytes = f.read()
            
        return jsonify({
            'groq_key_masked': mask_key(groq_env),
            'gemini_key_masked': mask_key(gemini_env),
            'database_url_masked': mask_key(db_env),
            'env_file_path': env_file_path,
            'env_file_exists': os.path.exists(env_file_path),
            'env_raw_bytes': str(raw_bytes[:200]), # first 200 bytes
            'current_working_dir': os.getcwd()
        })
    except Exception as e:
        print(f"Error in /api/debug_env: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.getenv("FLASK_PORT", 5000))
    debug_mode = os.getenv("FLASK_ENV", "development") == "development"
    print(f"Starting Eco Scan Flask server on port {port}...")
    # Run server
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
