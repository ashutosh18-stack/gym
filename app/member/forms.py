from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, SubmitField
from wtforms.validators import Optional, Length, NumberRange


class ProfileForm(FlaskForm):
    name = StringField('Full Name', validators=[Length(min=2, max=120)])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    weekly_visit_goal = IntegerField('Weekly Visit Goal',
                                     validators=[NumberRange(min=1, max=14)])
    submit = SubmitField('Update Profile')
