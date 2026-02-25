from flask import Flask, render_template, jsonify, request
import os
import subprocess
import sys

app = Flask(__name__)

# Ensure we have images on startup
def run_generation():
    script_path = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'generate_viz.py')
    subprocess.run([sys.executable, script_path], check=True)

@app.route('/api/games')
def get_games():
    """Fetch list of available game folders from inputvideo directory"""
    try:
        inputvideo_dir = os.path.join(app.static_folder, 'inputvideo')
        games = []
        
        if os.path.exists(inputvideo_dir):
            for folder in os.listdir(inputvideo_dir):
                folder_path = os.path.join(inputvideo_dir, folder)
                # Only include directories
                if os.path.isdir(folder_path):
                    # Use exact folder name as display (no auto-formatting)
                    display_name = folder
                    games.append({
                        'folder': folder,
                        'name': display_name
                    })
        
        return jsonify(games)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/')
def index():
    # Show the main launch page with two options
    return render_template('launch.html')

@app.route('/video-analysis')
def video_analysis():
    # Soccer video analysis with upload, interactive controls, and voice
    return render_template('video_analysis.html')

@app.route('/reports')
def reports():
    # Comprehensive data analytics and reports dashboard
    return render_template('reports.html')

@app.route('/predictions')
def predictions():
    # Predictions gallery - shows all 4 scenario predictions with upload option
    return render_template('scenario.html', gallery=True)

@app.route('/scenario/<int:id>')
def scenario(id):
    # Legacy route - List images in static/images
    image_dir = os.path.join(app.static_folder, 'images')
    # We expect pred_0, pred_1, pred_2, pred_3
    titles = [
        "Focusing on Ball",
        "Best Player",
        "Goalkeeper Analysis",
        "Opponent Strategy"
    ]
    
    # Validate ID
    if id < 0 or id >= len(titles):
        return "Scenario not found", 404
        
    image_file = f"pred_{id}.png"
    
    # Calculate Next/Prev
    prev_id = id - 1 if id > 0 else len(titles) - 1
    next_id = id + 1 if id < len(titles) - 1 else 0
    
    return render_template('scenario.html', 
                          image=image_file, 
                          title=titles[id], 
                          current_id=id, 
                          prev_id=prev_id, 
                          next_id=next_id,
                          total=len(titles),
                          gallery=False)

# Duplicate legacy scenario route removed. Use the main `scenario` route above which passes `gallery=False`.

# NOTE: removed duplicate scenario route (scenario2) - the original scenario route is above with gallery flag

@app.route('/api/refresh', methods=['POST'])
def refresh():
    try:
        run_generation()
        return jsonify({"status": "success", "message": "Predictions regenerated!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/upload-video', methods=['POST'])
def upload_video():
    """Handle video upload for analysis"""
    try:
        if 'file' not in request.files:
            return jsonify({"status": "error", "message": "No file provided"}), 400
        
        file = request.files['file']
        model = request.form.get('model', 'lstm')
        
        if file.filename == '':
            return jsonify({"status": "error", "message": "No file selected"}), 400
        
        # Save video temporarily
        videos_dir = os.path.join(app.static_folder, 'uploads')
        os.makedirs(videos_dir, exist_ok=True)
        
        filepath = os.path.join(videos_dir, file.filename)
        file.save(filepath)
        
        return jsonify({
            "status": "success",
            "message": "Video uploaded successfully",
            "file": file.filename,
            "model": model
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    # Initial generation if folder is empty
    if not os.path.exists(os.path.join(app.static_folder, 'images')) or not os.listdir(os.path.join(app.static_folder, 'images')):
        print("Generating initial predictions...")
        run_generation()
        
    print("Starting Flask server...")
    app.run(debug=False, port=5000, host='0.0.0.0')
