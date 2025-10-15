from flask_wtf import FlaskForm
from wtforms import IntegerField, TextAreaField, SubmitField, RadioField
from wtforms.validators import DataRequired, NumberRange, Optional

class RatingForm(FlaskForm):
    """Formulaire d'évaluation de l'application"""
    rating = RadioField(
        'Notez notre application (1 à 5 étoiles)',
        choices=[(1, '1 étoile'), (2, '2 étoiles'), (3, '3 étoiles'), 
                (4, '4 étoiles'), (5, '5 étoiles')],
        coerce=int,
        validators=[DataRequired(message="La note est obligatoire")]
    )
    
    comment = TextAreaField(
        'Votre commentaire (optionnel)',
        validators=[Optional()],
        render_kw={"placeholder": "Dites-nous ce que vous pensez de notre application..."}
    )
    
    submit = SubmitField('Envoyer mon avis')