import uuid
import os
from flask import current_app
from deep_translator import GoogleTranslator
from gtts import gTTS
from gtts.lang import tts_langs

def translate_text(text, source_lang, target_lang):
    try:
        translated = GoogleTranslator(source=source_lang, target=target_lang).translate(text)
        return translated
    except Exception as e:
        current_app.logger.error(f"Translation error: {str(e)}")
        return "Erreur de traduction"

def text_to_speech(text, lang):
    try:
        available_langs = tts_langs()
        lang = lang.split('-')[0] if '-' in lang else lang
        if lang not in available_langs:
            return None

        audio_dir = os.path.join(current_app.static_folder, 'audio')
        os.makedirs(audio_dir, exist_ok=True)

        filename = f"{uuid.uuid4().hex}.mp3"
        filepath = os.path.join(audio_dir, filename)

        tts = gTTS(text=text, lang=lang, slow=False)
        tts.save(filepath)

        return f"audio/{filename}"
    except Exception as e:
        current_app.logger.error(f"TTS error: {str(e)}")
        return None

def recognize_speech(audio_path):
    """
    Nouvelle fonction pour la reconnaissance vocale
    À implémenter avec une bibliothèque comme:
    - SpeechRecognition
    - Ou une API comme Google Speech-to-Text
    """
    # Exemple avec SpeechRecognition:
    # import speech_recognition as sr
    # r = sr.Recognizer()
    # with sr.AudioFile(audio_path) as source:
    #     audio = r.record(source)
    #     text = r.recognize_google(audio, language=lang)
    # return text
    return "Texte reconnu depuis l'audio"  # À remplacer par l'implémentation réelle