from flask import Blueprint, render_template, request, jsonify
from deep_translator import GoogleTranslator
from app.translation.services import recognize_speech, translate_text, text_to_speech
from flask import current_app
import uuid
import os
import speech_recognition as sr

translation_bp = Blueprint('translation', __name__, url_prefix='/translation')

@translation_bp.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # Traitement existant pour la traduction textuelle
        text = request.form.get('text')
        source_lang = request.form.get('source_lang')
        target_lang = request.form.get('target_lang')
        
        translated_text = translate_text(text, source_lang, target_lang)
        audio_filename = text_to_speech(translated_text, target_lang) if translated_text != "Erreur de traduction" else None
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({
                'translated_text': translated_text,
                'audio_file': audio_filename
            })
            
        return render_template('translation/result.html', 
                            original_text=text,
                            translated_text=translated_text,
                            audio_file=audio_filename)

    return render_template('translation/index.html')

@translation_bp.route('/api/translate', methods=['POST'])
def api_translate():
    # Garder l'API existante pour la traduction textuelle
    data = request.get_json()
    text = data.get('text')
    source_lang = data.get('source_lang')
    target_lang = data.get('target_lang')
    
    translated_text = translate_text(text, source_lang, target_lang)
    audio_filename = text_to_speech(translated_text, target_lang)
    
    return jsonify({
        'translated_text': translated_text,
        'audio_file': audio_filename
    })