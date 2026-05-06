### forms.py — WTForms for ScoutIQ
### Follows the same pattern as forms.py in the demo (RegistrationForm, BlogForm)

from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SubmitField,
                     TextAreaField, SelectField, IntegerField, DateField, FloatField)
from wtforms.validators import DataRequired, Length, Email, NumberRange, Optional


# ── Mirrors RegistrationForm — used to add a new player ──────────────────────
class AddPlayerForm(FlaskForm):
    player_name   = StringField('Player Name',   validators=[DataRequired(), Length(min=2, max=100)])
    nationality   = StringField('Nationality',   validators=[DataRequired(), Length(max=50)])
    position      = SelectField('Position',      choices=[
                        ('Forward',    'Forward'),
                        ('Midfielder', 'Midfielder'),
                        ('Defender',   'Defender'),
                        ('Goalkeeper', 'Goalkeeper')
                    ])
    playing_style = StringField('Playing Style', validators=[DataRequired(), Length(max=50)])
    date_of_birth = DateField('Date of Birth',   validators=[DataRequired()])
    submit        = SubmitField('Add Player')


# ── Mirrors BlogForm — used to submit a new scouting evaluation ───────────────
class AddEvaluationForm(FlaskForm):
    player_name      = SelectField('Player',           choices=[], coerce=int)
    scout_name       = SelectField('Scout',            choices=[], coerce=int)
    report_date      = DateField('Report Date',        validators=[DataRequired()])
    overall_rating   = IntegerField('Overall Rating',  validators=[DataRequired(), NumberRange(0, 100)])
    passing_rating   = IntegerField('Passing Rating',  validators=[DataRequired(), NumberRange(0, 100)])
    dribbling_rating = IntegerField('Dribbling Rating',validators=[DataRequired(), NumberRange(0, 100)])
    vision_rating    = IntegerField('Vision Rating',   validators=[DataRequired(), NumberRange(0, 100)])
    defensive_rating = IntegerField('Defensive Rating',validators=[DataRequired(), NumberRange(0, 100)])
    strengths        = TextAreaField('Strengths',      validators=[DataRequired()])
    weaknesses       = TextAreaField('Weaknesses',     validators=[DataRequired()])
    submit           = SubmitField('Submit Evaluation')


# ── Add Scout form ────────────────────────────────────────────────────────────
class AddScoutForm(FlaskForm):
    name             = StringField('Full Name',         validators=[DataRequired(), Length(max=255)])
    email            = StringField('Email',             validators=[DataRequired(), Email()])
    organization     = StringField('Organization',      validators=[DataRequired(), Length(max=255)])
    experience_years = IntegerField('Experience (Years)',validators=[DataRequired(), NumberRange(min=0)])
    submit           = SubmitField('Add Scout')


# ── Update Player form ────────────────────────────────────────────────────────
class UpdatePlayerForm(FlaskForm):
    player_id    = SelectField('Player', choices=[], coerce=int)
    position     = SelectField('New Position', choices=[
                       ('Forward',    'Forward'),
                       ('Midfielder', 'Midfielder'),
                       ('Defender',   'Defender'),
                       ('Goalkeeper', 'Goalkeeper')
                   ])
    playing_style = StringField('New Playing Style', validators=[DataRequired()])
    submit        = SubmitField('Update Player')
