from flask import render_template
from app import create_app
import os

app = create_app()

@app.route('/')
def home():
    return render_template('index.html')

app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads', 'demos')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024 


if __name__ == '__main__':
    app.run(debug=True)